from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect, HttpResponseServerError, StreamingHttpResponse, HttpResponseBadRequest
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_POST

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group
from django.conf import settings

from devdmv.models import User, IPAddress, Notification, Chat, ChatDialogue
from devdmv.forms import EditUserForm, UserUsernameForm, UserSocialMediaForm, SignUpForm, SignInForm, HeaderSignInForm
from devdmv.signals import user_signed_in
import json
import requests

from . import utils
from . import validator
from .decorators import group_required

# Create your views here.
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
                    messages.error(request, "Invalid credentials")
                    return redirect('devdmv:auth_signin')
            except User.DoesNotExist:
                messages.error(request, "User doesn't exist")
                return redirect('devdmv:auth_signin')
        else:
            for error in form.errors.values():
                messages.error(request, error)
            return redirect('devdmv:auth_signin')
    else:
        if request.user:
            form = HeaderSignInForm()
            return render(request, 'index.html', {'header_sign_in_form': form})
        else:
            return render(request, 'pages/coming-soon.html')

def contact_us(request):
    return render(request, 'contact-us.html')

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
                    messages.error(request, "Invalid credentials")
                    return redirect('devdmv:auth_signin')
            except User.DoesNotExist:
                messages.error(request, "User doesn't exist")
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

def display_support(request):
    return render(request, 'support.html')    

def view_profile(request, user_uuid=None):
    user_form = EditUserForm(initial={
        'first_name': request.user.first_name if request.user.first_name else '',
        'last_name': request.user.last_name if request.user.last_name else '',
        'email': request.user.email if request.user.email else '',
        'phone_number': request.user.phone_number if request.user.phone_number else '',
    })
    user_username_form = UserUsernameForm
    social_media_form = UserSocialMediaForm(initial={
        'linkedin_url': request.user.linkedin_url if request.user.linkedin_url else '',
        'facebook_url': request.user.facebook_url if request.user.facebook_url else '',
        'twitter_url': request.user.twitter_url if request.user.twitter_url else '',
        'github_url': request.user.github_url if request.user.github_url else '',
    })
    return render(request, 'profile.html', {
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
    return render(request, 'profile.html', {'user_form': user_form})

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
    return render(request, 'profile.html', {'user_social_media_form': user_social_media_form})

def display_notifications(request):
    user_notifications = Notification.objects.filter(user=request.user).exclude(status='dismissed').order_by('-created_date') if request.user else []   
    notifications_history = utils.generate_notifications_history(request.user, user_notifications)

    context = {
        'all_notifications': json.dumps(notifications_history)
    }
    return render(request, 'notifications.html', context)

@require_POST
def update_notification_status(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        uuid = data.get('uuid')
        status = data.get('status')
        print(data)
        print(request.user)
        try:
            notification = Notification.objects.get(uuid=uuid, user=request.user)
            notification.status = status
            notification.save()
            print("Here")
        except Notification.DoesNotExist:
            return JsonResponse({'error': 'Notification not found'}, status=404)
                    
        # Fetch the updated list of notifications
        updated_notifications = Notification.objects.filter(user=request.user).exclude(status='dismissed').order_by('-created_date')
        updated_notifications_history = utils.generate_notifications_history(request.user, updated_notifications)
        return JsonResponse({'updated_notifications': updated_notifications_history})
    return redirect('devdmv:display_notifications')

@group_required('admin')
def display_users(request):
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
    return render(request, 'users.html', {'usersList': json.dumps(users_list)})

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
                return redirect('devdmv:display_users')
            else:
                messages.error(request, "No group selected.")
                return redirect('devdmv:display_users')
        except Group.DoesNotExist:
            messages.error(request, "Selected group does not exist.")
            return redirect('devdmv:display_users')
    else:
        messages.error(request, "Method not allowed.")
        return redirect('devdmv:display_users')

def view_chat(request, chat_id=None):
    if request.method == 'POST':
        incoming_data = json.loads(request.body)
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

def temp(request):
    return render(request, 'chat2.html')