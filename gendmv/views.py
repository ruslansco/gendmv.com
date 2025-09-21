from django import forms
from django.shortcuts import render
from django.http import HttpResponse, JsonResponse, HttpResponseRedirect, HttpResponseServerError, StreamingHttpResponse, HttpResponseBadRequest
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.core.serializers.json import DjangoJSONEncoder  
from django.core.exceptions import ValidationError, PermissionDenied
from django.core.validators import validate_email
from django.core.cache import cache
from django.contrib import messages
from django.utils.http import urlsafe_base64_decode
from django.utils import timezone
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.models import Group
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from datetime import timedelta
from django.views import View
from django.db import transaction

from gendmv.choices import CATEGORY_CHOICES, ESTIMATED_BUDGET_CHOICES, WEB_PLATFORM_CHOICES, INDUSTRY_CHOICES, ORGANIZATION_TYPE_CHOICES, PROJECT_TYPE_CHOICES, MAIN_CHALLENGE_CHOICES
from gendmv.models import User, IPAddress, Notification, Chat, Message, UserSubscription, ProjectType, Project, TemplateCategory, Template, ProjectFeature, DomainPricing, ProjectFeatureSelection, ServerConfig, Email, SupportTicket, SupportTicketResponse, PaymentTransaction, SUPPORT_TICKET_CATEGORY_CHOICES, SUPPORT_TICKET_PRIORITY_CHOICES, SUPPORT_TICKET_STATUS_CHOICES
from gendmv.forms import EditUserForm, UserUsernameForm, UserSocialMediaForm, SignUpForm, SignInForm, HeaderSignInForm, ProjectForm, UserProfileImageForm, VerificationForm, PasswordResetForm, NewPasswordForm, PasswordResetNewPasswordForm, SubscriptionForm, Step1Form, Step2Form, Step3Form, Step4Form, Step5Form, SupportTicketForm
from gendmv.signals import user_signed_in
from decimal import Decimal
import json
import requests
import stripe
import logging

from . import utils
from . import validator
from . import selectors
from .services import GoogleRawLoginCredentials, GoogleRawLoginFlowService
from .decorators import group_required
from .tasks import send_verification_email, send_password_reset_email, send_telegram_message, cache_chat_messages, check_domain_availability

# Set up logging
logger = logging.getLogger(__name__)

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
                return redirect('gendmv:view_users')
            else:
                messages.error(request, "No group selected.")
                return redirect('gendmv:view_users')
        except Group.DoesNotExist:
            messages.error(request, "Selected group does not exist.")
            return redirect('gendmv:view_users')
    else:
        messages.error(request, "Method not allowed.")
        return redirect('gendmv:view_users')


@group_required('admin')
def admin_dashboard(request):
    """Comprehensive admin dashboard with system information and management tools"""
    from django.urls import reverse
    from django.conf import settings
    import os
    
    # Get system statistics
    user_stats = User.get_engagement_stats()
    notification_stats = Notification.get_system_stats()
    
    # Project statistics
    from gendmv.models import Project
    total_projects = Project.objects.count()
    active_projects = Project.objects.filter(status__in=['draft', 'active']).count()
    completed_projects = Project.objects.filter(status__in=['completed', 'published']).count()
    
    # Email statistics
    from gendmv.models import Email
    email_stats = Email.get_campaign_stats(days=30)
    
    # Available endpoints - you'll need to update this based on your actual URLs
    endpoints = [
        {
            'name': 'Admin Dashboard',
            'url': reverse('gendmv:admin_dashboard'),
            'description': 'This comprehensive admin dashboard with system monitoring',
            'icon': '🏥'
        },
        {
            'name': 'User Management',
            'url': reverse('gendmv:view_users'),
            'description': 'View and manage all users in the system',
            'icon': '👥'
        },
        {
            'name': 'Projects Management',
            'url': reverse('gendmv:view_projects'),
            'description': 'Manage all projects and their status',
            'icon': '🏗️'
        },
        {
            'name': 'Notifications',
            'url': reverse('gendmv:view_notifications'),
            'description': 'Manage system notifications',
            'icon': '🔔'
        },
        {
            'name': 'Mailbox & Support',
            'url': reverse('gendmv:view_mailbox'),
            'description': 'Handle customer support requests and emails',
            'icon': '📧'
        },
        {
            'name': 'Chat System',
            'url': reverse('gendmv:view_chats'),
            'description': 'Monitor and manage chat communications',
            'icon': '�'
        },
        {
            'name': 'Subscriptions',
            'url': reverse('gendmv:view_subscription'),
            'description': 'Monitor user subscriptions and billing',
            'icon': '💳'
        },
        {
            'name': 'Django Admin',
            'url': '/admin/',
            'description': 'Access Django admin interface',
            'icon': '⚙️'
        },
        {
            'name': 'API Endpoints',
            'url': '#',
            'description': 'RESTful API endpoints for system integration',
            'icon': '🔌'
        }
    ]
    
    # Management commands documentation
    management_commands = [
        {
            'command': 'system_health_check',
            'description': 'Comprehensive system health check and maintenance recommendations',
            'usage': 'python manage.py system_health_check [--verbose] [--check-disk]',
            'frequency': 'Daily or Weekly',
            'category': 'Monitoring'
        },
        {
            'command': 'cleanup_old_notifications',
            'description': 'Clean up old read notifications to improve database performance',
            'usage': 'python manage.py cleanup_old_notifications [--days=30] [--dry-run]',
            'frequency': 'Daily',
            'category': 'Maintenance'
        },
        {
            'command': 'email_analytics',
            'description': 'Generate email campaign performance reports',
            'usage': 'python manage.py email_analytics [--days=7] [--email-type=newsletter] [--format=table]',
            'frequency': 'Weekly',
            'category': 'Analytics'
        },
        {
            'command': 'monitor_subscriptions',
            'description': 'Monitor user subscriptions and send alerts for expiring trials/subscriptions',
            'usage': 'python manage.py monitor_subscriptions [--trial-days=3] [--send-notifications]',
            'frequency': 'Daily',
            'category': 'Monitoring'
        },
        {
            'command': 'project_health_check',
            'description': 'Check project health and identify stalled or problematic projects',
            'usage': 'python manage.py project_health_check [--stalled-days=7] [--detailed] [--send-reminders]',
            'frequency': 'Daily',
            'category': 'Monitoring'
        }
    ]
    
    # Model information
    model_info = [
        {
            'name': 'User',
            'description': 'Enhanced with subscription status, project stats, and engagement metrics',
            'key_methods': ['get_subscription_status()', 'get_project_stats()', 'can_create_project()', 'is_online()'],
            'manager_methods': ['active_subscribers()', 'trial_ending_soon()', 'by_signup_date()']
        },
        {
            'name': 'Project',
            'description': 'Comprehensive project management with progress tracking and analytics',
            'key_methods': ['progress_percentage', 'get_total_cost()', 'can_be_published()', 'clone()'],
            'manager_methods': ['active_for_user()', 'completed_for_user()', 'needs_attention()']
        },
        {
            'name': 'Notification',
            'description': 'Smart notification system with priority levels and auto-cleanup',
            'key_methods': ['age_display', 'priority_level', 'archive()', 'cleanup_old()'],
            'manager_methods': ['unread_for_user()', 'high_priority()', 'cleanup_old_read()']
        },
        {
            'name': 'Email',
            'description': 'Advanced email system with engagement tracking and analytics',
            'key_methods': ['engagement_score', 'delivery_time', 'get_campaign_stats()'],
            'manager_methods': ['pending_send()', 'failed_retryable()', 'engagement_stats()']
        }
    ]
    
    # FAQ data
    faq_data = [
        {
            'category': 'Management Commands',
            'questions': [
                {
                    'question': 'How often should I run the management commands?',
                    'answer': 'Health checks should run daily, cleanup commands daily, and analytics weekly. Set up cron jobs for automation.'
                },
                {
                    'question': 'Can management commands be run safely in production?',
                    'answer': 'Yes, all commands include dry-run options and proper error handling. Always test with --dry-run first.'
                },
                {
                    'question': 'What if a management command fails?',
                    'answer': 'Commands include comprehensive error handling and logging. Check the output for specific error messages.'
                }
            ]
        },
        {
            'category': 'Model Enhancements',
            'questions': [
                {
                    'question': 'How do I use the custom managers?',
                    'answer': 'Use them like User.objects.active_subscribers() or Project.objects.needs_attention(). They provide optimized queries.'
                },
                {
                    'question': 'Are the helper methods automatically available?',
                    'answer': 'Yes, all helper methods and properties are available on model instances immediately after updating the models.'
                },
                {
                    'question': 'Do the enhancements affect existing functionality?',
                    'answer': 'No, all enhancements are additive and backward-compatible. Existing code continues to work normally.'
                }
            ]
        },
        {
            'category': 'System Monitoring',
            'questions': [
                {
                    'question': 'What metrics should I monitor regularly?',
                    'answer': 'User engagement rates, project completion rates, email delivery rates, and subscription expiry alerts.'
                },
                {
                    'question': 'How do I set up automated monitoring?',
                    'answer': 'Use cron jobs to run health checks daily and set up alerts for critical thresholds in your monitoring system.'
                },
                {
                    'question': 'What are the performance benefits?',
                    'answer': 'Custom managers reduce query complexity, helper methods eliminate redundant calculations, and cleanup commands improve database performance.'
                }
            ]
        }
    ]
    
    context = {
        'user_stats': user_stats,
        'notification_stats': notification_stats,
        'project_stats': {
            'total': total_projects,
            'active': active_projects,
            'completed': completed_projects,
            'completion_rate': (completed_projects / total_projects * 100) if total_projects > 0 else 0
        },
        'email_stats': email_stats,
        'endpoints': endpoints,
        'management_commands': management_commands,
        'model_info': model_info,
        'faq_data': faq_data,
    }
    
    return render(request, 'admin/dashboard.html', context)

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
            return redirect("gendmv:auth_signin")
        
        session_state = request.session.get("google_oauth2_state")
        if session_state is None:
            #return JsonResponse({"error": "CSRF check failed."}, status=400)
            messages.error(request, "CSRF check failed.")
            return redirect("gendmv:auth_signin")

        del request.session["google_oauth2_state"]

        if state != session_state:   
            #return JsonResponse({"error": "CSRF check failed."}, status=400)
            messages.error(request, "CSRF check failed.")
            return redirect("gendmv:auth_signin")
        
        google_login_flow = GoogleRawLoginFlowService()
        google_tokens = google_login_flow.get_tokens(code=code)

        id_token_decoded = google_tokens.decode_id_token()
        user_info = google_login_flow.get_user_info(google_tokens=google_tokens)
        user_email = id_token_decoded["email"]
        
        user, created = User.objects.get_or_create(email=user_email)
        if created:
            user.first_name = user_info['given_name'] if user_info.get('given_name') else None
            user.last_name = user_info['family_name'] if user_info.get('family_name') else None
            user.full_name = user_info['name'] if user_info.get('name') else None
            user.profile_picture = user_info['profile_picture'] if user_info.get('profile_picture') else None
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
            return redirect('gendmv:index')
        
        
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
                
                # Reset security tracking on successful signup
                client_ip = utils.get_client_ip(request)
                request.session.pop('signup_attempts', None)
                cache.delete(f'failed_signup_{client_ip}')
                
                login(request, user)
                success_message = 'Your account has been successfully created.'
                messages.success(request, success_message)
                
                # Handle AJAX requests
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': True,
                        'message': success_message,
                        'redirect_url': reverse('gendmv:index')
                    })
                
                return redirect('gendmv:index')
            else:
                error_message = 'User creation failed. Please try again.'
                messages.error(request, error_message)
                
                # Handle AJAX requests
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': error_message,
                        'errors': {'__all__': [error_message]}
                    }, status=400)
                
                return render(request, 'auth/signup.html', {'sign_up_form': form})
        else:
            # Track failed attempts
            client_ip = utils.get_client_ip(request)
            session_attempts = request.session.get('signup_attempts', 0) + 1
            request.session['signup_attempts'] = session_attempts
            failed_attempts = cache.get(f'failed_signup_{client_ip}', 0) + 1
            cache.set(f'failed_signup_{client_ip}', failed_attempts, 3600)  # 1 hour
            
            # Handle AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below.',
                    'errors': form.errors
                }, status=400)
            
            # For non-AJAX requests, preserve form data and show errors
            for field, errors in form.errors.items():
                for error in errors:
                    if field == '__all__':
                        messages.error(request, error)
                    else:
                        messages.error(request, f"{field.title()}: {error}")
            
            # Return form with data preserved
            return render(request, 'auth/signup.html', {'sign_up_form': form})
    else:
        form = SignUpForm()
    
    context = {
        'sign_up_form': form,
    }
    return render(request, 'auth/signup.html', context)


def auth_signin(request):
    if request.user.is_authenticated:
        return redirect('gendmv:index')
    
    if request.method == 'POST':
        form = SignInForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data.get('email')
            password = form.cleaned_data.get('password')
            try:
                user = User.objects.get(email=email)
                user = authenticate(request, username=user.username, password=password)
                if user:
                    # Reset security tracking on successful login
                    client_ip = utils.get_client_ip(request)
                    request.session.pop('signin_attempts', None)
                    cache.delete(f'failed_signin_{client_ip}')
                    
                    login(request, user)
                    user_signed_in.send(sender=None, user=user, request=request)  # Trigger custom signal
                    messages.success(request, "Successfully signed in")
                    
                    # Handle AJAX requests
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': 'Successfully signed in',
                            'redirect_url': reverse('gendmv:index')
                        })
                    
                    return redirect('gendmv:index')
                else:
                    # Track failed attempts
                    client_ip = utils.get_client_ip(request)
                    session_attempts = request.session.get('signin_attempts', 0) + 1
                    request.session['signin_attempts'] = session_attempts
                    failed_attempts = cache.get(f'failed_signin_{client_ip}', 0) + 1
                    cache.set(f'failed_signin_{client_ip}', failed_attempts, 3600)  # 1 hour
                    
                    messages.error(request, "Invalid credentials.")
                    
                    # Handle AJAX requests
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Invalid credentials.',
                            'errors': {'__all__': ['Invalid credentials.']}
                        })
                    
                    return redirect('gendmv:auth_signin')
            except User.DoesNotExist:
                # Track failed attempts
                client_ip = utils.get_client_ip(request)
                session_attempts = request.session.get('signin_attempts', 0) + 1
                request.session['signin_attempts'] = session_attempts
                failed_attempts = cache.get(f'failed_signin_{client_ip}', 0) + 1
                cache.set(f'failed_signin_{client_ip}', failed_attempts, 3600)  # 1 hour
                
                messages.error(request, "Invalid credentials.")
                
                # Handle AJAX requests
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Invalid credentials.',
                        'errors': {'__all__': ['Invalid credentials.']}
                    })
                
                return redirect('gendmv:auth_signin')
        else:
            # Track failed attempts for form validation errors
            session_attempts = request.session.get('signin_attempts', 0) + 1
            request.session['signin_attempts'] = session_attempts
            
            # Handle AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below.',
                    'errors': form.errors
                })
            
            messages.error(request, form.errors.as_text())
    else:
        form = SignInForm()
    
    context = {
        'sign_in_form': form,
    }
    return render(request, 'auth/signin.html', context)


def auth_signout(request):
    logout(request)
    messages.success(request, 'Successfully logged out')
    return redirect('gendmv:index')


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
                    
                    # Handle AJAX requests
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': 'A password reset link has been sent to your email address.',
                            'redirect_url': reverse('gendmv:auth_signin')
                        })
                    
                    return redirect('gendmv:auth_signin')
                else:
                    send_verification_email.delay(user.email, user.full_name, uid, token, current_site.domain)
                    password_reset_form = PasswordResetForm()
                    messages.error(request, 'Account recovery failed. Please confirm your email by clicking the verification link sent to your inbox.')
                    
                    # Handle AJAX requests
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'message': 'Account recovery failed. Please confirm your email by clicking the verification link sent to your inbox.',
                            'redirect_url': reverse('gendmv:auth_signin')
                        })
                    
                    return redirect('gendmv:auth_signin')
                
            except User.DoesNotExist:
                messages.error(request, 'Unable to recover account. Please check your email and try again.')
                
                # Handle AJAX requests
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'message': 'Unable to recover account. Please check your email and try again.',
                        'errors': {'email': ['Unable to recover account. Please check your email and try again.']}
                    })
                
                return redirect('gendmv:auth_recover_account')
        else:
            # Handle AJAX requests
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': 'Please correct the errors below.',
                    'errors': password_reset_form.errors
                })
            
            for error in password_reset_form.errors.values():
                messages.error(request, error)
            return redirect('gendmv:auth_recover_account')
    else:
        password_reset_form = PasswordResetForm()
    
    context = {
        'password_reset_form': password_reset_form
    }
    return render(request, 'auth/recover.html', context)

def generate_email_verification(request):
    """Generate an email verification for the user's email using the token."""
    # Trigger the email sending asynchronously
    current_site = get_current_site(request)
    token = utils.generate_user_token(request.user)
    uid = utils.generate_user_uid(request.user.uuid)
    send_verification_email.delay(request.user.email, request.user.full_name, uid, token, current_site.domain)

    if request.user is not None and default_token_generator.check_token(request.user, token):
        messages.success(request, 'Please confirm your email by clicking the verification link sent to your inbox.')
        return redirect('gendmv:view_profile') 
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('gendmv:index')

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
        return redirect('gendmv:auth_signin') 
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('gendmv:index')
    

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
        return redirect('gendmv:update_user_password', user_uuid=user.uuid, token=token)
    else:
        messages.error(request, 'The verification link is invalid or has expired.')
        return redirect('gendmv:auth_recover_account')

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
                content=f"Hello {request.user.full_name}! My name is {support_user.full_name}. I'm a chat support representative from GenDMV.com. I'm here to assist you with any questions or issues related to our services.",
            )
        else:
            return JsonResponse({'error': f"No more agents available at this time. Please continue with your previous conversations."}, status=402)
        
        # Get updated chat history after creating the new chat
        chat_history = utils.get_user_chat_history(request.user)
        context = {
            'user_updated_chat_history': json.dumps(chat_history),
        }
        return JsonResponse(context, status=200)
    return render(request, 'live_chat.html')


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
    
    support_user = None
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
    if support_user:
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
    """Landing page for non-authenticated users, redirect authenticated users to dashboard"""
    if request.method == 'POST':
        # Redirect POST requests to the dedicated header_signin endpoint
        return header_signin(request)
    else:
        # Check if user is authenticated
        #if request.user.is_authenticated:
        #   return redirect('gendmv:dashboard')  # Redirect logged-in users to dashboard

        # For development environment, allow access to landing page
        #if 'localhost' in request.get_host() or '127.0.0.1' in request.get_host():
        #    return render(request, 'home.html')
        #else:
        #    return render(request, 'pages/coming-soon.html')
        return render(request, 'home.html', {'hide_sidebar': True})

@require_POST
def header_signin(request):
    """Handle sign-in from header modal across all pages"""
    if request.user.is_authenticated:
        return JsonResponse({
            'success': False,
            'error': 'You are already signed in',
            'redirect_url': reverse('gendmv:dashboard')
        })
    
    form = HeaderSignInForm(request.POST)
    
    if form.is_valid():
        email = form.cleaned_data.get('email')
        password = form.cleaned_data.get('password')
        
        try:
            user = User.objects.get(email=email)
            user = authenticate(request, username=user.username, password=password)
            
            if user is not None:
                if user.is_active:
                    login(request, user)
                    user_signed_in.send(sender=None, email=user.email)
                    
                    return JsonResponse({
                        'success': True,
                        'message': 'Successfully signed in!',
                        'redirect_url': reverse('gendmv:dashboard')
                    })
                else:
                    return JsonResponse({
                        'success': False,
                        'error': 'Your account is not active. Please verify your email address.'
                    })
            else:
                return JsonResponse({
                    'success': False,
                    'error': 'Invalid email or password. Please try again.'
                })
                
        except User.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Invalid email or password. Please try again.'
            })
    else:
        # Return form errors
        errors = []
        for field, field_errors in form.errors.items():
            for error in field_errors:
                errors.append(f"{field.title()}: {error}")
        
        return JsonResponse({
            'success': False,
            'error': 'Please correct the following errors: ' + ', '.join(errors)
        })

def dashboard(request):
    """Dashboard for authenticated users with comprehensive project and account overview"""
    if not request.user.is_authenticated:
        return redirect('gendmv:index')
    
    user = request.user
    
    # Get user's projects with related data
    user_projects = Project.objects.filter(owner=user).select_related(
        'template', 'subscription_plan'
    ).prefetch_related('features').order_by('-created_date')
    
    # Get user's subscription
    try:
        user_subscription = UserSubscription.objects.get(user=user)
    except UserSubscription.DoesNotExist:
        user_subscription = None
    
    # Get recent notifications
    recent_notifications = Notification.objects.filter(
        user=user, status='new'
    ).order_by('-created_date')[:5]
    
    # Get project statistics
    total_projects = user_projects.count()
    active_projects = user_projects.filter(status='active').count()
    completed_projects = user_projects.filter(status='completed').count()
    
    # Get recent activity (simplified example)
    recent_activity = []
    for project in user_projects[:3]:
        recent_activity.append({
            'type': 'project',
            'title': f'Project "{project.project_name}" updated',
            'date': project.updated_date,
            'icon': 'project'
        })
    
    # Add notification activity
    for notification in recent_notifications[:2]:
        recent_activity.append({
            'type': 'notification',
            'title': notification.title,
            'date': notification.created_date,
            'icon': 'notification'
        })
    
    # Sort recent activity by date
    recent_activity.sort(key=lambda x: x['date'], reverse=True)
    recent_activity = recent_activity[:5]
    
    context = {
        'user': user,
        'user_projects': user_projects,
        'user_subscription': user_subscription,
        'recent_notifications': recent_notifications,
        'total_projects': total_projects,
        'active_projects': active_projects,
        'completed_projects': completed_projects,
        'recent_activity': recent_activity,
    }
    
    return render(request, 'pages/dashboard.html', context)
        
def view_chats(request):
    return render(request, 'pages/chat.html')

def view_all_chats(request):
    """View for displaying all chats in a table format"""
    if not request.user.is_authenticated:
        return redirect('gendmv:auth_signin')
    
    # Get user's chat history using the existing utility function
    from . import utils
    chat_history = utils.get_user_chat_history(request.user)
    
    context = {
        'user_all_chat_history': json.dumps(chat_history, cls=DjangoJSONEncoder),
    }
    return render(request, 'pages/all_chats.html', context)

def display_chat(request):
    return render(request, 'pages/chat.html')

def display_support(request):
    return render(request, 'pages/support.html')    

def display_contact(request):
    return render(request, 'pages/contact.html')

def display_about(request):
    return render(request, 'pages/about.html')

def view_features(request):
    """Display all features organized by category"""
    from .models import ProjectFeatureCategory, ProjectFeature
    
    # Get all categories with their features
    categories = ProjectFeatureCategory.objects.prefetch_related(
        'projectfeature_set'
    ).order_by('order')
    
    # Organize features by category for better template rendering
    features_by_category = {}
    total_features = 0
    essential_features = 0
    premium_features = 0
    
    for category in categories:
        features = category.projectfeature_set.filter(is_active=True).order_by('order')
        features_by_category[category] = features
        
        # Count features for stats
        feature_count = features.count()
        total_features += feature_count
        
        if category.name == 'Essential':
            essential_features = feature_count
        else:
            premium_features += feature_count
    
    # Calculate pricing stats
    pricing_stats = {
        'one_time_features': ProjectFeature.objects.filter(
            pricing_type='one-time', is_active=True
        ).count(),
        'recurring_features': ProjectFeature.objects.filter(
            pricing_type='recurring', is_active=True
        ).count(),
        'included_features': ProjectFeature.objects.filter(
            pricing_type='included', is_active=True
        ).count(),
    }
    
    context = {
        'categories': categories,
        'features_by_category': features_by_category,
        'stats': {
            'total_features': total_features,
            'essential_features': essential_features,
            'premium_features': premium_features,
            'categories_count': categories.count(),
        },
        'pricing_stats': pricing_stats,
        'page_title': 'Features & Add-ons',
        'page_description': 'Discover all the powerful features available for your website project.',
    }
    
    return render(request, 'pages/features.html', context)

def view_pricing(request):
    """Display pricing plans and subscription options"""
    from decimal import Decimal
    from .models import ProjectFeature, ProjectFeatureCategory, UserSubscription
    
    # Define base subscription plans with their features and limits
    subscription_plans = [
        {
            'name': 'Starter',
            'price': 9,
            'billing_cycle': 'monthly',
            'description': 'Perfect for personal websites and small businesses just getting started',
            'features': [
                '1 Website Project',
                '5GB Storage',
                '10GB Bandwidth',
                '1,000 API Calls/month',
                '100 Emails/month',
                'Basic Templates',
                'Mobile-Responsive Design',
                'SSL Certificate',
                'Contact Forms',
                'Social Media Links',
                'Basic Analytics',
                'Email Support'
            ],
            'limitations': [
                'No custom domain',
                'Basic templates only',
                'Limited customization'
            ],
            'popular': False,
            'recommended_for': 'Personal websites, portfolios, small local businesses',
            'color': 'blue'
        },
        {
            'name': 'Pro',
            'price': 19,
            'billing_cycle': 'monthly',
            'description': 'Ideal for growing businesses that need more features and flexibility',
            'features': [
                '5 Website Projects',
                '25GB Storage',
                '50GB Bandwidth',
                '10,000 API Calls/month',
                '1,000 Emails/month',
                '3 Custom Domains',
                'Premium Templates',
                'Advanced Customization',
                'SEO Tools',
                'Blog Integration',
                'Advanced Analytics',
                'Priority Support',
                'Custom Branding',
                'Video Backgrounds',
                'Photo Galleries'
            ],
            'limitations': [
                'Limited e-commerce features'
            ],
            'popular': True,
            'recommended_for': 'Professional services, consultants, creative professionals',
            'color': 'purple'
        },
        {
            'name': 'E-Commerce',
            'price': 49,
            'billing_cycle': 'monthly',
            'description': 'Complete solution for online stores and businesses selling products',
            'features': [
                '25 Website Projects',
                '100GB Storage',
                '200GB Bandwidth',
                '100,000 API Calls/month',
                '10,000 Emails/month',
                '10 Custom Domains',
                'Everything in Pro',
                'Online Store Setup',
                'Payment Processing',
                'Product Catalog',
                'Shopping Cart',
                'Inventory Management',
                'Order Processing',
                'Customer Reviews',
                'Discount Coupons',
                'Advanced Security',
                'Dedicated Support'
            ],
            'limitations': [],
            'popular': False,
            'recommended_for': 'Online stores, restaurants, retail businesses',
            'color': 'green'
        }
    ]
    
    # Get popular add-on features by category
    popular_addons = {}
    categories = ProjectFeatureCategory.objects.all().order_by('order')
    
    for category in categories:
        # Get popular features from this category
        category_features = ProjectFeature.objects.filter(
            category=category,
            is_active=True,
            pricing_type__in=['one-time', 'recurring']
        ).order_by('order')[:4]  # Top 4 features per category
        
        if category_features.exists():
            popular_addons[category] = category_features
    
    # Calculate potential savings for annual billing
    annual_savings = {}
    for plan in subscription_plans:
        monthly_price = plan['price']
        annual_price = monthly_price * 10  # 2 months free
        monthly_equivalent = annual_price / 12
        savings = monthly_price - monthly_equivalent
        annual_savings[plan['name']] = {
            'monthly_price': monthly_price,
            'annual_price': annual_price,
            'monthly_equivalent': round(monthly_equivalent, 2),
            'savings_per_month': round(savings, 2),
            'total_annual_savings': round(savings * 12, 2)
        }
        
        # Add annual pricing info directly to the plan
        plan['annual'] = {
            'monthly_equivalent': round(monthly_equivalent, 2),
            'annual_price': annual_price,
            'total_savings': round(savings * 12, 2)
        }
    
    # Feature comparison data
    comparison_features = [
        {'name': 'Website Projects', 'starter': '1', 'pro': '5', 'ecommerce': '25'},
        {'name': 'Storage', 'starter': '5GB', 'pro': '25GB', 'ecommerce': '100GB'},
        {'name': 'Bandwidth', 'starter': '10GB', 'pro': '50GB', 'ecommerce': '200GB'},
        {'name': 'Custom Domains', 'starter': '0', 'pro': '3', 'ecommerce': '10'},
        {'name': 'Email Marketing', 'starter': '100/month', 'pro': '1,000/month', 'ecommerce': '10,000/month'},
        {'name': 'API Calls', 'starter': '1,000/month', 'pro': '10,000/month', 'ecommerce': '100,000/month'},
        {'name': 'Templates', 'starter': 'Basic', 'pro': 'Premium', 'ecommerce': 'All Templates'},
        {'name': 'E-commerce Features', 'starter': '❌', 'pro': 'Limited', 'ecommerce': '✅ Full Suite'},
        {'name': 'Support', 'starter': 'Email', 'pro': 'Priority', 'ecommerce': 'Dedicated'},
    ]
    
    # Enterprise contact information
    enterprise_info = {
        'description': 'Need something bigger? We offer custom enterprise solutions.',
        'features': [
            'Unlimited websites and resources',
            'Custom development and integrations',
            'Dedicated account manager',
            'SLA guarantees',
            'Priority support with phone access',
            'Custom training and onboarding',
            'Advanced security and compliance',
            'Custom reporting and analytics'
        ],
        'contact_info': 'Contact our sales team for a custom quote tailored to your needs.'
    }
    
    context = {
        'subscription_plans': subscription_plans,
        'popular_addons': popular_addons,
        'annual_savings': annual_savings,
        'comparison_features': comparison_features,
        'enterprise_info': enterprise_info,
        'page_title': 'Pricing Plans',
        'page_description': 'Choose the perfect plan for your business. Transparent pricing with no hidden fees.',
        'current_user_plan': None
    }
    
    # Add current user plan if authenticated
    if request.user.is_authenticated:
        subscription = request.user.subscriptions.filter(is_active=True).first()
        if subscription:
            context['current_user_plan'] = subscription.subscription_plan
    
    return render(request, 'pages/pricing.html', context)

def view_templates(request):
    """Display all available templates organized by category"""
    from .models import Template, TemplateCategory
    from . import utils
    
    # Get all active templates and categories
    templates = Template.objects.filter(is_active=True).select_related().order_by('name')
    categories = TemplateCategory.objects.filter(is_active=True).prefetch_related(
        'recommended_templates'
    ).order_by('order', 'name')
    
    # Organize templates by category
    templates_by_category = {}
    uncategorized_templates = []
    
    # Get templates organized by categories via their recommended_templates
    for category in categories:
        category_templates = category.recommended_templates.filter(is_active=True)
        if category_templates.exists():
            templates_by_category[category] = category_templates
    
    # Get templates that aren't in any category's recommended_templates
    categorized_template_ids = set()
    for category in categories:
        categorized_template_ids.update(
            category.recommended_templates.filter(is_active=True).values_list('id', flat=True)
        )
    
    uncategorized_templates = templates.exclude(id__in=categorized_template_ids)
    
    # Create a catch-all "Other Templates" category if there are uncategorized templates
    if uncategorized_templates:
        other_category = type('OtherCategory', (), {
            'name': 'Other Templates',
            'slug': 'other',
            'description': 'Additional templates for various business needs',
            'complexity': 'Beginner',
        })
        templates_by_category[other_category] = uncategorized_templates
    
    # Calculate template statistics
    total_templates = templates.count()
    premium_templates = templates.filter(is_premium=True).count()
    free_templates = total_templates - premium_templates
    categories_count = categories.count()
    
    # Get popular templates (can be based on usage, ratings, or manual selection)
    popular_templates = templates.filter(
        name__in=['Business', 'Portfolio', 'Restaurant', 'Healthcare', 'SaaS', 'E-commerce']
    )[:6]  # Get first 6 popular templates
    
    # Template categories for filtering
    template_categories_data = []
    for category in categories:
        template_categories_data.append({
            'slug': category.slug,
            'name': category.name,
            'description': category.description,
            'complexity': category.complexity,
            'template_count': category.recommended_templates.filter(is_active=True).count(),
            'keywords': category.keywords if hasattr(category, 'keywords') else [],
            'target_audience': category.target_audience if hasattr(category, 'target_audience') else []
        })
    
    # Featured templates showcase (mix of popular and diverse categories)
    featured_templates = []
    featured_categories = ['Business', 'Portfolio', 'Restaurant', 'Healthcare', 'Technology', 'Creative']
    for cat_name in featured_categories:
        template = templates.filter(name__icontains=cat_name).first()
        if template:
            featured_templates.append(template)
    
    # If we don't have enough featured templates, fill with other premium ones
    if len(featured_templates) < 6:
        additional = templates.filter(is_premium=True).exclude(
            id__in=[t.id for t in featured_templates]
        )[:6-len(featured_templates)]
        featured_templates.extend(additional)
    
    # Template types/platforms
    web_platforms = set(templates.values_list('web_platform', flat=True))
    
    # Tags for filtering
    all_tags = set()
    for template in templates:
        if template.tags:
            all_tags.update(template.tags)
    popular_tags = sorted(list(all_tags))[:20]  # Top 20 tags
    
    context = {
        'templates': templates,
        'templates_by_category': templates_by_category,
        'categories': categories,
        'template_categories_data': template_categories_data,
        'featured_templates': featured_templates,
        'popular_templates': popular_templates,
        'uncategorized_templates': uncategorized_templates,
        'web_platforms': list(web_platforms),
        'popular_tags': popular_tags,
        'stats': {
            'total_templates': total_templates,
            'premium_templates': premium_templates,
            'free_templates': free_templates,
            'categories_count': categories_count,
        },
        'page_title': 'Website Templates',
        'page_description': 'Choose from hundreds of professional website templates designed for every business.',
    }
    
    return render(request, 'pages/templates.html', context)

def view_mailbox(request):
    """Display user's mailbox with emails and support tickets"""
    if not request.user.is_authenticated:
        return redirect('login')
    
    # Get user's emails with related data
    emails = Email.objects.filter(recipient=request.user).select_related(
        'related_project', 'template'
    ).order_by('-created_date')
    
    # Get user's support tickets with related data
    support_tickets = SupportTicket.objects.filter(user=request.user).select_related(
        'related_project', 'assigned_to'
    ).order_by('-created_date')
    
    # Prepare email data for JavaScript
    email_data = []
    for email in emails:
        email_data.append({
            'id': str(email.uuid),
            'type': 'email',
            'subject': email.subject,
            'from_name': email.from_name,
            'from_email': email.from_email,
            'to_email': email.to_email,
            'email_type': email.email_type,
            'status': email.status,
            'priority': email.priority,
            'html_content': email.html_content,
            'text_content': email.text_content or '',
            'created_date': email.created_date.isoformat(),
            'sent_at': email.sent_at.isoformat() if email.sent_at else None,
            'opened_at': email.opened_at.isoformat() if email.opened_at else None,
            'is_read': email.status in ['opened', 'clicked', 'delivered'],
            'is_starred': False,  # TODO: Add is_starred field to Email model
            'attachments': [],  # TODO: Populate from EmailAttachment if needed
            'related_project': {
                'name': email.related_project.project_name,
                'uuid': str(email.related_project.uuid)
            } if email.related_project else None
        })
    
    # Prepare support ticket data for JavaScript
    ticket_data = []
    for ticket in support_tickets:
        ticket_data.append({
            'id': str(ticket.uuid),
            'type': 'ticket',
            'ticket_number': ticket.ticket_number,
            'subject': ticket.subject,
            'description': ticket.description,
            'category': ticket.category,
            'priority': ticket.priority,
            'status': ticket.status,
            'created_date': ticket.created_date.isoformat(),
            'resolved_at': ticket.resolved_at.isoformat() if ticket.resolved_at else None,
            'last_response_at': ticket.last_response_at.isoformat() if ticket.last_response_at else None,
            'is_read': ticket.status in ['resolved', 'closed'],
            'is_starred': False,  # TODO: Add is_starred field to SupportTicket model
            'assigned_to': ticket.assigned_to.get_full_name() if ticket.assigned_to else None,
            'related_project': {
                'name': ticket.related_project.project_name,
                'uuid': str(ticket.related_project.uuid)
            } if ticket.related_project else None
        })
    
    # Get user's projects for ticket creation
    user_projects = Project.objects.filter(owner=request.user).values('uuid', 'project_name')
    
    context = {
        'emails': json.dumps(email_data),
        'tickets': json.dumps(ticket_data),
        'user_projects': json.dumps(list(user_projects), cls=DjangoJSONEncoder),
        'total_emails': len(email_data),
        'total_tickets': len(ticket_data),
        'unread_emails': len([e for e in email_data if not e['is_read']]),
        'unread_tickets': len([t for t in ticket_data if not t['is_read']]),
        'support_categories': [{'value': choice[0], 'label': choice[1]} for choice in SUPPORT_TICKET_CATEGORY_CHOICES],
        'support_priorities': [{'value': choice[0], 'label': choice[1]} for choice in SUPPORT_TICKET_PRIORITY_CHOICES],
        'support_statuses': [{'value': choice[0], 'label': choice[1]} for choice in SUPPORT_TICKET_STATUS_CHOICES],
    }
    return render(request, 'pages/mailbox_new.html', context)

@require_POST
def api_get_emails(request):
    """API endpoint to fetch user's emails"""
    try:
        emails = Email.objects.filter(recipient=request.user).order_by('-created_date')
        
        email_data = []
        for email in emails:
            email_data.append({
                'id': email.id,
                'uuid': str(email.uuid),
                'subject': email.subject,
                'email_type': email.email_type,
                'from_name': email.from_name,
                'from_email': email.from_email,
                'to_email': email.to_email,
                'status': email.status,
                'priority': email.priority,
                'html_content': email.html_content,
                'text_content': email.text_content,
                'created_at': email.created_date.isoformat(),
                'sent_at': email.sent_at.isoformat() if email.sent_at else None,
                'related_project': {
                    'name': email.related_project.project_name,
                    'uuid': str(email.related_project.uuid)
                } if hasattr(email, 'related_project') and email.related_project else None
            })
        
        return JsonResponse({'success': True, 'emails': email_data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_POST
def api_get_support_tickets(request):
    """API endpoint to fetch user's support tickets"""
    try:
        tickets = SupportTicket.objects.filter(user=request.user).order_by('-created_date')
        
        ticket_data = []
        for ticket in tickets:
            ticket_data.append({
                'id': ticket.id,
                'uuid': str(ticket.uuid),
                'ticket_number': ticket.ticket_number,
                'subject': ticket.subject,
                'description': ticket.description,
                'category': ticket.category,
                'priority': ticket.priority,
                'status': ticket.status,
                'created_at': ticket.created_date.isoformat(),
                'resolved_at': ticket.resolved_at.isoformat() if ticket.resolved_at else None,
                'last_response': ticket.last_response_at.isoformat() if ticket.last_response_at else None,
                'related_project': {
                    'name': ticket.related_project.project_name,
                    'uuid': str(ticket.related_project.uuid)
                } if ticket.related_project else None
            })
        
        return JsonResponse({'success': True, 'tickets': ticket_data})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_POST
def api_mark_email_read(request):
    """API endpoint to mark an email as read"""
    try:
        data = json.loads(request.body)
        email_uuid = data.get('email_uuid')
        
        email = get_object_or_404(Email, uuid=email_uuid, recipient=request.user)
        email.mark_as_opened()
        
        return JsonResponse({'success': True, 'message': 'Email marked as read'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_POST
def api_delete_email(request):
    """API endpoint to delete an email"""
    try:
        data = json.loads(request.body)
        email_uuid = data.get('email_uuid')
        
        email = get_object_or_404(Email, uuid=email_uuid, recipient=request.user)
        email.delete()
        
        return JsonResponse({'success': True, 'message': 'Email deleted successfully'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_POST
def api_toggle_star(request):
    """API endpoint to toggle star status for emails and tickets"""
    try:
        data = json.loads(request.body)
        item_type = data.get('type')
        item_uuid = data.get('uuid')
        is_starred = data.get('is_starred', False)
        
        if item_type == 'email':
            email = get_object_or_404(Email, uuid=item_uuid, recipient=request.user)
            # TODO: Add is_starred field to Email model
            # email.is_starred = is_starred
            # email.save(update_fields=['is_starred'])
            return JsonResponse({'success': True, 'message': 'Star status updated'})
        elif item_type == 'ticket':
            ticket = get_object_or_404(SupportTicket, uuid=item_uuid, user=request.user)
            # TODO: Add is_starred field to SupportTicket model
            # ticket.is_starred = is_starred
            # ticket.save(update_fields=['is_starred'])
            return JsonResponse({'success': True, 'message': 'Star status updated'})
        else:
            return JsonResponse({'success': False, 'error': 'Invalid item type'}, status=400)
            
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

@require_POST
def api_create_support_ticket(request):
    """API endpoint to create a new support ticket"""
    try:
        data = json.loads(request.body)
        
        # Validate required fields
        required_fields = ['subject', 'description', 'category', 'priority']
        for field in required_fields:
            if not data.get(field):
                return JsonResponse({'success': False, 'error': f'{field} is required'}, status=400)
        
        # Validate category and priority choices
        valid_categories = [choice[0] for choice in SUPPORT_TICKET_CATEGORY_CHOICES]
        valid_priorities = [choice[0] for choice in SUPPORT_TICKET_PRIORITY_CHOICES]
        
        if data['category'] not in valid_categories:
            return JsonResponse({'success': False, 'error': 'Invalid category'}, status=400)
        
        if data['priority'] not in valid_priorities:
            return JsonResponse({'success': False, 'error': 'Invalid priority'}, status=400)
        
        # Get related project if specified
        related_project = None
        if data.get('related_project_id'):
            try:
                related_project = Project.objects.get(
                    uuid=data['related_project_id'], 
                    owner=request.user
                )
            except Project.DoesNotExist:
                return JsonResponse({'success': False, 'error': 'Invalid project'}, status=400)
        
        # Create the support ticket
        ticket = SupportTicket.objects.create(
            user=request.user,
            subject=data['subject'],
            description=data['description'],
            category=data['category'],
            priority=data['priority'],
            related_project=related_project
        )
        
        # Create initial response from user
        SupportTicketResponse.objects.create(
            ticket=ticket,
            user=request.user,
            message=data['description'],
            is_internal=False
        )
        
        return JsonResponse({
            'success': True,
            'ticket': {
                'id': ticket.id,
                'uuid': str(ticket.uuid),
                'ticket_number': ticket.ticket_number,
                'subject': ticket.subject,
                'status': ticket.status,
                'priority': ticket.priority,
                'category': ticket.category,
                'description': ticket.description,
                'created_at': ticket.created_date.isoformat(),
                'related_project': {
                    'name': related_project.project_name,
                    'uuid': str(related_project.uuid)
                } if related_project else None
            }
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def api_refresh_mailbox(request):
    """API endpoint to refresh mailbox data"""
    try:
        # Get user's emails
        emails = Email.objects.filter(recipient=request.user).select_related(
            'related_project', 'template'
        ).order_by('-created_date')
        
        # Get user's support tickets
        tickets = SupportTicket.objects.filter(user=request.user).select_related(
            'related_project', 'assigned_to'
        ).order_by('-created_date')
        
        # Prepare email data
        email_data = []
        for email in emails:
            email_data.append({
                'id': str(email.uuid),
                'type': 'email',
                'subject': email.subject,
                'from_name': email.from_name,
                'from_email': email.from_email,
                'to_email': email.to_email,
                'status': email.status,
                'priority': email.priority,
                'html_content': email.html_content,
                'text_content': email.text_content or '',
                'created_date': email.created_date.isoformat(),
                'is_read': email.status in ['opened', 'clicked', 'delivered'],
                'is_starred': False,  # TODO: Add field
                'related_project': {
                    'name': email.related_project.project_name,
                    'uuid': str(email.related_project.uuid)
                } if email.related_project else None
            })
        
        # Prepare ticket data
        ticket_data = []
        for ticket in tickets:
            ticket_data.append({
                'id': str(ticket.uuid),
                'type': 'ticket',
                'ticket_number': ticket.ticket_number,
                'subject': ticket.subject,
                'description': ticket.description,
                'category': ticket.category,
                'priority': ticket.priority,
                'status': ticket.status,
                'created_date': ticket.created_date.isoformat(),
                'resolved_at': ticket.resolved_at.isoformat() if ticket.resolved_at else None,
                'last_response': ticket.last_response_at.isoformat() if ticket.last_response_at else None,
                'related_project': {
                    'name': ticket.related_project.project_name,
                    'uuid': str(ticket.related_project.uuid)
                } if ticket.related_project else None
            })
        
        return JsonResponse({
            'success': True,
            'emails': email_data,
            'tickets': ticket_data
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

#################### Email Management Views ########################
def email_unsubscribe(request):
    """Handle general email unsubscribe page"""
    if request.method == 'POST':
        email_address = request.POST.get('email')
        unsubscribe_type = request.POST.get('type', 'all')
        reason = request.POST.get('reason', '')
        
        if not email_address:
            messages.error(request, 'Email address is required.')
            return render(request, 'emails/unsubscribe.html')
        
        try:
            user = User.objects.get(email=email_address)
            
            # Use the email service to handle unsubscribe
            from .email_service import email_service
            success = email_service.unsubscribe_user(
                email_uuid=None,  # No specific email UUID for general unsubscribe
                email_type=unsubscribe_type if unsubscribe_type != 'all' else None,
                reason=reason,
                request=request
            )
            
            if success:
                messages.success(request, 'You have been successfully unsubscribed.')
                return render(request, 'emails/unsubscribe_success.html', {
                    'email': email_address,
                    'type': unsubscribe_type
                })
            else:
                messages.error(request, 'Unable to process your unsubscribe request. Please try again.')
                
        except User.DoesNotExist:
            # Even if user doesn't exist, show success to prevent email enumeration
            messages.success(request, 'You have been successfully unsubscribed.')
            return render(request, 'emails/unsubscribe_success.html', {
                'email': email_address,
                'type': unsubscribe_type
            })
        except Exception as e:
            logger.error(f"Error processing unsubscribe for {email_address}: {str(e)}")
            messages.error(request, 'An error occurred while processing your request.')
    
    return render(request, 'emails/unsubscribe.html')


def email_unsubscribe_via_link(request, email_uuid):
    """Handle unsubscribe via email link with UUID"""
    try:
        from .models import Email
        from .email_service import email_service
        
        # Get the email record
        email = Email.objects.get(uuid=email_uuid)
        
        if request.method == 'POST':
            unsubscribe_type = request.POST.get('type', email.email_type)
            reason = request.POST.get('reason', '')
            
            success = email_service.unsubscribe_user(
                email_uuid=str(email_uuid),
                email_type=unsubscribe_type,
                reason=reason,
                request=request
            )
            
            if success:
                return render(request, 'emails/unsubscribe_success.html', {
                    'email': email.to_email,
                    'type': unsubscribe_type,
                    'user': email.recipient
                })
            else:
                messages.error(request, 'Unable to process your unsubscribe request.')
        
        # Show unsubscribe confirmation page
        return render(request, 'emails/unsubscribe_confirm.html', {
            'email': email,
            'user': email.recipient
        })
        
    except Email.DoesNotExist:
        messages.error(request, 'Invalid unsubscribe link.')
        return redirect('gendmv:unsubscribe')
    except Exception as e:
        logger.error(f"Error processing unsubscribe via link {email_uuid}: {str(e)}")
        messages.error(request, 'An error occurred while processing your request.')
        return redirect('gendmv:unsubscribe')

################### End Email Management Views ##########################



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
    print(json.dumps(settings.STRIPE_PUBLISHABLE_KEY, cls=DjangoJSONEncoder))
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
            'STRIPE_PUBLISHABLE_KEY': json.dumps(settings.STRIPE_PUBLISHABLE_KEY, cls=DjangoJSONEncoder),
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
        #organization_slug =  organization_data.get('type', '')
        project_type_slug = project_data.get('project_type_slug', '')
        print(project_type_slug)
        if not project_goal_slug or not project_description or not project_type_slug:
            return JsonResponse({'success': False, 'error': 'Please fill out all required fields and try again.'}, status=400)

        form_data = {
            'project_name': project_data.get('project_name', ''),
            'goal': project_goal_slug,
            'description': project_description,
            #'organization_type': organization_slug,
            'project_type': project_type_slug,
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
                'project_type_slug': project.project_type.slug,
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
    try:
        data = json.loads(request.body)
        selected_features = data.get('features', {}).get('selected_features', [])
        payment_data = data.get('payment', {})
        project_data = data.get('project', {})
        
        print(f"[views.py] Step 3 - Selected Features: {selected_features}")
        print(f"[views.py] Step 3 - Payment Data: {payment_data}")
        print(f"[views.py] Step 3 - Project Data: {project_data}")
        
        # Determine project type and payment type defaults if not set
        if not project.project_type:
            # Default to business website if not set
            try:
                default_project_type = ProjectType.objects.filter(slug='business-website').first()
                if not default_project_type:
                    default_project_type = ProjectType.objects.filter(is_active=True).first()
                if default_project_type:
                    project.project_type = default_project_type
            except:
                pass
        
        if not project.payment_type:
            # Default to recurring if not set
            project.payment_type = payment_data.get('payment_type', 'recurring')
        
        # Calculate costs based only on selected features (not including base pricing)
        # The frontend should handle base pricing calculation and send the total
        expected_one_time_cost = Decimal('0.00')
        expected_recurring_cost = Decimal('0.00')

        # Calculate additional costs from selected features only
        for feature in selected_features:
            if feature.get('pricing_type') == 'included':
                continue  # Skip included features
            
            price = Decimal(str(feature.get('price', '0')))
            pricing_type = feature.get('pricing_type', 'included')
            
            if pricing_type == 'one-time':
                expected_one_time_cost += price
            elif pricing_type == 'recurring':
                expected_recurring_cost += price

        print(f"[views.py] Step 3 - Calculated Expected One-time: ${expected_one_time_cost}")
        print(f"[views.py] Step 3 - Calculated Expected Recurring: ${expected_recurring_cost}")

        # Get provided costs from frontend
        provided_one_time = Decimal(str(payment_data.get('total_one_time_cost', '0')))
        provided_recurring = Decimal(str(payment_data.get('total_recurring_cost', '0')))
        
        print(f"[views.py] Step 3 - Provided One-time: ${provided_one_time}")
        print(f"[views.py] Step 3 - Provided Recurring: ${provided_recurring}")

        # For now, accept the frontend calculation as authoritative
        # This allows the frontend to handle base pricing and complex calculations
        final_one_time_cost = provided_one_time
        final_recurring_cost = provided_recurring

        # Use Step3Form to validate and save features
        form_data = {
            'selected_features': selected_features
        }
        form = Step3Form(form_data)
        
        if form.is_valid():
            # Save features using the form
            form.save(project)
            
            # Update project pricing summary with frontend-provided values
            project.pricing_summary = {
                'one_time': float(final_one_time_cost), 
                'recurring': float(final_recurring_cost)
            }
            
            # Save project
            project.save()
            
            # Update progress
            update_project_progress(project, submitted_step)
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                'completed_steps': project.completed_steps,
                'pricing_summary': {
                    'one_time_cost': float(final_one_time_cost),
                    'recurring_cost': float(final_recurring_cost)
                }
            })
        else:
            print(f"[views.py] Step 3 Form Errors: {form.errors}")
            return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)

    except Exception as e:
        print(f"[views.py] Step 3 Exception: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
    
    
def _handle_step_4(request, project, submitted_step):
    try:
        data = json.loads(request.body)
        template_data = data.get('template', {})
        
        print(f"[views.py] Step 4 - Template Data: {template_data}")
        
        # Get template UUID from the submitted data
        template_uuid = template_data.get('uuid', '')
        
        if not template_uuid:
            return JsonResponse({'success': False, 'error': 'Template selection is required.'}, status=400)
        
        try:
            # Validate template exists and is active
            template = Template.objects.get(uuid=template_uuid, is_active=True)
        except Template.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Selected template not found or unavailable.'}, status=400)
        
        # Validate template compatibility with project type
        if project.project_type and template.compatible_project_types.exists():
            if project.project_type not in template.compatible_project_types.all():
                return JsonResponse({'success': False, 'error': 'Selected template is not compatible with your project type.'}, status=400)
        
        # Validate template compatibility with project plan (if project type has a default plan)
        if project.project_type and hasattr(project.project_type, 'default_plan'):
            if template.compatible_plans and project.project_type.default_plan not in template.compatible_plans:
                return JsonResponse({'success': False, 'error': 'Selected template is not compatible with your project plan.'}, status=400)
        
        # Use Step4Form to validate and save template selection
        form_data = {
            'template': template.id
        }
        form = Step4Form(form_data, instance=project, owner=request.user)
        
        if form.is_valid():
            # Save template selection
            form.save()
            
            # Update progress
            update_project_progress(project, submitted_step)
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                'completed_steps': project.completed_steps,
                'selected_template': {
                    'uuid': str(template.uuid),
                    'name': template.name,
                    'description': template.description,
                    'featured_image': template.featured_image.url if template.featured_image else None,
                    'is_premium': template.is_premium,
                    'demo_url': template.demo_url
                }
            })
        else:
            print(f"[views.py] Step 4 Form Errors: {form.errors}")
            return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)

    except Exception as e:
        print(f"[views.py] Step 4 Exception: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

def _handle_step_5(request, project, submitted_step):
    try:
        data = json.loads(request.body)
        pages_data = data.get('pages', {})
        
        print(f"[views.py] Step 5 - Pages Data: {pages_data}")
        
        # Extract selected pages from the request
        selected_pages = pages_data.get('selected_pages', [])
        
        if not selected_pages:
            return JsonResponse({'success': False, 'error': 'At least one page must be selected.'}, status=400)
        
        # Use Step5Form to validate and save pages data
        form_data = {
            'selected_pages': selected_pages
        }
        form = Step5Form(form_data, instance=project, owner=request.user)
        
        if form.is_valid():
            # Save pages using the form
            form.save(project)
            
            # Update progress
            update_project_progress(project, submitted_step)
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                'completed_steps': project.completed_steps,
                'selected_pages': project.pages,
                'total_pages': len(project.pages)
            })
        else:
            print(f"[views.py] Step 5 Form Errors: {form.errors}")
            return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)
        
    except Exception as e:
        print(f"[views.py] Step 5 Exception: {e}")
        return JsonResponse({'success': False, 'error': str(e)}, status=500)

        
def _handle_step_6(request, project, submitted_step):
    """Handle Step 6: Payment Confirmation"""
    try:
        data = json.loads(request.body)
        payment_data = data.get('payment', {})
        
        print(f"[views.py] Step 6 - Payment Data: {payment_data}")
        
        # Validate required payment data
        required_fields = ['plan', 'payment_type', 'stripe_token', 'total_one_time_cost', 'total_recurring_cost']
        for field in required_fields:
            if field not in payment_data:
                return JsonResponse({'success': False, 'error': f'Missing required field: {field}'}, status=400)
        
        # Prepare form data
        form_data = {
            'plan': payment_data.get('plan'),
            'payment_type': payment_data.get('payment_type', 'recurring'),
            'stripe_token': payment_data.get('stripe_token'),
            'total_one_time_cost': payment_data.get('total_one_time_cost', 0),
            'total_recurring_cost': payment_data.get('total_recurring_cost', 0)
        }
        
        # Create and validate Step5Form
        form = Step5Form(form_data, user=request.user, project=project)
        
        if form.is_valid():
            # Initialize Stripe
            stripe.api_key = settings.STRIPE_SECRET_KEY
            
            plan = form.cleaned_data['plan']
            payment_type = form.cleaned_data['payment_type']
            stripe_token = form.cleaned_data['stripe_token']
            one_time_cost = form.cleaned_data['total_one_time_cost']
            recurring_cost = form.cleaned_data['total_recurring_cost']
            
            customer = None
            charge_id = None
            
            # Handle different payment scenarios
            if payment_type == 'one-time' and one_time_cost > 0:
                # For one-time payments, create charge directly with token
                try:
                    charge = stripe.Charge.create(
                        amount=int(one_time_cost * 100),  # Convert to cents
                        currency='usd',
                        source=stripe_token,
                        description=f"One-time payment for {project.project_name} - {plan} Plan",
                        metadata={
                            'project_id': str(project.uuid),
                            'user_id': request.user.id,
                            'plan': plan,
                            'payment_type': payment_type
                        }
                    )
                    charge_id = charge.id
                    print(f"[views.py] Step 5 - One-time charge successful: {charge_id}")
                    
                    # Create customer for record keeping (without source)
                    customer = stripe.Customer.create(
                        email=request.user.email,
                        name=request.user.get_full_name() or request.user.username,
                        metadata={
                            'user_id': request.user.id,
                            'project_id': str(project.uuid)
                        }
                    )
                except stripe.error.StripeError as e:
                    print(f"[views.py] Step 5 - Stripe charge error: {e}")
                    return JsonResponse({'success': False, 'error': f'Payment failed: {str(e)}'}, status=400)
            
            elif payment_type == 'recurring' and recurring_cost > 0:
                # For recurring payments, create customer with token as source
                try:
                    customer = stripe.Customer.create(
                        email=request.user.email,
                        name=request.user.get_full_name() or request.user.username,
                        source=stripe_token,  # Attach token as source
                        metadata={
                            'user_id': request.user.id,
                            'project_id': str(project.uuid)
                        }
                    )
                    print(f"[views.py] Step 5 - Customer created successfully: {customer.id}")
                except stripe.error.StripeError as e:
                    print(f"[views.py] Step 5 - Stripe customer creation error: {e}")
                    return JsonResponse({'success': False, 'error': f'Customer creation failed: {str(e)}'}, status=400)
            
            # Handle subscription setup for recurring payments
            subscription_id = None
            if payment_type == 'recurring' and recurring_cost > 0 and customer:
                try:
                    # Create product first
                    product_name = f"{plan} Plan - {project.project_name}"
                    product_description = f"Monthly subscription for {project.project_name}"
                    
                    # Sanitize product name and description for Stripe
                    # Remove or replace problematic characters
                    safe_product_name = ''.join(c for c in product_name if c.isprintable())[:127]  # Stripe limit
                    safe_product_description = ''.join(c for c in product_description if c.isprintable())[:300]  # Reasonable limit
                    
                    product = stripe.Product.create(
                        name=safe_product_name,
                        description=safe_product_description,
                        metadata={
                            'project_id': str(project.uuid),
                            'user_id': request.user.id,
                            'plan': plan
                        }
                    )
                    
                    # Create price for the product
                    price = stripe.Price.create(
                        product=product.id,
                        unit_amount=int(recurring_cost * 100),
                        currency='usd',
                        recurring={'interval': 'month'},
                        metadata={
                            'project_id': str(project.uuid),
                            'plan': plan
                        }
                    )
                    
                    # Create subscription using the price
                    subscription = stripe.Subscription.create(
                        customer=customer.id,
                        items=[{
                            'price': price.id
                        }],
                        expand=['latest_invoice.payment_intent'],
                        metadata={
                            'project_id': str(project.uuid),
                            'user_id': request.user.id,
                            'plan': plan,
                            'payment_type': payment_type
                        }
                    )
                    subscription_id = subscription.id
                    print(f"[views.py] Step 5 - Subscription created successfully: {subscription_id}")
                except stripe.error.StripeError as e:
                    print(f"[views.py] Step 5 - Stripe subscription error: {e}")
                    return JsonResponse({'success': False, 'error': f'Subscription creation failed: {str(e)}'}, status=400)
            
            # Save form data to project
            project = form.save(project)
            
            # Create comprehensive payment transaction record
            try:
                # Calculate feature costs breakdown
                selected_features = project.feature_selections.all()
                features_breakdown = {}
                features_total_cents = 0
                
                for feature_selection in selected_features:
                    feature_key = feature_selection.feature.slug.replace('-', '_')
                    feature_cost_cents = int(feature_selection.price_at_selection * 100)
                    features_breakdown[feature_key] = feature_cost_cents
                    features_total_cents += feature_cost_cents
                
                # Determine transaction type and amounts
                if payment_type == 'one-time':
                    transaction_type = 'one_time'
                    total_amount_cents = int(one_time_cost * 100)
                    base_plan_cents = total_amount_cents - features_total_cents
                else:
                    transaction_type = 'subscription'
                    total_amount_cents = int((one_time_cost + recurring_cost) * 100)  # Total due today
                    base_plan_cents = int(recurring_cost * 100) - features_total_cents  # Monthly base cost
                
                # Create payment transaction record
                payment_transaction = PaymentTransaction.objects.create(
                    user=request.user,
                    project=project,
                    stripe_payment_intent_id=subscription_id if payment_type == 'one-time' else None,
                    stripe_charge_id=charge_id,
                    stripe_subscription_id=subscription_id if payment_type == 'recurring' else None,
                    stripe_customer_id=customer.id if customer else None,
                    transaction_type=transaction_type,
                    status='succeeded',  # Since we got here, payment was successful
                    amount_cents=total_amount_cents,
                    currency='USD',
                    plan=plan,
                    payment_type=payment_type,
                    base_plan_amount_cents=base_plan_cents,
                    features_amount_cents=features_total_cents,
                    features_breakdown=features_breakdown,
                    billing_email=request.user.email,
                    processed_at=timezone.now(),
                    stripe_metadata={
                        'project_id': str(project.uuid),
                        'user_id': request.user.id,
                        'plan': plan,
                        'payment_type': payment_type
                    }
                )
                
                print(f"[views.py] Step 5 - Payment transaction record created: {payment_transaction.uuid}")
                
            except Exception as e:
                print(f"[views.py] Step 5 - Error creating payment transaction record: {e}")
                # Continue with the flow even if transaction record creation fails
                payment_transaction = None
            
            # Store Stripe IDs for reference
            if charge_id:
                project.payment_transaction_id = charge_id
            if subscription_id:
                if project.subscription_plan:
                    project.subscription_plan.stripe_subscription_id = subscription_id
                    project.subscription_plan.save()
            
            # Update project status and progress
            project.status = 'payment_completed'
            update_project_progress(project, submitted_step)
            project.save()
            
            print(f"[views.py] Step 5 - Payment processing completed successfully")
            
            return JsonResponse({
                'success': True,
                'project_id': str(project.uuid),
                'current_step': project.current_step,
                'completed_steps': project.completed_steps,
                'payment_summary': {
                    'plan': plan,
                    'payment_type': payment_type,
                    'one_time_cost': float(one_time_cost),
                    'recurring_cost': float(recurring_cost),
                    'charge_id': charge_id,
                    'subscription_id': subscription_id
                }
            })
        else:
            print(f"[views.py] Step 5 Form Errors: {form.errors}")
            return JsonResponse({'success': False, 'errors': form.errors.as_json()}, status=400)
            
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except stripe.error.StripeError as e:
        print(f"[views.py] Step 5 - Stripe error: {e}")
        return JsonResponse({'success': False, 'error': f'Payment processing error: {str(e)}'}, status=400)
    except Exception as e:
        print(f"[views.py] Step 5 Exception: {e}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred'}, status=500)

def _handle_step_6(request, project, submitted_step):
    """Handle Step 6: Order Confirmation"""
    try:
        data = json.loads(request.body)
        confirmation_data = data.get('confirmation', {})
        
        print(f"[views.py] Step 6 - Confirmation Data: {confirmation_data}")
        
        # Update project status to completed
        project.status = 'confirmed'
        update_project_progress(project, submitted_step)
        project.save()
        
        # Send confirmation email (optional)
        # send_confirmation_email.delay(project.uuid)
        
        print(f"[views.py] Step 6 - Project confirmed successfully")
        
        return JsonResponse({
            'success': True,
            'project_id': str(project.uuid),
            'current_step': project.current_step,
            'completed_steps': project.completed_steps,
            'message': 'Order confirmed successfully!'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        print(f"[views.py] Step 6 Exception: {e}")
        return JsonResponse({'success': False, 'error': 'An unexpected error occurred'}, status=500)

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
    
    # Increment views count
    project.increase_views()
    
    # Get related data
    project_features = project.features.all().select_related('category')
    project_images = project.project_images.all()
    
    context = {
        'project': project,
        'project_features': project_features,
        'project_images': project_images,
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
    return render(request, 'pages/projects.html', context)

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
        return redirect('gendmv:index')
    try:
        subscription = UserSubscription.objects.get(user=request.user, is_active=True)
        if subscription.is_renewal_due_soon(days=7):
            messages.info(request, "Your subscription renews soon!")
        return render(request, 'pages/subscription.html', {'subscription': subscription})
    except UserSubscription.DoesNotExist:
        messages.error(request, "Subscription not found.")
        return redirect('gendmv:index')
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
            # Get changed fields before saving
            changed_fields = user_form.get_changed_fields()
            
            # Save the form
            user_form.save()
            
            # Provide specific feedback
            if changed_fields:
                # Convert field names to human-readable format
                field_names = []
                for field in changed_fields:
                    if field == 'first_name':
                        field_names.append('First Name')
                    elif field == 'last_name':
                        field_names.append('Last Name')
                    elif field == 'phone_number':
                        field_names.append('Phone Number')
                    else:
                        field_names.append(field.replace('_', ' ').title())
                
                if len(field_names) == 1:
                    messages.success(request, f'{field_names[0]} has been updated successfully.')
                else:
                    field_list = ', '.join(field_names[:-1]) + f' and {field_names[-1]}'
                    messages.success(request, f'{field_list} have been updated successfully.')
            else:
                messages.info(request, 'No changes were made to your profile.')
            
            return redirect('gendmv:view_profile')
        else:
            messages.error(request, 'Failed to update user profile. Please check the form for errors.')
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
            new_password_form = PasswordResetNewPasswordForm(request.POST)
            if new_password_form.is_valid():
                new_password = new_password_form.cleaned_data['new_password']
                user.set_password(new_password)  # Set the new password
                user.save()
                # Optional: Automatically log the user in after password reset
                # login(request, user)
                
                # Optional: To keep the user’s session active if already logged in
                # update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been reset successfully. You can now sign in with your new password.')
                
                # Optional: Automatically log the user in after password reset
                # login(request, user)

                return redirect('gendmv:auth_signin')
            else:
                messages.error(request, 'Please correct the errors and try again.')
        else:
            new_password_form = PasswordResetNewPasswordForm()
        return render(request, 'auth/set_password.html', {
            'new_password_form': new_password_form,
            'token': token,
            'user_uuid': user_uuid
        })
    else:
        error_message = 'The reset link is invalid or has expired. Please request a new password reset.'
        
        # Handle AJAX requests for invalid tokens
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': error_message,
                'redirect_url': reverse('gendmv:auth_recover_account')
            }, status=400)
        
        messages.error(request, error_message)
        return redirect('gendmv:auth_recover_account')
    
    
def update_user_profile_image(request):
    if request.method == 'POST':
        user_profile_image_form = UserProfileImageForm(request.POST, request.FILES)
        if user_profile_image_form.is_valid():
            request.user.profile_picture = user_profile_image_form.cleaned_data['profile_picture']
            request.user.save()
            messages.success(request, 'Profile image updated successfully!')
            return redirect('gendmv:view_profile')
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
            return redirect('gendmv:view_profile')  # Redirect to a success page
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
    if not request.user.is_authenticated:
        return redirect('gendmv:auth_signin')
    
    # Get notifications with filtering options
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')
    
    # Base queryset
    notifications_queryset = Notification.objects.filter(user=request.user).exclude(status='archived')
    
    # Apply filters
    if status_filter:
        notifications_queryset = notifications_queryset.filter(status=status_filter)
    if type_filter:
        notifications_queryset = notifications_queryset.filter(notification_type=type_filter)
    
    # Order by creation date (newest first)
    user_notifications = notifications_queryset.order_by('-created_date')
    
    # Generate notification history for frontend
    notifications_history = utils.generate_notifications_history(request.user, user_notifications)
    
    # Get statistics for dashboard
    total_notifications = Notification.objects.filter(user=request.user).exclude(status='archived').count()
    unread_count = Notification.objects.filter(user=request.user, status='new').count()
    high_priority_count = Notification.objects.filter(
        user=request.user, 
        notification_type__in=['security', 'payment']
    ).exclude(status='archived').count()
    
    # Today's notifications
    today = timezone.now().date()
    today_count = Notification.objects.filter(
        user=request.user,
        created_date__date=today
    ).exclude(status='archived').count()
    
    # Available notification types for filter dropdown
    notification_types = Notification.objects.filter(
        user=request.user
    ).exclude(status='archived').values_list('notification_type', flat=True).distinct()
    
    context = {
        'all_notifications': json.dumps(notifications_history),
        'total_notifications': total_notifications,
        'unread_count': unread_count,
        'high_priority_count': high_priority_count,
        'today_count': today_count,
        'notification_types': [t for t in notification_types if t],  # Remove None values
        'current_status_filter': status_filter,
        'current_type_filter': type_filter,
    }
    return render(request, 'pages/notifications.html', context)


@require_POST
def update_notification_status(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        data = json.loads(request.body)
        uuid = data.get('uuid')
        status = data.get('status')
        
        # Validate status
        valid_statuses = ['new', 'read', 'archived']
        if status not in valid_statuses:
            return JsonResponse({'error': 'Invalid status'}, status=400)
        
        # Update notification
        try:
            notification = Notification.objects.get(uuid=uuid, user=request.user)
            notification.status = status
            notification.save(update_fields=['status'])
        except Notification.DoesNotExist:
            return JsonResponse({'error': 'Notification not found'}, status=404)
        
        # Fetch updated notifications (exclude archived for main view)
        updated_notifications = Notification.objects.filter(
            user=request.user
        ).exclude(status='archived').order_by('-created_date')
        
        updated_notifications_history = utils.generate_notifications_history(
            request.user, updated_notifications
        )
        
        # Get updated statistics
        unread_count = Notification.objects.filter(user=request.user, status='new').count()
        total_count = updated_notifications.count()
        
        return JsonResponse({
            'success': True,
            'updated_notifications': updated_notifications_history,
            'unread_count': unread_count,
            'total_count': total_count,
            'message': f'Notification marked as {status}'
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred'}, status=500)


@require_POST
def bulk_update_notifications(request):
    """Handle bulk operations on notifications"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        data = json.loads(request.body)
        notification_uuids = data.get('uuids', [])
        action = data.get('action')  # 'mark_read', 'archive', 'delete'
        
        if not notification_uuids or not action:
            return JsonResponse({'error': 'Missing required data'}, status=400)
        
        # Get notifications belonging to the user
        notifications = Notification.objects.filter(
            uuid__in=notification_uuids,
            user=request.user
        )
        
        if not notifications.exists():
            return JsonResponse({'error': 'No notifications found'}, status=404)
        
        count = notifications.count()
        
        # Perform bulk action
        if action == 'mark_read':
            notifications.update(status='read')
            message = f'Marked {count} notifications as read'
        elif action == 'archive':
            notifications.update(status='archived')
            message = f'Archived {count} notifications'
        elif action == 'delete':
            notifications.delete()
            message = f'Deleted {count} notifications'
        else:
            return JsonResponse({'error': 'Invalid action'}, status=400)
        
        # Get updated notifications list
        updated_notifications = Notification.objects.filter(
            user=request.user
        ).exclude(status='archived').order_by('-created_date')
        
        updated_notifications_history = utils.generate_notifications_history(
            request.user, updated_notifications
        )
        
        # Updated statistics
        unread_count = Notification.objects.filter(user=request.user, status='new').count()
        total_count = updated_notifications.count()
        
        return JsonResponse({
            'success': True,
            'updated_notifications': updated_notifications_history,
            'unread_count': unread_count,
            'total_count': total_count,
            'message': message
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON data'}, status=400)
    except Exception as e:
        return JsonResponse({'error': 'An error occurred'}, status=500)


def api_get_notification_stats(request):
    """API endpoint to get notification statistics"""
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    
    try:
        # Get user notification statistics
        total_notifications = Notification.objects.filter(user=request.user).exclude(status='archived').count()
        unread_count = Notification.objects.filter(user=request.user, status='new').count()
        high_priority_count = Notification.objects.filter(
            user=request.user, 
            notification_type__in=['security', 'payment']
        ).exclude(status='archived').count()
        
        # Today's notifications
        today = timezone.now().date()
        today_count = Notification.objects.filter(
            user=request.user,
            created_date__date=today
        ).exclude(status='archived').count()
        
        # Recent activity (last 7 days)
        week_ago = timezone.now() - timedelta(days=7)
        recent_count = Notification.objects.filter(
            user=request.user,
            created_date__gte=week_ago
        ).exclude(status='archived').count()
        
        return JsonResponse({
            'total_notifications': total_notifications,
            'unread_count': unread_count,
            'high_priority_count': high_priority_count,
            'today_count': today_count,
            'recent_count': recent_count,
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return JsonResponse({'error': 'An error occurred'}, status=500)
################### End User Views ##############################

              










################### Test Views ###################   
def view_test(request):
    # Simple test view for breadcrumb demonstration
    context = {
        'test_message': 'This is a test page to demonstrate the breadcrumb system.',
    }
    return render(request, 'examples/breadcrumb_example.html', context)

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


######################## Stripe Webhook Handler ###########################
from django.views.decorators.csrf import csrf_exempt
from gendmv.models import StripeWebhookLog

@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Handle Stripe webhook events"""
    import json
    
    try:
        payload = request.body
        event_data = json.loads(payload)
        
        # Get event details
        event_id = event_data.get('id', '')
        event_type = event_data.get('type', 'other')
        
        # Map common event types
        event_type_mapping = {
            'payment_intent.succeeded': 'payment_intent.succeeded',
            'payment_intent.payment_failed': 'payment_intent.payment_failed',
            'invoice.payment_succeeded': 'invoice.payment_succeeded',
            'invoice.payment_failed': 'invoice.payment_failed',
            'customer.subscription.created': 'customer.subscription.created',
            'customer.subscription.updated': 'customer.subscription.updated',
            'customer.subscription.deleted': 'customer.subscription.deleted',
            'charge.succeeded': 'charge.succeeded',
            'charge.failed': 'charge.failed',
        }
        
        mapped_event_type = event_type_mapping.get(event_type, 'other')
        
        # Create webhook log entry
        webhook_log = StripeWebhookLog.objects.create(
            stripe_event_id=event_id,
            event_type=mapped_event_type,
            raw_data=event_data,
            processed=False
        )
        
        # Process specific webhook types
        if event_type == 'payment_intent.succeeded':
            _process_payment_intent_succeeded(event_data, webhook_log)
        elif event_type == 'payment_intent.payment_failed':
            _process_payment_intent_failed(event_data, webhook_log)
        elif event_type in ['invoice.payment_succeeded', 'charge.succeeded']:
            _process_payment_succeeded(event_data, webhook_log)
        elif event_type in ['invoice.payment_failed', 'charge.failed']:
            _process_payment_failed(event_data, webhook_log)
        
        # Mark as processed
        webhook_log.processed = True
        webhook_log.save()
        
        print(f"[stripe_webhook] Successfully processed webhook: {event_id} - {event_type}")
        return HttpResponse(status=200)
        
    except json.JSONDecodeError as e:
        print(f"[stripe_webhook] JSON decode error: {e}")
        return HttpResponse(status=400)
    except Exception as e:
        print(f"[stripe_webhook] Error processing webhook: {e}")
        if 'webhook_log' in locals():
            webhook_log.processing_error = str(e)
            webhook_log.save()
        return HttpResponse(status=500)


def _process_payment_intent_succeeded(event_data, webhook_log):
    """Process successful payment intent"""
    try:
        payment_intent = event_data.get('data', {}).get('object', {})
        payment_intent_id = payment_intent.get('id')
        
        # Find related transaction
        transaction = PaymentTransaction.objects.filter(
            stripe_payment_intent_id=payment_intent_id
        ).first()
        
        if transaction:
            transaction.mark_as_succeeded()
            webhook_log.related_transaction = transaction
            webhook_log.save()
            print(f"[stripe_webhook] Updated transaction {transaction.uuid} as succeeded")
        else:
            print(f"[stripe_webhook] No transaction found for payment intent: {payment_intent_id}")
            
    except Exception as e:
        print(f"[stripe_webhook] Error processing payment_intent.succeeded: {e}")
        webhook_log.processing_error = str(e)
        webhook_log.save()


def _process_payment_intent_failed(event_data, webhook_log):
    """Process failed payment intent"""
    try:
        payment_intent = event_data.get('data', {}).get('object', {})
        payment_intent_id = payment_intent.get('id')
        failure_reason = payment_intent.get('last_payment_error', {}).get('message', 'Unknown error')
        failure_code = payment_intent.get('last_payment_error', {}).get('code')
        
        # Find related transaction
        transaction = PaymentTransaction.objects.filter(
            stripe_payment_intent_id=payment_intent_id
        ).first()
        
        if transaction:
            transaction.mark_as_failed(reason=failure_reason, code=failure_code)
            webhook_log.related_transaction = transaction
            webhook_log.save()
            print(f"[stripe_webhook] Updated transaction {transaction.uuid} as failed: {failure_reason}")
        else:
            print(f"[stripe_webhook] No transaction found for payment intent: {payment_intent_id}")
            
    except Exception as e:
        print(f"[stripe_webhook] Error processing payment_intent.payment_failed: {e}")
        webhook_log.processing_error = str(e)
        webhook_log.save()


def _process_payment_succeeded(event_data, webhook_log):
    """Process successful charges or invoices"""
    try:
        data_object = event_data.get('data', {}).get('object', {})
        charge_id = data_object.get('id')
        
        # Try to find transaction by charge_id
        transaction = PaymentTransaction.objects.filter(
            stripe_charge_id=charge_id
        ).first()
        
        if transaction and transaction.status != 'succeeded':
            transaction.mark_as_succeeded()
            webhook_log.related_transaction = transaction
            webhook_log.save()
            print(f"[stripe_webhook] Updated transaction {transaction.uuid} as succeeded via charge")
            
    except Exception as e:
        print(f"[stripe_webhook] Error processing payment succeeded: {e}")
        webhook_log.processing_error = str(e)
        webhook_log.save()


def _process_payment_failed(event_data, webhook_log):
    """Process failed charges or invoices"""
    try:
        data_object = event_data.get('data', {}).get('object', {})
        charge_id = data_object.get('id')
        failure_reason = data_object.get('failure_message', 'Unknown error')
        failure_code = data_object.get('failure_code')
        
        # Try to find transaction by charge_id
        transaction = PaymentTransaction.objects.filter(
            stripe_charge_id=charge_id
        ).first()
        
        if transaction and transaction.status != 'failed':
            transaction.mark_as_failed(reason=failure_reason, code=failure_code)
            webhook_log.related_transaction = transaction
            webhook_log.save()
            print(f"[stripe_webhook] Updated transaction {transaction.uuid} as failed via charge")
            
    except Exception as e:
        print(f"[stripe_webhook] Error processing payment failed: {e}")
        webhook_log.processing_error = str(e)
        webhook_log.save()


######################## Usage Tracking & Business APIs ###########################
from gendmv.business_services import UsageTrackingService, SubscriptionBillingService

@login_required
def api_track_usage(request):
    """API endpoint to track feature usage"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        data = json.loads(request.body)
        
        # Required fields
        required_fields = ['project_id', 'feature_slug', 'usage_type', 'quantity']
        for field in required_fields:
            if field not in data:
                return JsonResponse({'error': f'Missing required field: {field}'}, status=400)
        
        # Get project
        try:
            project = Project.objects.get(uuid=data['project_id'], user=request.user)
        except Project.DoesNotExist:
            return JsonResponse({'error': 'Project not found'}, status=404)
        
        # Check usage limits first
        limit_check = UsageTrackingService.check_usage_limits(
            user=request.user,
            feature_slug=data['feature_slug'],
            usage_type=data['usage_type'],
            additional_quantity=float(data['quantity'])
        )
        
        if not limit_check['allowed']:
            return JsonResponse({
                'error': 'Usage limit exceeded',
                'limit_info': limit_check
            }, status=403)
        
        # Record usage
        usage = UsageTrackingService.record_usage(
            user=request.user,
            project=project,
            feature_slug=data['feature_slug'],
            usage_type=data['usage_type'],
            quantity=data['quantity'],
            metadata=data.get('metadata', {})
        )
        
        return JsonResponse({
            'success': True,
            'usage_id': str(usage.uuid),
            'total_cost': float(usage.total_cost),
            'remaining_limit': limit_check.get('remaining'),
            'limit_info': limit_check
        })
        
    except ValueError as e:
        return JsonResponse({'error': str(e)}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Internal error: {str(e)}'}, status=500)


@login_required
def api_get_usage_summary(request):
    """API endpoint to get usage summary for current month"""
    try:
        # Get query parameters
        feature_slug = request.GET.get('feature_slug')
        usage_type = request.GET.get('usage_type')
        
        # Get monthly usage
        usage_summary = UsageTrackingService.get_monthly_usage(
            user=request.user,
            feature_slug=feature_slug,
            usage_type=usage_type
        )
        
        # Get current subscription and limits
        subscription = request.user.subscriptions.filter(is_active=True).first()
        plan_limits = {}
        
        if subscription:
            plan_limits_config = getattr(settings, 'SUBSCRIPTION_PLAN_LIMITS', {})
            plan_limits = plan_limits_config.get(subscription.subscription_plan, {})
        
        return JsonResponse({
            'usage_summary': {
                'total_quantity': float(usage_summary['total_quantity'] or 0),
                'total_cost': float(usage_summary['total_cost'] or 0)
            },
            'subscription_plan': subscription.subscription_plan if subscription else None,
            'plan_limits': plan_limits,
            'billing_period': UsageTrackingService._get_current_billing_period(request.user)
        })
        
    except Exception as e:
        return JsonResponse({'error': f'Internal error: {str(e)}'}, status=500)


@login_required
def api_get_billing_preview(request):
    """API endpoint to get billing preview for current month"""
    try:
        # Calculate monthly bill
        bill_info = SubscriptionBillingService.calculate_monthly_bill(request.user)
        
        if not bill_info:
            return JsonResponse({'error': 'No active subscription found'}, status=404)
        
        return JsonResponse({
            'billing_preview': {
                'base_cost': float(bill_info['base_cost']),
                'usage_charges': float(bill_info['usage_charges']),
                'overage_charges': float(bill_info['overage_charges']),
                'total': float(bill_info['total']),
                'billing_period_start': bill_info['billing_period_start'].isoformat(),
                'billing_period_end': bill_info['billing_period_end'].isoformat()
            }
        })
        
    except Exception as e:
        return JsonResponse({'error': f'Internal error: {str(e)}'}, status=500)


@login_required
def api_check_feature_access(request):
    """API endpoint to check if user can access a specific feature"""
    try:
        feature_slug = request.GET.get('feature_slug')
        if not feature_slug:
            return JsonResponse({'error': 'feature_slug parameter required'}, status=400)
        
        subscription = request.user.subscriptions.filter(is_active=True).first()
        if not subscription:
            return JsonResponse({
                'has_access': False,
                'reason': 'No active subscription'
            })
        
        # Check if feature is included in plan
        try:
            from gendmv.models import PlanLimit
            plan_limit = PlanLimit.objects.get(
                plan_name=subscription.subscription_plan,
                feature__slug=feature_slug
            )
            
            return JsonResponse({
                'has_access': plan_limit.is_included or not plan_limit.requires_upgrade,
                'is_included': plan_limit.is_included,
                'requires_upgrade': plan_limit.requires_upgrade,
                'monthly_limit': plan_limit.monthly_limit,
                'overage_cost': float(plan_limit.overage_cost_per_unit)
            })
            
        except PlanLimit.DoesNotExist:
            # Default behavior - assume accessible for now
            return JsonResponse({
                'has_access': True,
                'is_included': False,
                'requires_upgrade': False,
                'monthly_limit': None,
                'overage_cost': 0
            })
        
    except Exception as e:
        return JsonResponse({'error': f'Internal error: {str(e)}'}, status=500)


@require_POST
def analyze_feature_request(request):
    """
    Enhanced endpoint to analyze feature requests with business logic
    """
    try:
        data = json.loads(request.body)
        feature_slug = data.get('feature_slug')
        current_plan = data.get('current_plan', 'Starter')
        
        if not feature_slug:
            return JsonResponse({'error': 'Feature slug is required'}, status=400)
        
        # Create a mock user with the specified plan for analysis
        from gendmv.business_services import FeatureSelectionService
        from gendmv.models import UserSubscription
        from decimal import Decimal
        
        # Mock user subscription for analysis
        class MockUser:
            def __init__(self, plan):
                self.plan = plan
                
            @property  
            def subscriptions(self):
                class MockSubscriptionManager:
                    def __init__(self, plan):
                        self.plan = plan
                    
                    def filter(self, is_active=True):
                        return self
                    
                    def first(self):
                        if self.plan:
                            mock_subscription = type('MockSubscription', (), {
                                'subscription_plan': self.plan,
                                'base_price': Decimal('9.00') if self.plan == 'Starter' 
                                            else Decimal('19.00') if self.plan == 'Pro' 
                                            else Decimal('49.00')
                            })
                            return mock_subscription
                        return None
                        
                return MockSubscriptionManager(self.plan)
        
        mock_user = MockUser(current_plan)
        
        # Get the analysis
        analysis = FeatureSelectionService.analyze_feature_request(mock_user, feature_slug)
        
        return JsonResponse(analysis)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Internal error: {str(e)}'}, status=500)