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

from devdmv.models import User, IPAddress, Notification
from devdmv.forms import LoginForm, EditUserForm, UserUsernameForm, UserSocialMediaForm
from devdmv.signals import user_signed_in
import json
import requests

from . import utils
from . import validator
from .decorators import group_required

# Create your views here.
def index(request):
    if request.user:
        return render(request, 'index.html')
    else:
        return render(request, 'pages/coming-soon.html')

def contact_us(request):
    return render(request, 'contact-us.html')
    
def auth_signup(request):
    if request.method == 'POST':
        email = request.POST.get('email')   
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        password = request.POST.get('password')
        
        if not settings.DEBUG:
            recaptcha_response = request.POST.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()

            if not result.get('success'):
                messages.error(request, 'Invalid reCAPTCHA. Please try again.')
                return redirect('devdmv:auth_signup')
                
        # Validate email and password
        if not email or not password:
            messages.error(request, 'Missing an email address or a password.')
            return redirect('devdmv:auth_signup')
        
        # Validate name and last name
        if not first_name or not last_name:
            messages.error(request, 'Missing first name or last name.')
            return redirect('devdmv:auth_signup')

        # Additional email validation
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Invalid email format.')
            return redirect('devdmv:auth_signup')

        # Password validation
        try:
            validate_password(password)
        except ValidationError as e:
            messages.error(request, ' • '.join(e.messages))
            return redirect('devdmv:auth_signup')

        # Check if user with same email already exists
        if User.objects.filter(email=email).exists():
            messages.error(request, "A user with this email already exists!")
            return redirect('devdmv:auth_signup')
   
        # Generate a username based on first and last name
        generated_username = utils.generate_username(first_name, last_name)
        
        # Create the user
        user = User.objects.create_user(
            username=generated_username,
            email=email,
            password=password,
            first_name=first_name.title(),
            last_name=last_name.title(),
            full_name=f"{first_name.title()} {last_name.title()}",
        )

        # Log the user in
        authenticated_user = authenticate(username=generated_username, password=password)
        login(request, authenticated_user)
        
        # Send a verification email
        current_site = get_current_site(request)
        #send_verification_email(current_site, str(user.userprofile.uuid))

        messages.success(request, 'Your account has been successfully created.')
        # Redirect to a success page
        return redirect('devdmv:index')
    return render(request, 'auth/signup.html')

def auth_signin(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')

            if request.get_host() != 'localhost:8000':
                recaptcha_response = request.POST.get('g-recaptcha-response')
                data = {
                    'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                    'response': recaptcha_response
                }
                r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
                result = r.json()

                if not result.get('success'):
                    messages.error(request, 'Invalid reCAPTCHA. Please try again.')
                    return redirect('devdmv:auth_signin')
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user is not None:
                    # Authentication successful, proceed with further actions or redirect
                    login(request, user)
                    user_signed_in.send(sender=None, email=user.email)
                    messages.success(request, "Successfully signed in")
                    return redirect('devdmv:index')
                else:
                    messages.error(request, "Invalid credentials")
                    return redirect('devdmv:index')
            except User.DoesNotExist:
                messages.error(request, "User doesn't exist")
                return redirect('devdmv:index')
    else:
        form = LoginForm()
    return render(request, 'auth/signin.html', {'form': form})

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

#@group_required('admin')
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



    