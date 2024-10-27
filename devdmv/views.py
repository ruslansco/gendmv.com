from django import forms
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect, HttpResponseServerError, StreamingHttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.core.serializers.json import DjangoJSONEncoder  
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.validators import validate_email
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from django.views import View

from devdmv.choices import CATEGORY_CHOICES, WEB_PLATFORM_CHOICES
from devdmv.models import User, IPAddress, Notification, Chat, Message, UserSubscription, Category, Project, Template, ProjectFeature
from devdmv.forms import EditUserForm, UserUsernameForm, UserSocialMediaForm, SignUpForm, SignInForm, HeaderSignInForm, ProjectForm, UserProfileImageForm
from devdmv.signals import user_signed_in
import json
import requests

from . import utils
from . import validator
from . import selectors
from .services import GoogleRawLoginCredentials, GoogleRawLoginFlowService
from .decorators import group_required

######################## Admin Views ###########################
@group_required('admin')
def view_users(request):
    users = User.objects.all()
    users_list = []

    for user in users:
        last_login = user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else 'Never'
        ip_record = IPAddress.objects.filter(user=user).last()
        ip_address = ip_record.ip_address if ip_record else 'N/A'
        location = f"{ip_record.city}, {ip_record.country}" if ip_record else 'Unknown'

        users_list.append({
            'id': str(user.uuid),
            'path': user.profile_picture.url if user and user.profile_picture else 'profile_pics/default.png',
            'first_name': user.full_name,
            'last_name': user.full_name,
            'full_name': user.full_name,
            'role': user.get_group_name().title() if user else 'N/A',
            'email': user.email,
            'phone': user.phone_number if user else 'N/A',
            'username': user.username,
            'last_login': last_login,
            'ip_address': ip_address,
            'location': location,
        })
    return render(request, 'pages/users.html', {'usersList': json.dumps(users_list)})


@require_POST
@group_required('admin')
def assign_role(request, user_uuid):
    # Retrieve the user object based on the UUID
    user = get_object_or_404(User, uuid=user_uuid)
    
    if request.method == 'POST':
        new_selected_role = request.POST.get('selected_role')
        try:
            if new_selected_role:
                new_group = Group.objects.get(name=new_selected_role)
                user.groups.clear() 
                user.groups.add(new_group)
                messages.success(request, f"Successfully assigned role '{new_group}' to {user.full_name}.")
                return redirect('devdmv:view_users')
            else:
                messages.error(request, "No group selected.")
                return redirect('devdmv:view_users')
        except Group.DoesNotExist:
            messages.error(request, "Selected group does not exist.")
            return redirect('devdmv:view_users')
    else:
        messages.error(request, "Method not allowed.")
        return redirect('devdmv:view_users')
#################### End Admin Views ###########################



#################### Authentication Views #######################
def auth_signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            first_name = form.cleaned_data.get('first_name')
            last_name = form.cleaned_data.get('last_name')
            password = form.cleaned_data.get('password')

            generated_username = utils.generate_username(first_name, last_name)

            user = User.objects.create_user(
                username=generated_username,
                email=email,
                password=password,
                first_name=first_name.title(),
                last_name=last_name.title(),
                full_name=f"{first_name.title()} {last_name.title()}"
            )

            authenticated_user = authenticate(username=generated_username, password=password)
            login(request, authenticated_user)

            current_site = get_current_site(request)
            # send_verification_email(current_site, str(user.userprofile.uuid))

            messages.success(request, 'Your account has been successfully created.')
            return redirect('devdmv:index')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return redirect('devdmv:auth_signup')
    else:
        form = SignUpForm()
    return render(request, 'auth/signup.html', {'sign_up_form': form})


def auth_signin(request):
    if request.method == 'POST':
        form = SignInForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user is not None:
                    login(request, user)
                    user_signed_in.send(sender=None, email=user.email)
                    messages.success(request, "Successfully signed in")
                    return redirect('devdmv:index')
                else:
                    messages.error(request, "Unable to sign in. Please check your email and password and try again.")
                    return redirect('devdmv:auth_signin')
            except User.DoesNotExist:
                messages.error(request, "Unable to sign in. Please check your email and password and try again.")
                return redirect('devdmv:auth_signin')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return redirect('devdmv:auth_signin')
    else:
        form = SignInForm()
    return render(request, 'auth/signin.html', {'sign_in_form': form})


def auth_signout(request):
    logout(request)
    messages.success(request, 'Successfully logged out')
    return redirect('devdmv:index')


class GoogleLoginRedirectApi(View):
    def get(self, request, *args, **kwargs):
        google_login_flow = GoogleRawLoginFlowService()
        authorization_url, state = google_login_flow.get_authorization_url()
        request.session["google_oauth2_state"] = state
        return redirect(authorization_url)


class GoogleLoginApi(View):
    class InputValidationForm(forms.Form):
        code = forms.CharField(required=False)
        error = forms.CharField(required=False)
        state = forms.CharField(required=False)

    def get(self, request, *args, **kwargs):
        input_form = self.InputValidationForm(data=request.GET)

        if not input_form.is_valid():
            return

        validated_data = input_form.cleaned_data

        code = validated_data["code"] if validated_data.get("code") != "" else None
        error = validated_data["error"] if validated_data.get("error") != "" else None
        state = validated_data["state"] if validated_data.get("state") != "" else None

        if error is not None:
            return JsonResponse({"error": error}, status=400)

        if code is None or state is None:
            #return JsonResponse({"error": "Code and state are required."}, status=400)
            messages.error(request, "Code and state are required.")
            return redirect("devdmv:auth_signin")
        
        session_state = request.session.get("google_oauth2_state")
        if session_state is None:
            #return JsonResponse({"error": "CSRF check failed."}, status=400)
            messages.error(request, "CSRF check failed.")
            return redirect("devdmv:auth_signin")

        del request.session["google_oauth2_state"]

        if state != session_state:   
            #return JsonResponse({"error": "CSRF check failed."}, status=400)
            messages.error(request, "CSRF check failed.")
            return redirect("devdmv:auth_signin")
        
        google_login_flow = GoogleRawLoginFlowService()
        google_tokens = google_login_flow.get_tokens(code=code)

        id_token_decoded = google_tokens.decode_id_token()
        user_info = google_login_flow.get_user_info(google_tokens=google_tokens)
        user_email = id_token_decoded["email"]
        
        user, created = User.objects.get_or_create(email=user_email)
        if created:
            user.first_name = user_info['given_name']
            user.last_name = user_info['family_name']
            user.full_name = user_info['name']
            user.is_email_verified = user_info['email_verified']
            user.username = utils.generate_username(user_info['given_name'], user_info['family_name'])
            user.save()
            messages.success(request, "Account created successfully")  
        if user is not None:
            login(request, user)
            user_signed_in.send(sender=None, email=user.email)
            messages.success(request, "Successfully signed in")
            return redirect('devdmv:index')
#################### End Authentication Views ##################



#################### Chat Views #################################
@require_POST
def create_chat(request):
    if request.method == 'POST':        
        # Check user group and get chat history
        token_limit, dialogue_limit = validator.determine_limits(request.user)
        current_user_chats = request.user.chats.all().order_by('-created_date')

        if current_user_chats.count() >= dialogue_limit:
            return JsonResponse({'error': f"You have exceeded the limit of {dialogue_limit} conversations for free members. \n <a href='/subscribe'>Subscribe</a> to continue enjoying AI conversations."}, status=402)
        
        # Check for existing chats with support users
        support_group = Group.objects.get(name='support')
        support_users = support_group.user_set.all()
        exclude_users = []
        
        for chat in current_user_chats:
            for participant in chat.participants.all():
                if participant in support_users:
                    exclude_users.append(participant.id)
        # Get a random support user not in exclude_users
        support_user = utils.get_random_support_user(exclude_users=exclude_users)
        
        # Create a new chat for a user
        new_chat = Chat.objects.create(creator=request.user)
        new_chat.participants.add(request.user)
        
        if support_user:
            new_chat.participants.add(support_user)

            # Create an introduction message for the new chat
            intro_message = Message.objects.create(
                chat=new_chat,
                sender=request.user,
                content=f"Connected with your Virtual Assistant - {support_user.full_name}.",
            )
            opening_message = Message.objects.create(
                chat=new_chat,
                sender=support_user,
                content=f"Hello {request.user.full_name}! My name is {support_user.full_name}. I'm a chat support representative from DevDMV.com. I'm here to assist you with any questions or issues related to our services.",
            )
        else:
            return JsonResponse({'error': f"No more agents available at this time. Please continue with your previous conversations."}, status=402)
        
        # Get updated chat history after creating the new chat
        chat_history = utils.get_user_chat_history(request.user)
        context = {
            'user_updated_chat_history': json.dumps(chat_history),
        }
        return JsonResponse(context, status=200)
    return render(request, 'chat.html')


@require_POST
def send_message(request, chat_uuid):
    chat = get_object_or_404(Chat, uuid=chat_uuid)
    token_limit, dialogue_limit = validator.determine_limits(request.user)

    if chat.messages.count() >= dialogue_limit:
            return JsonResponse({'error': f"You have exceeded the limit of {dialogue_limit} conversations for free members. \n Subscribe to continue enjoying AI conversations."}, status=402)
    try:
        incoming_data = json.loads(request.body)
        sender_input_text = incoming_data.get('sender_input_text')
    except json.JSONDecodeError:
        return JsonResponse({'status': 'Invalid JSON format'}, status=400)

    # Create and save the message
    message = Message.objects.create(
        chat=chat,
        sender=request.user,
        content=str(sender_input_text)  # Ensure sender_input_text is converted to string
    )
    
    if chat.is_ai_mode_active:
        generated_response = utils.generate_ai_response(request.user, chat, sender_input_text, token_limit)
        if generated_response:
            support_user = chat.participants.exclude(id=request.user.id).first()
            print(support_user)
            # Create and save the response message from openai
            message = Message.objects.create(
                chat=chat,
                sender=support_user,
                content=str(generated_response)  # Ensure sender_input_text is converted to string
            )
        else:
              return JsonResponse({'error': f"You have exceeded the limit of {token_limit} tokens per message for free members. Subscribe to continue enjoying AI conversations."}, status=402)
    # Retrieve updated current user's chats
    chat_history = utils.get_user_chat_history(request.user)
    context = {
        'user_updated_chat_history': json.dumps(chat_history),
    }
    return JsonResponse(context, status=200)


def get_messages(request):
    # Ensure the user is authenticated
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required.'}, status=401)

    # Fetch the user's updated chat history
    chat_history = utils.get_user_chat_history(request.user)

    # Send the chat history back as a response
    return JsonResponse({
        'user_updated_chat_history': json.dumps(chat_history),
    }, status=200)
  

@require_POST
def switch_mode(request, chat_uuid):
    chat = get_object_or_404(Chat, uuid=chat_uuid)
    try:
        incoming_data = json.loads(request.body)
        switch_action = incoming_data.get('switch_action')
        if switch_action is None:
            return JsonResponse({'status': 'Missing switch_action'}, status=400)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'Invalid JSON format'}, status=400)
    
    # Update the is_ai_mode_active field based on the switch_action
    chat.is_ai_mode_active = switch_action
    chat.save()
    
    # Retrieve updated current user's chats
    chat_history = utils.get_user_chat_history(request.user)
    context = {
        'user_updated_chat_history': json.dumps(chat_history),
    }
    return JsonResponse(context, status=200)
#################### End Chat Views #######################



#################### Page Views ###############################
def index(request):
    if request.method == 'POST':
        form = HeaderSignInForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user is not None:
                    login(request, user)
                    user_signed_in.send(sender=None, email=user.email)
                    messages.success(request, "Successfully signed in")
                    return redirect('devdmv:index')
                else:
                    messages.error(request, "Unable to sign in. Please check your email and password and try again.")
                    return redirect('devdmv:auth_signin')
            except User.DoesNotExist:
                messages.error(request, "Unable to sign in. Please check your email and password and try again.")
                return redirect('devdmv:auth_signin')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return redirect('devdmv:auth_signin')
    else:
        if request.user.is_authenticated or ('localhost' in request.get_host() or '127.0.0.1' in request.get_host()):
            form = HeaderSignInForm()
            return render(request, 'index.html', {'header_sign_in_form': form})
        else:
            return render(request, 'pages/coming-soon.html')
        
def view_chats(request):
    return render(request, 'pages/all_chats.html')

def display_chat(request):
    return render(request, 'pages/chat.html')

def display_support(request):
    return render(request, 'pages/support.html')    

def display_contact(request):
    return render(request, 'pages/contact.html')

def display_about(request):
    return render(request, 'pages/about.html')
#################### End Page Views #############################



#################### Project Views ########################             
def create_project(request):
    if request.method == 'POST':
        try:
            # Parse incoming JSON data
            incoming_data = json.loads(request.body)
            selected_category_slug = incoming_data.get('selected_category', None)
            selected_template_uuid = incoming_data.get('selected_template', None)
            selected_domain_name = incoming_data.get('selected_domain', None)
            
            # Retrieve the Category and Template objects based on incoming data
            category = get_object_or_404(Category, slug=selected_category_slug)
            template = get_object_or_404(Template, uuid=selected_template_uuid)

            # Prepare form data
            form_data = {
                'category': category.id,  # Use the Category object's ID
                'template': template.id,  # Use the Template object's ID
                'domain': selected_domain_name,
                'platform': incoming_data.get('selected_platform', 'static'),
                'status': 'draft',
            }

            # Initialize the form with the prepared data and pass the user as the owner
            project_form = ProjectForm(data=form_data, owner=request.user)

            if project_form.is_valid():
                # Save the form and create the project
                project_form.save()
                project_uuid = project_form.instance.uuid

                # Display success message and return the project UUID
                messages.success(request, 'New app has been created successfully!')
                return JsonResponse({'success':True, 'project_result_uuid': project_uuid}, status=200)

            else:
                # Return the form errors in the response
                return JsonResponse({'success': False, 'error': project_form.errors}, status=400)

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON format.'}, status=400)
        except Category.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Invalid category selected.'}, status=400)
        except Template.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Invalid template selected.'}, status=400)

    else:
        is_user_authenticated = request.user.is_authenticated
        # Handle the GET request for rendering the form
        categories = Category.objects.filter(is_active=True)
        templates = Template.objects.filter(is_active=True)
        features = ProjectFeature.objects.filter(is_active=True)

        # Fetch selectable choices via utility functions
        existing_categories = utils.get_existing_categories(categories)
        existing_templates = utils.get_existing_templates(templates)
        existing_features = utils.get_existing_features(features)
        print(existing_features)
        # Pass the selectable choices to the template as context
        context = {
            'is_user_authenticated': is_user_authenticated,
            'selectable_category_choices': json.dumps(existing_categories),
            'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES),
            'selectable_template_choices': json.dumps(existing_templates),
            'selectable_feature_choices': json.dumps(existing_features, cls=DjangoJSONEncoder),
        }

        return render(request, 'project_form.html', context)


@group_required('admin', 'support', 'enterpise', 'pro', 'basic', 'free')
def view_project(request, project_uuid):
    project = get_object_or_404(Project, uuid=project_uuid)
    #project_images = project.images.all().values('image_path')
    context = {
        'project': project,
     #   'project_images': json.dumps(list(project_images)),
    }
    return render(request, 'pages/project.html', context)
    

@group_required('admin', 'support', 'enterpise', 'pro', 'basic', 'free')
def view_projects(request, user_uuid=None):
    if request.user.has_group('admin'):
        if user_uuid:
            user = get_object_or_404(User, uuid=user_uuid)
            projects = Project.objects.filter(owner=user).order_by('-created_date')
        else:
            projects = Project.objects.all().order_by('-created_date')
    else:
        projects = Project.objects.filter(owner=request.user)
    context = {
        'projects': projects,
    }
    return render(request, 'pages/apps.html', context)


@group_required('admin', 'support', 'enterpise', 'pro', 'basic', 'free')
def search_domain(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            keyword_domain = data.get('keyword_domain_value', None)
            tld_offset = data.get('tld_offset', None)  # This will indicate which 5 TLDs to return

            if not keyword_domain:
                return JsonResponse({'error': 'No values provided'}, status=400)
            
            available_domains = utils.check_domain_availability(keyword_domain, tld_offset)
            return JsonResponse({'domain_results': available_domains, 'total': len(available_domains)}, status=200)

        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)

        except Exception as e:
            return JsonResponse({'error': f'An unexpected error occurred: {str(e)}'}, status=500)

    return JsonResponse({'error': 'Invalid request method'}, status=405)
#################### End Project Views ########################        
                
                

################### Subscription Views ##########################           
def view_subscription(request):
    user = request.user
    subscription = UserSubscription.objects.get(user=user)
    return render(request, 'pages/subscription.html', {'subscription': subscription})
    """ 
def handle_subscription(request):
    user = request.user
    subscription, created = UserSubscription.objects.get_or_create(user=user)

    # Example: assuming subscription data is received via POST
    if request.method == 'POST':
        plan = request.POST.get('selected_plan')
        stripe_subscription_id = request.POST.get('stripe_subscription_id')
        try:
            utils.create_stripe_customer_and_subscription(request.user, subscription, plan, stripe_subscription_id)
            return redirect('subscription_success')
        except Exception as e:
            form.add_error(None, str(e))
        subscription = utils.create_stripe_customer_and_subscription(user, subscription, plan, stripe_subscription_id)
        
        # Set the end date based on the subscription (for example, 1 month from start)
        subscription.extend_subscription(days=30)
        subscription.payment_status = 'active'
        subscription.save()

        # Assign user to the appropriate group
        if plan == 'essential':
            group = Group.objects.get(name='Essential')
        elif plan == 'pro':
            group = Group.objects.get(name='Pro')
        elif plan == 'enterprise':
            group = Group.objects.get(name='Enterprise')

        # Remove user from other subscription groups (optional)
        user.groups.clear()

        # Add user to the selected group
        user.groups.add(group)

        return JsonResponse({'message': 'Subscription successfully updated!'})       
        """
################### End Subscription Views ##########################  



################### User Views ##############################
def view_profile(request, user_uuid=None):
    if user_uuid:
        user = get_object_or_404(User, uuid=user_uuid)
    else:
        user = request.user

    user_form = EditUserForm(initial={
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'phone_number': user.phone_number,
    })
    user_username_form = UserUsernameForm
    social_media_form = UserSocialMediaForm(initial={
        'linkedin_url': user.linkedin_url,
        'facebook_url': user.facebook_url,
        'twitter_url': user.twitter_url,
        'github_url': user.github_url,
    })
    return render(request, 'pages/profile.html', {
        'user': user,
        'user_form': user_form,
        'user_username_form': user_username_form,
        'social_media_form': social_media_form
        })
    
@require_POST   
def update_user_profile(request):
    if request.method == 'POST':
        user_form = EditUserForm(request.POST, instance=request.user)
        if user_form.is_valid():
            user_form.save()
            messages.success(request, 'User details have been updated successfully.')
            return redirect('devdmv:view_profile')
        else:
            messages.error(request, 'Failed to update user profile.')
    else:
        user_form = EditUserForm(instance=request.user)
    return render(request, 'pages/profile.html', {'user_form': user_form})


def update_user_profile_image(request):
    if request.method == 'POST':
        user_profile_image_form = UserProfileImageForm(request.POST, request.FILES)
        if user_profile_image_form.is_valid():
            request.user.profile_picture = user_profile_image_form.cleaned_data['profile_picture']
            request.user.save()
            messages.success(request, 'Profile image updated successfully!')
            return redirect('devdmv:view_profile')
        else:
            messages.error(request, 'Failed to upload the image. Please try again.')
    user_profile_image_form = UserProfileImageForm()
    return render(request, 'pages/profile.html', {'user_profile_image_form': user_profile_image_form})


def update_user_social_media_profile(request):
    if request.method == 'POST':
        user_social_media_form = UserSocialMediaForm(request.POST)
        if user_social_media_form.is_valid():
            # Extract cleaned data
            linkedin_url = user_social_media_form.cleaned_data.get('linkedin_url')
            facebook_url = user_social_media_form.cleaned_data.get('facebook_url')
            twitter_url = user_social_media_form.cleaned_data.get('twitter_url')
            github_url = user_social_media_form.cleaned_data.get('github_url')

            # Save the form data
            request.user.linkedin_url = linkedin_url
            request.user.facebook_url = facebook_url
            request.user.twitter_url = twitter_url
            request.user.github_url = github_url
            request.user.save()
            messages.success(request, 'Social media profile has been updated successfully.')
            return redirect('devdmv:view_profile')  # Redirect to a success page
    else:
        user_social_media_form = UserSocialMediaForm(initial={
            'linkedin_url': request.user.linkedin_url if request.user.linkedin_url else 'https://linkedin.com/in/your-username',
            'facebook_url': request.user.facebook_url if request.user.facebook_url else 'https://facebook.com/your-username',
            'twitter_url': request.user.twitter_url if request.user.twitter_url else 'https://twitter.com/your-username',
            'github_url': request.user.github_url if request.user.github_url else 'https://github.com/your-username',
        })
        messages.error(request, 'Failed to update social media profile.')
    return render(request, 'pages/profile.html', {'user_social_media_form': user_social_media_form})


def view_notifications(request):
    user_notifications = Notification.objects.filter(user=request.user).exclude(status='archived').order_by('-created_date') if request.user else []   
    notifications_history = utils.generate_notifications_history(request.user, user_notifications)

    context = {
        'all_notifications': json.dumps(notifications_history)
    }
    return render(request, 'pages/notifications.html', context)


@require_POST
def update_notification_status(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        uuid = data.get('uuid')
        status = data.get('status')
        try:
            notification = Notification.objects.get(uuid=uuid, user=request.user)
            notification.status = status
            notification.save()
        except Notification.DoesNotExist:
            return JsonResponse({'error': 'Notification not found'}, status=404)
                    
        # Fetch the updated list of notifications
        updated_notifications = Notification.objects.filter(user=request.user).exclude(status='archived').order_by('-created_date')
        updated_notifications_history = utils.generate_notifications_history(request.user, updated_notifications)
        return JsonResponse({'updated_notifications': updated_notifications_history})
    return redirect('devdmv:view_notifications')
################### End User Views ##############################

              










################### Test Views ###################   
def view_test(request):
    is_user_authenticated = request.user.is_authenticated
    # Handle the GET request for rendering the form
    categories = Category.objects.filter(is_active=True)
    templates = Template.objects.filter(is_active=True)

    # Fetch selectable choices via utility functions
    existing_categories = utils.get_existing_categories(categories)
    existing_templates = utils.get_existing_templates(templates)

    # Pass the selectable choices to the template as context
    context = {
        'is_user_authenticated': is_user_authenticated,
        'selectable_category_choices': json.dumps(existing_categories),
        'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES),
        'selectable_templates_choices': json.dumps(existing_templates),
    }
    return render(request, 'project_form_old.html', context)

################### Archived Code ###################     
""" 

@group_required('admin', 'support', 'premium', 'free')
def search_category(request):
    if request.method == 'GET':
        category_search_form = CategorySearchForm(request.GET)
        
         # Pagination parameters
        page_size = 5  # Number of records per request
        offset = int(request.GET.get('offset', 0))  # Starting index

        if category_search_form.is_valid():
            categories = category_search_form.filter_queryset()
            results = [
                {'id': category.id, 'name': category.name}
                for category in categories
            ]
            return JsonResponse({'results': results})
        else:
            return JsonResponse({'error': 'Invalid input'}, status=400)
    return JsonResponse({'error': 'Invalid request method'}, status=405)


@group_required('admin', 'support', 'premium', 'free')
def project_submit_step1(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        form = NewProjectStep1(data) 

        if form.is_valid():
            print("PASSED")
            # Get the category instance
            category_slug = form.cleaned_data['selected_category']
            print(f'Category slug: {category_slug}')
            category = Category.objects.get(slug=category_slug)
            print(category)
            # Create a new Project instance
            #project = Project(
            #    project_name='Untitled Project',
            #    owner=request.user,
            #    category=category,
            #    is_active=False,
            #)
            # Save the Project instance
            #project.save()
            
            # Redirect or render response
            return JsonResponse({'message': 'Step 1 submitted successfully!'}, status=200)
        else:
            return JsonResponse({'error': "Category validation error"}, status=400)

def project_submit_step2(request):
    if request.method == 'POST':
        print('processing step 2')
        data = json.loads(request.body)
        form = NewProjectStep2(request.POST)
        if form.is_valid():
            # Process the data from step 1
            return JsonResponse({'message': 'Step 1 submitted successfully!'})
        return JsonResponse({'error': form.errors}, status=400)

def project_submit_step3(request):
    if request.method == 'POST':
        print('processing step 3')
        data = json.loads(request.body)
        form = NewProjectStep3(request.POST)
        if form.is_valid():
            # Process the data from step 1
            return JsonResponse({'message': 'Step 1 submitted successfully!'})
        return JsonResponse({'error': form.errors}, status=400)
    
    
def view_chat(request, chat_id=None):
    if request.method == 'POST':
        incoming_data = json.loads(request.body)
        print(incoming_data)
        # Access the data fields
        user_uuid = incoming_data.get('related_user')
        chat_uuid = incoming_data.get('chat_uuid')
        user_input = incoming_data.get('input_text')
        timestamp = incoming_data.get('timestamp')
        
        chat_obj = Chat.objects.get(uuid = chat_uuid)
        token_limit, dialogue_limit = validator.determine_limits(request.user)
            
        if dialogue_limit > 0 and chat_obj.dialogue.count() >= dialogue_limit:
            return JsonResponse({'error': f"You have exceeded the limit of {dialogue_limit} messages for free members.<br><br>Unlock <a href='/subscribe' premium features with a subscription</a> to continue enjoying AI conversations."}, status=402)
    
        if len(user_input) > token_limit:
            return JsonResponse({'error': f"You have exceeded the limit of {token_limit} characters for free members.<br><br>Unlock <a href='/subscribe' premium features with a subscription</a> to continue enjoying AI conversations."}, status=402)
        
        # Retrieve the session ID from Django's session
        session_id = request.session.get('gpt_session_id')

        # Get the chat history of user
        user_dialogue = chat_obj.dialogue.all().order_by('created_date')
        #Generate openai response
        generated_ai_response = utils.generate_ai_response(chat_obj, user_dialogue, user_input, token_limit)
        #Save new dialogue
        new_dialogue = ChatDialogue.objects.create(user_input_text=user_input, gpt_response_text=generated_ai_response)
        chat_obj.dialogue.add(new_dialogue)
        #Get all use chats
        user_chats = Chat.objects.filter(user=request.user).order_by('-created_date').prefetch_related('dialogue')
        
        # Retrieve all chats and their dialogues for the user
        user_chats_history = utils.generate_chat_history(request.user, user_chats)

        context = {
            'serialized_list': json.dumps(user_chats_history),
        }
        return JsonResponse(context, status=200)

    else:
        user_chats = Chat.objects.filter(user=request.user).order_by('-created_date').prefetch_related('dialogue')
        latest_chat = user_chats.order_by('-updated_date').first()
        
        # Retrieve all chats and their dialogues for the user
        user_chats_history = utils.generate_chat_history(request.user, user_chats)

        context = {
            'latest_chat': latest_chat,
            'serialized_list': json.dumps(user_chats_history),
        }
    return render(request, 'chat.html', context)


def create_chat(request):
    if request.method == 'POST':
        # Check user group and get chat history
        user_chats = Chat.objects.filter(user=request.user).order_by('-created_date').prefetch_related('dialogue')
        token_limit, dialogue_limit = validator.determine_limits(request.user)
        print(token_limit)
        print(dialogue_limit)
        if user_chats.count() >= dialogue_limit:
            return JsonResponse({'error': f"You have exceeded the limit of {dialogue_limit} conversations for free members. \n Subscribe <a href='/subscribe' premium features with a subscription</a> to continue enjoying AI conversations."}, status=402)
        
        current_chat_pics = []
        for chat in user_chats:
            current_chat_pics.append(chat.pic_ai.url)
                
        random_ai_name, random_ai_pic= utils.random_face_picture(current_chat_pics)
        random_ai_job = utils.generate_random_job()
        
        #Create a new chat for a user
        new_chat = Chat.objects.create(user=request.user, name_ai = random_ai_name, pic_ai = random_ai_pic, job_ai = random_ai_job)
        #Create an introduction message by the new chat ID
        new_dialogue = ChatDialogue.objects.create(user_input_text=f"Connected with your Virtual AI Assistant - {random_ai_name}. Occupation: {random_ai_job.title()}.", gpt_response_text=f"Hello {request.user.full_name}. My name is {random_ai_name}, how can I help you today?")
        new_chat.dialogue.add(new_dialogue)
        # Retrieve all chats and their dialogues for the user
        updated_user_chats = Chat.objects.filter(user=request.user).order_by('-created_date').prefetch_related('dialogue')
        user_chats_history = utils.generate_chat_history(request.user, updated_user_chats)

        context = {
            'serialized_list': json.dumps(user_chats_history),
        }
        return JsonResponse(context, status=200)
    return render(request, 'chat.html')


"""
def temp(request):
    return render(request, 'pages/test.html')