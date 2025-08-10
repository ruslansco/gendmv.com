from django import forms
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect, HttpResponseServerError, StreamingHttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.core.serializers.json import DjangoJSONEncoder  
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.validators import validate_email
from django.core.cache import cache
from django.contrib import messages
from django.utils.http import urlsafe_base64_decode
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from django.views import View
from django.db import transaction

from devdmv.choices import CATEGORY_CHOICES, ESTIMATED_BUDGET_CHOICES, WEB_PLATFORM_CHOICES, INDUSTRY_CHOICES, ORGANIZATION_TYPE_CHOICES, PROJECT_TYPE_CHOICES, MAIN_CHALLENGE_CHOICES
from devdmv.models import User, IPAddress, Notification, Chat, Message, UserSubscription, ProjectType, Project, TemplateCategory, Template, ProjectFeature, DomainPricing, ProjectFeatureSelection, ServerConfig
from devdmv.forms import EditUserForm, UserUsernameForm, UserSocialMediaForm, SignUpForm, SignInForm, HeaderSignInForm, ProjectForm, UserProfileImageForm, VerificationForm, PasswordResetForm, NewPasswordForm, SubscriptionForm, Step1Form, Step2Form, Step3Form
from devdmv.signals import user_signed_in
from decimal import Decimal
import json
import requests
import stripe

from . import utils
from . import validator
from . import selectors
from .services import GoogleRawLoginCredentials, GoogleRawLoginFlowService
from .decorators import group_required
from .tasks import send_verification_email, send_password_reset_email, send_telegram_message, cache_chat_messages, check_domain_availability

######################## Admin Views ###########################
@group_required('admin')
def view_users(request):
    users = User.objects.all()
    users_list = []

    for user in users:
        last_login = user.last_activity.strftime('%Y-%m-%d %H:%M:%S') if user.last_activity else 'Never'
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
            user.profile_picture = user_info['profile_picture']
            #user.is_email_verified = user_info['email_verified']
            user.username = utils.generate_username(user_info['given_name'], user_info['family_name'])
            user.save()
            # Trigger the email sending asynchronously
            current_site = get_current_site(request)
            token = utils.generate_user_token(user)
            uid = utils.generate_user_uid(user.uuid)
            send_verification_email.delay(user.email, user.full_name, uid, token, current_site.domain)
            messages.success(request, 'Your account has been successfully created.')
        if user is not None:
            login(request, user)
            user_signed_in.send(sender=None, email=user.email)
            messages.success(request, "Successfully signed in")
            return redirect('devdmv:index')
        
        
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
                first_name=first_name.title(),
                last_name=last_name.title(),
                full_name=f"{first_name.title()} {last_name.title()}",
            )
            if user:
                user.set_password(password)  # Set the new password
                user.save()
                # Trigger the email sending asynchronously
                current_site = get_current_site(request)
                token = utils.generate_user_token(user)
                uid = utils.generate_user_uid(user.uuid)
                send_verification_email.delay(user.email, user.full_name, uid, token, current_site.domain)
                
                login(request, user)
                messages.success(request, 'Your account has been successfully created.')
                return redirect('devdmv:index')
            else:
                messages.error(request, 'User creation failed. Please try again.')
                return redirect('devdmv:auth_signup')
        else:
            for error in form.errors.values():
                messages.error(request, error)
    else:
        form = SignUpForm()
    return render(request, 'auth/signup.html', {'sign_up_form': form})


def auth_signin(request):
    if request.user.is_authenticated:
        return redirect('devdmv:index')
    if request.method == 'POST':
        form = SignInForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user:
                    login(request, user)
                    user_signed_in.send(sender=None, user=user, request=request)  # Trigger custom signal
                    messages.success(request, "Successfully signed in")
                    return redirect('devdmv:index')
                else:
                    messages.error(request, "Invalid credentials.")
                    return redirect('devdmv:auth_signin')
            except User.DoesNotExist:
                messages.error(request, "Invalid credentials.")
                return redirect('devdmv:auth_signin')
        else:
            messages.error(request, form.errors.as_text())
    else:
        form = SignInForm()
    return render(request, 'auth/signin.html', {'sign_in_form': form})


def auth_signout(request):
    logout(request)
    messages.success(request, 'Successfully logged out')
    return redirect('devdmv:index')


def auth_recover_account(request):
    if request.method == 'POST':
        password_reset_form = PasswordResetForm(request.POST)
        if password_reset_form.is_valid():
            email = password_reset_form.cleaned_data['email']
            try:
                user = User.objects.get(email=email)
                current_site = get_current_site(request)
                token = utils.generate_user_token(user)
                uid = utils.generate_user_uid(user.uuid)     
                if user.is_email_verified:  
                    send_password_reset_email.delay(user.email, user.full_name, uid, token, current_site.domain)
                    messages.success(request, 'A password reset link has been sent to your email address.')
                    return redirect('devdmv:auth_signin')
                else:
                    send_verification_email.delay(user.email, user.full_name, uid, token, current_site.domain)
                    password_reset_form = PasswordResetForm()
                    messages.error(request, 'Account recovery failed. Please confirm your email by clicking the verification link sent to your inbox.')
                    return redirect('devdmv:auth_signin')
                
            except User.DoesNotExist:
                messages.error(request, 'Unable to recover account. Please check your email and try again.')
                return redirect('devdmv:auth_recover_account')
        else:
            for error in password_reset_form.errors.values():
                messages.error(request, error)
            return redirect('devdmv:auth_recover_account')
    else:
        password_reset_form = PasswordResetForm()
    return render(request, 'auth/recover.html', {'password_reset_form': password_reset_form})

def generate_email_verification(request):
    """Generate an email verification for the user's email using the token."""
    # Trigger the email sending asynchronously
    current_site = get_current_site(request)
    token = utils.generate_user_token(request.user)
    uid = utils.generate_user_uid(request.user.uuid)
    send_verification_email.delay(request.user.email, request.user.full_name, uid, token, current_site.domain)

    if request.user is not None and default_token_generator.check_token(request.user, token):
        messages.success(request, 'Please confirm your email by clicking the verification link sent to your inbox.')
        return redirect('devdmv:view_profile') 
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('devdmv:index')

def auth_email_verification(request, uidb64, token):
    """Verify the user's email using the token."""
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(uuid=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        # If the token is valid, activate the user account
        user.is_email_verified = True
        user.save()
        messages.success(request, 'Your email has been verified successfully.')
        return redirect('devdmv:auth_signin') 
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('devdmv:index')
    

def auth_password_reset_verification(request, uidb64, token):
    """Verify the user's password reset link using the token."""
    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(uuid=uid)
        
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        # If the token is valid, redirect the user to password reset
        messages.success(request, 'Your email has been verified. Please create a new password.')
        return redirect('devdmv:update_user_password', user_uuid=user.uuid, token=token)
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('devdmv:auth_recover_account')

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
        #support_user = utils.get_random_support_user(exclude_users=exclude_users)
        support_user = utils.get_random_support_user(exclude_users=[])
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
    message = Message.objects.create (
        chat=chat,
        sender=request.user,
        content=str(sender_input_text)  # Ensure sender_input_text is converted to string
    )
    if chat.is_ai_mode_active:
        #generated_response = utils.generate_ai_response(request.user, chat, sender_input_text, token_limit)
        generated_response = "AI RESPONDED"
        if generated_response:
            support_user = chat.participants.exclude(id=request.user.id).first()

            # Create and save the response message from openai
            ai_response = Message.objects.create(
                chat=chat,
                sender=support_user,
                content=str(generated_response)  # Ensure sender_input_text is converted to string
            )
            # Send AI-generated response back to Telegram
            if support_user.telegram_url:
                send_telegram_message(support_user.telegram_url, f"Message from {request.user}. Content: {message.content}")
                send_telegram_message(support_user.telegram_url, generated_response)
        else:
              return JsonResponse({'error': f"You have exceeded the limit of {token_limit} tokens per message for free members. Subscribe to continue enjoying AI conversations."}, status=402)

     # Trigger caching task for the user and support user
    cache_chat_messages.delay(request.user.id)
    if chat.is_ai_mode_active and support_user:
        cache_chat_messages.delay(support_user.id)
        
    # Retrieve updated current user's chats
    chat_history = utils.get_user_chat_history(request.user)
    context = {
        'user_updated_chat_history': json.dumps(chat_history),
    }
    return JsonResponse(context, status=200)

def get_messages(request):
    """
    Fetches chat messages for the authenticated user.
    """
    # Ensure the user is authenticated
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required.'}, status=401)

    user_id = request.user.id
    cache_key = f"chat_history_{user_id}"

    # Fetch cached messages or query from the database
    chat_history = cache.get(cache_key)
    if not chat_history:
        # Synchronously fetch and cache if not found
        chat_history = list(utils.get_user_chat_history(request.user))
        cache.set(cache_key, chat_history, timeout=50)

    # Send the chat history back as a response
    return JsonResponse({'user_updated_chat_history': json.dumps(chat_history)}, status=200)


@require_POST
def switch_mode(request, chat_uuid):
    chat = get_object_or_404(Chat, uuid=chat_uuid)
    try:
        incoming_data = json.loads(request.body)
        support_user_data = incoming_data.get('support_user')

        if support_user_data is None:
            return JsonResponse({'status': 'Error occured'}, status=400)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'Invalid JSON format'}, status=400)
    
    support_user = User.objects.get(uuid=support_user_data['userUUID'])

    # Update the is_ai_mode_active field based on the switch_action
    if chat.is_ai_mode_active:
        chat.is_ai_mode_active = False
    else:
        chat.is_ai_mode_active = True
    chat.save()
    if not chat.is_ai_mode_active and support_user.telegram_url:
        send_telegram_message(support_user.telegram_url, "AI responses have been deactivated.")

    chat_history = utils.get_user_chat_history(request.user)
    return JsonResponse({'user_updated_chat_history': json.dumps(chat_history)}, status=200)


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
            #messages.success(request, "Welcome to the website builder!")
            #messages.error(request, "Test error message.")
            #messages.warning(request, "Test warning message.")
            #messages.info(request, "Test info message.")
            #messages.add_message(request, messages.INFO, "Welcome to the website builder!", extra_tags="message")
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
def create_project_start(request):
    if request.method == "POST":
        if not request.user.is_authenticated:
            return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
        #if not request.user.has_active_subscription():  # Add this check
        #    return JsonResponse({'success': False, 'error': 'Active subscription required'}, status=403)
        project = Project.objects.create(owner=request.user, status='draft')
        return JsonResponse({'success': True, 'project_id': str(project.uuid)}, status=201)
    
    context = _get_form_context(request)
    return render(request, 'project_form_step_0.html', context)

def _get_form_context(request, project=None):
    #subscription_form = SubscriptionForm()
    template_categories = TemplateCategory.objects.filter(is_active=True)
    templates = Template.objects.filter(is_active=True)
    project_types = ProjectType.objects.filter(is_active=True).order_by('order')
    features = ProjectFeature.objects.filter(is_active=True).prefetch_related('category')

    existing_features, existing_features_categories = utils.get_existing_features(features)

    return {
        'project_form': {
            'project_id': str(project.uuid) if project else '',
            'current_step': project.current_step if project else 1,
            'completed_steps': project.completed_steps if project and project.completed_steps else [],
            
            'project_name': project.project_name if project else '',
            'project_goal': project.goal if project else '',
            'project_description': project.description if project else '',
            'organization_type': project.organization_type if project and project.organization_type else '',
            'organization_name': project.organization_name if project and project.organization_name else '',
            'organization_industry': project.organization_industry if project and project.organization_industry else '',
            'organization_url': project.organization_url if project and project.organization_url else '',
            'project_budget_slug': project.estimated_budget if project and project.estimated_budget else '',
            
            'domain': project.domain if project else '',
            'project_type_name': project.project_type.name if project and project.project_type else '',
            'project_type_slug':  project.project_type.slug if project and project.project_type else '',
            'project_platform_slug': project.platform if project and project.platform else '',
            'project_goal_slug': project.goal if project and project.goal else '',
            

            'selectable_project_type_choices': json.dumps(utils.get_existing_project_types(project_types), cls=DjangoJSONEncoder),
            'selectable_template_choices': json.dumps(utils.get_existing_templates(templates), cls=DjangoJSONEncoder),
            'selectable_template_category_choices':json.dumps(utils.get_existing_template_categories(template_categories), cls=DjangoJSONEncoder),
            'selectable_org_type_choices': json.dumps(ORGANIZATION_TYPE_CHOICES, cls=DjangoJSONEncoder),
            'selectable_industry_choices': json.dumps(INDUSTRY_CHOICES, cls=DjangoJSONEncoder),
            'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES, cls=DjangoJSONEncoder),
            'selectable_project_goal_choices': json.dumps(MAIN_CHALLENGE_CHOICES, cls=DjangoJSONEncoder),
            'selectable_feature_choices': json.dumps(existing_features, cls=DjangoJSONEncoder),
            'selectable_feature_categories_choices': json.dumps(existing_features_categories, cls=DjangoJSONEncoder),
            'selectable_project_budget_choices': json.dumps(ESTIMATED_BUDGET_CHOICES, cls=DjangoJSONEncoder),
        }
    }

def create_project_step(request, project_id=None):
    # Ensure the user is authenticated and owns the project
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
    try:
        project = Project.objects.get(uuid=project_id, owner=request.user)
    except Project.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Project not found'}, status=404)

    if request.method == "POST":
        data = json.loads(request.body)
        project_form_data = data.get('project_form', {})
        submitted_step = int(project_form_data.get('current_step', 1))  # <-- Use this, not project.current_step
        
        if submitted_step not in range(1, 7):
            return JsonResponse({'success': False, 'error': 'Invalid step'}, status=400)


        handlers = {
            1: _handle_step_1,
            2: _handle_step_2,
            3: _handle_step_3,
            4: _handle_step_4,
            5: _handle_step_5,
            6: _handle_step_6,
            # Add more handlers as steps are implemented
        }
        handler = handlers.get(submitted_step, lambda r, p, s: JsonResponse({'success': False, 'error': 'Step not implemented'}, status=501))
        try:
            return handler(request, project, submitted_step)  # <-- Pass step explicitly
        except Exception as e:
            print(f"Error in step {project.current_step} for project {project_id}: {str(e)}")
            return JsonResponse({'success': False, 'error': 'Internal server error'}, status=500)

    context = _get_form_context(request, project)
    return render(request, 'project_form.html', context)



def update_project_progress(project, submitted_step: int, total_steps: int = 6):
    project.completed_steps = project.completed_steps or []

    if submitted_step not in project.completed_steps:
        project.completed_steps.append(submitted_step)
        project.completed_steps = sorted(set(project.completed_steps))

    # The logic: current_step = first incomplete step after the current one
    incomplete = sorted(set(range(1, total_steps + 1)) - set(project.completed_steps))
    if incomplete:
        # If user just submitted step 1 and steps 2, 3 are still incomplete → move to step 2
        project.current_step = min([i for i in incomplete if i > submitted_step] or incomplete)
    else:
        # All steps done
        project.current_step = total_steps + 1
    project.save()


def _handle_step_1(request, project, submitted_step):
    try:
        data = json.loads(request.body)
        project_data = data.get('project', {})
        organization_data = data.get('organization', {})
        
        project_goal_slug =  project_data.get('goal_slug', '')
        project_description =  project_data.get('description', '')
        organization_slug =  organization_data.get('type', '')

        if not project_goal_slug or not project_description or not organization_slug:
            return JsonResponse({'success': False, 'error': 'Please fill out all required fields and try again.'}, status=400)

        form_data = {
            'project_name': project_data.get('project_name', ''),
            'goal': project_goal_slug,
            'description': project_description,
            'organization_type': organization_slug,
        }
        form = Step1Form(form_data, instance=project, owner=request.user)

        if form.is_valid():
            form.save()
            update_project_progress(project, submitted_step)  # <-- use this
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                'project_goal': project.goal,
                #'project_type_slug': project.project_type.slug,
                'project_description': project.description,
                'completed_steps': project.completed_steps,
            })
        print(f"[views.py] Step 1 Form Errors: {form.errors}")
        return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)

    except Exception as e:
        print(f"[views.py] Step 1 Exception: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

    except Exception as e:
        print(f'[views.py] Step 1 Exception: {e}')
        return JsonResponse({'success': False, 'error': f'Step 1 error: {str(e)}'}, status=400)
    
def _handle_step_2(request, project, submitted_step):
    try:
        data = json.loads(request.body)
        project_data = data.get('project', {})
        organization_data = data.get('organization', {})
        
        organization_name = organization_data.get('name', '')
        organization_industry_slug = organization_data.get('industry', '')
        project_name = project_data.get('project_name', '')

        if not organization_name or not organization_industry_slug or not project_name:
            return JsonResponse({'success': False, 'error': 'All fields are required.'}, status=400)

        form_data = {
            'project_name': project_name,
            'organization_name': organization_name,
            'organization_industry': organization_industry_slug,
            'organization_url': organization_data.get('existing_website_url', ''),
            'estimated_budget': project_data.get('estimated_budget', ''),
            'project_domain': project_data.get('domain', ''),
        }
        print(f"[views.py] Step 2 Form Data: {form_data}")
        form = Step2Form(form_data, instance=project, owner=request.user)

        if form.is_valid():
            form.save()
            update_project_progress(project, submitted_step)  # <-- use this
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                #'project_goal': project.goal,
                'completed_steps': project.completed_steps,
            })
        print(f"[views.py] Step 2 Form Errors: {form.errors}")
        return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)

    except Exception as e:
        print(f"[views.py] Step 2 Exception: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

    except Exception as e:
        print(f'[views.py] Step 2 Exception: {e}')
        return JsonResponse({'success': False, 'error': f'Step 2 error: {str(e)}'}, status=400)

        #selected_features = data.get('features', {}).get('selected_features', [])

        #for feature_data in selected_features:
        #    feature = get_object_or_404(ProjectFeature, uuid=feature_data['uuid'])
        #    if not feature.has_prerequisites_met(project):
        #        return JsonResponse({'success': False, 'error': f'Prerequisite missing for {feature.name}'}, status=400)
            
         #   ProjectFeatureSelection.objects.update_or_create(
         #       project=project, feature=feature,
        #        defaults={'price_at_selection': Decimal(str(feature_data['price'])), 'pricing_type': feature.pricing_type}
        #    )

        #project.save()  # Update pricing_summary


def _handle_step_3(request, project, submitted_step):
    base_prices = {'Starter': Decimal('9.00'), 'Pro': Decimal('19.00'), 'E-Commerce': Decimal('49.00')}
    one_time_base_prices = {'Starter': Decimal('99.00'), 'Pro': Decimal('249.00'), 'E-Commerce': Decimal('499.00')}
    
    try:
        data = json.loads(request.body)
        selected_features = data.get('features', {}).get('selected_features', [])
        payment_data = data.get('payment', {})
        print(selected_features)
        print(payment_data)
        
        payment_type = project.payment_type  # From Step 1
        expected_one_time_cost = one_time_base_prices[project.project_type.default_plan] if payment_type == 'one-time' else Decimal('0.00')
        expected_recurring_cost = base_prices[project.project_type.default_plan] if payment_type == 'recurring' else Decimal('0.00')

        for feature in selected_features:
            price = Decimal(str(feature['price']))
            if feature['pricing_type'] == 'one-time':
                expected_one_time_cost += price
            elif feature['pricing_type'] == 'recurring':
                expected_recurring_cost += price

        if Decimal(str(payment_data.get('total_one_time_cost', '0'))) != expected_one_time_cost or \
           Decimal(str(payment_data.get('total_recurring_cost', '0'))) != expected_recurring_cost:
            return JsonResponse({'success': False, 'error': 'Cost mismatch'}, status=400)

        with transaction.atomic():
            subscription = UserSubscription.objects.create(
                user=request.user,
                subscription_plan=project.project_type.default_plan,
                base_price=base_prices[project.project_type.default_plan] if project.payment_type == 'recurring' else Decimal('0.00'),
                features={f['uuid']: Decimal(str(f['price'])) for f in selected_features if f['pricing_type'] == 'recurring'}
            )
            
            subscription_data = {
                'subscription_plan': project.project_type.default_plan,
                'base_price': base_prices[project.project_type.default_plan] if payment_type == 'recurring' else Decimal('0.00'),
                'features': {f['uuid']: Decimal(str(f['price'])) for f in selected_features if f['pricing_type'] == 'recurring'}
            }
            subscription_form = SubscriptionForm(data=subscription_data, user=request.user)
            if not subscription_form.is_valid():
                return JsonResponse({'success': False, 'errors': subscription_form.errors.as_json()}, status=400)

            #subscription = subscription_form.save()

            stripe.api_key = settings.STRIPE_SECRET_KEY
            customer = stripe.Customer.create(email=request.user.email, name=request.user.username)

            if expected_one_time_cost > 0:
                charge = stripe.Charge.create(
                    amount=int(expected_one_time_cost * 100),
                    currency='usd',
                    customer=customer.id,
                    source=payment_data.get('stripe_token'),
                    description=f"One-time payment for {project.project_name}"
                )
                project.payment_transaction_id = charge.id

            if expected_recurring_cost > 0:
                items = [{'price': settings.STRIPE_PRICE_IDS[project.project_type.default_plan]}] if payment_type == 'recurring' else []
                for feature in selected_features:
                    if feature['pricing_type'] == 'recurring' and Decimal(str(feature['price'])) > 0:
                        feature_obj = ProjectFeature.objects.get(uuid=feature['uuid'])
                        if feature_obj.stripe_price_id:
                            items.append({'price': feature_obj.stripe_price_id})
                if items:
                    stripe_subscription = stripe.Subscription.create(
                        customer=customer.id,
                        items=items,
                        expand=['latest_invoice.payment_intent'],
                    )
                    subscription.stripe_subscription_id = stripe_subscription.id
                    subscription.save()
                    project.subscription_plan = subscription

            project.pricing_summary = {'one_time': float(expected_one_time_cost), 'recurring': float(expected_recurring_cost)}
            project.status = 'pending'  # Ready for generation
            update_project_progress(project, submitted_step)
            project.save()

        return JsonResponse({'success': True, 'next_step': f'/apps/{project.uuid}/complete/'}, status=200)

    except stripe.error.StripeError as e:
        return JsonResponse({'success': False, 'error': f'Payment error: {str(e)}'}, status=400)
    except (json.JSONDecodeError, KeyError) as e:
        return JsonResponse({'success': False, 'error': f'Invalid payment data: {str(e)}'}, status=400)

def _handle_step_4(request, project):
    # Handle step 4 logic here
    pass

def _handle_step_5(request, project):
    # Handle step 5 logic here
    pass

def _handle_step_6(request, project):
    # Handle step 6 logic here
    pass

def create_project_complete(request, project_id):
    try:
        project = Project.objects.get(uuid=project_id, owner=request.user)
        project.status = 'completed'  # Update status
        project.save()
        # call_command('generate_website', str(project.uuid))
        messages.success(request, 'New app has been created successfully!')
        return JsonResponse({'success': True, 'project_uuid': str(project.uuid)}, status=201)
    except Project.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Project not found'}, status=404)
    

###
def create_project(request):
    if request.method == 'POST':
        try:
            # Parse incoming JSON data
            incoming_data = json.loads(request.body)
            project_data = incoming_data.get('projectFormData', {})

            # Ensure user is authenticated
            if not request.user.is_authenticated:
                return JsonResponse({'success': False, 'error': 'Authentication required'}, status=401)
                        
            ### Step 1: Validate and Extract Core Data
            project_type = get_object_or_404(ProjectType, default_plan=project_data['project_type'])
            template = get_object_or_404(Template, uuid=project_data.get('template', {}).get('uuid', ''))
            payment_data = project_data.get('payment', {})
            
            plan = project_type.default_plan  # Use this for payment logic
            # Validate plan consistency
            if project_type.default_plan != payment_data.get('plan'):
                return JsonResponse({'success': False, 'error': 'Plan does not match project type.'}, status=400)

            # Prepare Project Form Data
            form_data = {
                'project_name': project_data.get('project', {}).get('name', ''),
                'description': project_data.get('project', {}).get('description', ''),
                'project_type': project_type.id,
                'template': template.id,
                'platform': project_data.get('project', {}).get('platform', ''),
                'domain': project_data.get('project', {}).get('domain') if project_data.get('project', {}).get('custom_domain_enabled', False) else None,
                'status': 'pending',
                'organization_name': project_data.get('organization', {}).get('name', ''),
                'organization_type': project_data.get('organization', {}).get('type', ''),
                'organization_industry': project_data.get('organization', {}).get('industry', ''),
                'organization_address': project_data.get('organization', {}).get('address', ''),
                'contact_email': project_data.get('user', {}).get('email', ''),
                'contact_phone': project_data.get('user', {}).get('phone', ''),
                'organization_url': project_data.get('user', {}).get('current_website_url', ''),
                'payment_type': payment_data.get('payment_type', 'recurring'),
            }
            print(f'Formed DATA for Forms.py: {form_data}')
            
            # Initialize and Validate Project Form
            project_form = ProjectForm(data=form_data, owner=request.user)
            if not project_form.is_valid():
                return JsonResponse({'success': False, 'errors': project_form.errors.as_json()}, status=400)
            
            # Save Project (without committing yet)
            project = project_form.save(commit=False)
            project.owner = request.user
            project.project_type = project_type
            project.save()
            
            ### Step 2: Handle Features
            selected_features = project_data.get('features', {}).get('selected_features', [])
            for feature_data in selected_features:
                feature = get_object_or_404(ProjectFeature, uuid=feature_data['uuid'])
                ProjectFeatureSelection.objects.create(
                    project=project,
                    feature=feature,
                    price_at_selection=Decimal(str(feature_data['price'])),
                    pricing_type=feature_data['pricing_type']
                )
                
            ### Step 3: Handle Subscription and Payment
            #payment_data = project_data.get('payment', {})
            #payment_type = payment_data.get('payment_type', 'recurring')  # Default to recurring
            
            base_prices = {'Starter': Decimal('9.00'), 'Pro': Decimal('19.00'), 'E-Commerce': Decimal('49.00')}
            one_time_base_prices = {'Starter': Decimal('99.00'), 'Pro': Decimal('249.00'), 'E-Commerce': Decimal('499.00')}
            expected_one_time_cost = one_time_base_prices[project_type.default_plan] if form_data['payment_type'] == 'one-time' else Decimal('0.00')
            expected_recurring_cost = base_prices[project_type.default_plan] if form_data['payment_type'] == 'recurring' else Decimal('0.00')

            for feature in selected_features:
                price = Decimal(str(feature['price']))
                if feature['pricing_type'] == 'one-time':
                    expected_one_time_cost += price
                elif feature['pricing_type'] == 'recurring':
                    expected_recurring_cost += price
                # Included features (price=0) are skipped
                    
            provided_one_time_cost = Decimal(str(payment_data.get('total_one_time_cost', '0')))
            provided_recurring_cost = Decimal(str(payment_data.get('total_recurring_cost', '0')))     
            if expected_one_time_cost != provided_one_time_cost or expected_recurring_cost != provided_recurring_cost:
                return JsonResponse({'success': False, 'error': 'Cost mismatch detected.'}, status=400)

            # Subscription setup
            subscription_data = {
                'subscription_plan': project_type.default_plan,
                'base_price': base_prices[project_type.default_plan] if form_data['payment_type'] == 'recurring' else Decimal('0.00'),
                'features': {f['uuid']: Decimal(str(f['price'])) for f in selected_features if f['pricing_type'] == 'recurring'}
            }
            subscription_form = SubscriptionForm(data=subscription_data)
            if not subscription_form.is_valid():
                return JsonResponse({'success': False, 'errors': subscription_form.errors.as_json()}, status=400)
            
            # Save Subscription (without committing yet)
            subscription = subscription_form.save(commit=False)
            subscription.user = request.user # Set user here
            project.pricing_summary = {'one_time': float(expected_one_time_cost), 'recurring': float(expected_recurring_cost)}

            ### STEP 4: Stripe Payment Processing
            stripe.api_key = settings.STRIPE_SECRET_KEY
            customer = stripe.Customer.create(
                email=request.user.email,
                name=request.user.username,
            )
            
            # Handle One-Time Payment (if applicable)
            if expected_one_time_cost > 0:
                charge = stripe.Charge.create(
                    amount=int(expected_one_time_cost * 100),
                    currency='usd',
                    customer=customer.id,
                    source=payment_data.get('stripe_token'),
                    description=f"One-time payment for {project.project_name}"
                )
                project.payment_transaction_id = charge.id
            
            # Handle Recurring Subscription
            if expected_recurring_cost > 0:
                items = []
                if form_data['payment_type'] == 'recurring':
                    items.append({'price': settings.STRIPE_PRICE_IDS[project_type.default_plan]})
                for feature in selected_features:
                    if feature['pricing_type'] == 'recurring' and Decimal(str(feature['price'])) > 0:
                        feature_obj = ProjectFeature.objects.get(uuid=feature['uuid'])
                        if feature_obj.stripe_price_id:
                            items.append({'price': feature_obj.stripe_price_id})
                
                if items:
                    stripe_subscription = stripe.Subscription.create(
                        customer=customer.id,
                        items=items,
                        expand=['latest_invoice.payment_intent'],
                    )
                    subscription.stripe_subscription_id = stripe_subscription.id
                    subscription.save()
                    project.subscription_plan = subscription
                
            # Save Server Config (if provided)
            server_config = project_data.get('metadata', {}).get('server_config', {})
            if server_config:
                ServerConfig.objects.create(project=project, **server_config)
                    
            ### STEP 5 Finalize Project Save
            project.save()

            ### Step Final: Trigger Management Command
            #call_command('generate_website', str(project.uuid))

            # Success Response
            messages.success(request, 'New app has been created successfully!')
            return JsonResponse({'success': True, 'project_uuid': str(project.uuid)}, status=201)   

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON format'}, status=400)
        except (ProjectType.DoesNotExist, Template.DoesNotExist, ProjectFeature.DoesNotExist):
            return JsonResponse({'success': False, 'error': 'Invalid selection (category, template, or feature)'}, status=400)
        except stripe.error.StripeError as e:
            return JsonResponse({'success': False, 'error': f'Payment error: {str(e)}'}, status=400)
        except KeyError as e:
            return JsonResponse({'success': False, 'error': f'Missing data: {str(e)}'}, status=400)
        except Exception as e:
            return JsonResponse({'success': False, 'error': f'Unexpected error: {str(e)}'}, status=500)

    else: # GET Request
        subscription_form = SubscriptionForm()
        is_user_authenticated = request.user.is_authenticated
        template_categories = TemplateCategory.objects.filter(is_active=True)
        templates = Template.objects.filter(is_active=True)
        
        project_types = ProjectType.objects.filter(is_active=True).order_by('order')
        features = ProjectFeature.objects.filter(is_active=True)

        # Fetch selectable choices via utility functions
        existing_template_categories = utils.get_existing_template_categories(template_categories)
        existing_templates = utils.get_existing_templates(templates)
        
        existing_project_types = utils.get_existing_project_types(project_types)  # New function
        existing_features, existing_features_categories = utils.get_existing_features(features)
        

        # Pass the selectable choices to the template as context
        context = {
            'subscription_form': subscription_form,
            'is_user_authenticated': is_user_authenticated,
            
            'selectable_project_type_choices':  json.dumps(PROJECT_TYPE_CHOICES),
            'selectable_org_type_choices':  json.dumps(ORGANIZATION_TYPE_CHOICES),
            'selectable_industry_choices':  json.dumps(INDUSTRY_CHOICES),
            'selectable_template_category_choices': json.dumps(existing_template_categories, cls=DjangoJSONEncoder),
            'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES),
            'selectable_template_choices': json.dumps(existing_templates),
            'selectable_project_type_choices': json.dumps(existing_project_types, cls=DjangoJSONEncoder),
            'selectable_feature_choices': json.dumps(existing_features, cls=DjangoJSONEncoder),
            'selectable_feature_categories_choices': json.dumps(existing_features_categories, cls=DjangoJSONEncoder),
            'hide_navbar': True,
            'hide_floating_commands': True,
            'STRIPE_PUBLISHABLE_KEY': settings.STRIPE_PUBLISHABLE_KEY,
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
    return render(request, 'index3.html', context)

@group_required('admin', 'support', 'enterprise', 'pro', 'basic', 'free')
def search_domain(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            keyword_domain = data.get('keyword_domain_value')
            tld_offset = data.get('tld_offset', 0)  # Default to 0

            if not keyword_domain:
                return JsonResponse({'error': 'No values provided'}, status=400)

            # Call Celery task asynchronously
            available_domains = check_domain_availability(keyword_domain, tld_offset)

            domain_results = []
            for item in available_domains:
                tld = item['tld']  # Extract TLD from response
                try:
                    pricing = DomainPricing.objects.filter(tld=tld).first()
                    price = float(20 + pricing.registration_price) if pricing and pricing.registration_price else 'N/A'
                    if isinstance(price, float):
                        price = round(price, 2)  # Format to 2 decimal places
                except Exception as e:
                    print(f"Error fetching pricing for {item['domain_name']}: {str(e)}")
                    price = 'N/A'

                domain_results.append({
                    'index': item['index'],
                    'domain_name': item['domain_name'],
                    'tld': tld,
                    'status': item['status'],
                    'price': price
                })
            
            return JsonResponse({'domain_results': domain_results, 'total': len(domain_results)}, status=200)

        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON format in request'}, status=400)
        except Exception as e:
            return JsonResponse({'error': f'Unexpected error: {str(e)}'}, status=500)
#################### End Project Views ########################        
                
                

################### Subscription Views ##########################           
def view_subscription(request):
    if not request.user.has_active_subscription():
        messages.warning(request, "No active subscription found.")
        return redirect('devdmv:index')
    try:
        subscription = UserSubscription.objects.get(user=request.user, is_active=True)
        if subscription.is_renewal_due_soon(days=7):
            messages.info(request, "Your subscription renews soon!")
        return render(request, 'pages/subscription.html', {'subscription': subscription})
    except UserSubscription.DoesNotExist:
        messages.error(request, "Subscription not found.")
        return redirect('devdmv:index')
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
        user_projects = Project.objects.filter(owner=user).order_by('-created_date')
    else:
        user = request.user
        user_projects = Project.objects.all().order_by('-created_date')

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
        'social_media_form': social_media_form,
        'user_projects': user_projects,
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


def update_user_password(request, user_uuid, token):
    try:
        user = User.objects.get(uuid=user_uuid)
    except User.DoesNotExist:
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            new_password_form = NewPasswordForm(request.POST)
            if new_password_form.is_valid():
                new_password = new_password_form.cleaned_data['new_password']
                user.set_password(new_password)  # Set the new password
                user.save()
                # Optional: Automatically log the user in after password reset
                # login(request, user)
                
                # Optional: To keep the user’s session active if already logged in
                # update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been reset successfully.')
                
                # Optional: Automatically log the user in after password reset
                # login(request, user)

                return redirect('devdmv:auth_signin')
            else:
                messages.error(request, 'Please correct the errors and try again.')
        else:
            new_password_form = NewPasswordForm()
        return render(request, 'auth/set_password.html', {
            'new_password_form': new_password_form,
            'token': token,
            'user_uuid': user_uuid
        })
    else:
        messages.error(request, 'The reset link is invalid or has expired.')
        return redirect('devdmv:auth_recover_account')
    
    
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
    project_types = ProjectType.objects.filter(is_active=True)
    templates = Template.objects.filter(is_active=True)

    # Fetch selectable choices via utility functions
    existing_categories = utils.get_existing_categories(project_types)
    existing_templates = utils.get_existing_templates(templates)

    # Pass the selectable choices to the template as context
    context = {
        'is_user_authenticated': is_user_authenticated,
        'selectable_category_choices': json.dumps(existing_categories),
        'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES),
        'selectable_templates_choices': json.dumps(existing_templates),
    }
    return render(request, 'index2.html', context)

################### Archived Code ###################     
""" 
@group_required('admin', 'support', 'enterpise', 'pro', 'basic', 'free')
def checkout(request):
    from datetime import timedelta
    from django.utils.timezone import now
    if request.method == 'POST':
        try:
            form = CheckoutForm(data=request.POST)
            if form.is_valid():
                project_uuid = form.cleaned_data['project_uuid']
                subscription_plan = form.cleaned_data['subscription_plan']

                # Retrieve the project
                project = get_object_or_404(Project, uuid=project_uuid, owner=request.user)

                # Retrieve or create Stripe customer
                customer = stripe.Customer.create(email=request.user.email, name=request.user.username)

                # Create Stripe subscription
                price_id = settings.STRIPE_PRICE_IDS[subscription_plan]
                subscription = stripe.Subscription.create(
                    customer=customer.id,
                    items=[{'price': price_id}],
                )

                # Save subscription details
                UserSubscription.objects.update_or_create(
                    user=request.user,
                    defaults={
                        'subscription_plan': subscription_plan,
                        'stripe_subscription_id': subscription.id,
                        'subscription_start_date': now(),
                        'subscription_end_date': now() + timedelta(days=30),
                        'payment_status': 'active',
                    }
                )
                project.subscription_plan = UserSubscription.objects.get(user=request.user)
                project.save()

                return JsonResponse({'success': True, 'subscription_id': subscription.id}, status=200)

            return JsonResponse({'success': False, 'errors': form.errors}, status=400)

        except stripe.error.StripeError as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'success': False, 'error': 'GET method not allowed.'}, status=405)
    
def create_project(request):
    if request.method == 'POST':
        try:
            # Parse incoming JSON data
            incoming_data = json.loads(request.body)
            print(incoming_data)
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
            subscription_form = SubscriptionForm(form_data)
            
            if project_form.is_valid() and subscription_form.is_valid():
                 # Create the project and link it to the user
                project = project_form.save(commit=False)
                project.owner = request.user
                project_form.save()
                project_uuid = project_form.instance.uuid

                # Now handle subscription
                subscription = subscription_form.save(commit=False)
                subscription.user = request.user
                subscription.save()
                
                # Create Stripe customer and subscription
                customer = stripe.Customer.create(
                    email=request.user.email,
                    name=request.user.username,
                )
                # Assume that you have a price ID from Stripe that corresponds to your plan
                subscription_data = stripe.Subscription.create(
                    customer=customer.id,
                    items=[{'price': 'your_price_id_here'}],  # Replace with your Stripe price ID
                )
                # Store Stripe subscription ID and other details in the UserSubscription model
                subscription.stripe_subscription_id = subscription_data['id']
                subscription.save()
                
                # Display success message and return the project UUID
                messages.success(request, 'New app has been created successfully!')
                return JsonResponse({'success':True, 'project_result_uuid': project_uuid}, status=200)
                # Redirect to a confirmation page
                #return redirect('project_confirmation', project_id=project.id)

            else:
                # Return the form errors in the response
                return JsonResponse({'success': False, 'error': project_form.errors}, status=400)
                # If the forms are not valid, render the same page with error messages
                #return render(request, 'project/create_project.html', {'project_form': project_form, 'subscription_form': subscription_form})

        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON format.'}, status=400)
        except Category.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Invalid category selected.'}, status=400)
        except Template.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Invalid template selected.'}, status=400)

    else:
        subscription_form = SubscriptionForm()
          
        is_user_authenticated = request.user.is_authenticated
        # Handle the GET request for rendering the form
        categories = Category.objects.filter(is_active=True)
        templates = Template.objects.filter(is_active=True)
        features = ProjectFeature.objects.filter(is_active=True)

        # Fetch selectable choices via utility functions
        existing_categories = utils.get_existing_categories(categories)

        existing_templates = utils.get_existing_templates(templates)
        existing_features, existing_features_categories = utils.get_existing_features(features)

        # Pass the selectable choices to the template as context
        context = {
            'subscription_form': subscription_form,
            'is_user_authenticated': is_user_authenticated,
            'selectable_project_type_choices':  json.dumps(PROJECT_TYPE_CHOICES),
            'selectable_org_type_choices':  json.dumps(ORGANIZATION_TYPE_CHOICES),
            'selectable_industry_choices':  json.dumps(INDUSTRY_CHOICES),
            'selectable_category_choices': json.dumps(existing_categories, cls=DjangoJSONEncoder),
            'selectable_webplatform_choices': json.dumps(WEB_PLATFORM_CHOICES),
            'selectable_template_choices': json.dumps(existing_templates),
            'selectable_feature_choices': json.dumps(existing_features, cls=DjangoJSONEncoder),
            'selectable_feature_categories_choices': json.dumps(existing_features_categories, cls=DjangoJSONEncoder),
            'hide_navbar': True,
            'hide_floating_commands': True,
        }
        return render(request, 'project_form.html', context)
        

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