from django.conf import settings
from django.template.loader import render_to_string
from .models import Notification, Chat
from .utils import generate_notifications_history, get_user_chat_history
from .forms import HeaderSignInForm
from django.core import serializers
from django.contrib.sites.shortcuts import get_current_site
from django.urls import resolve, reverse, NoReverseMatch
import json

def header_form_context_processor(request):
    """Make HeaderSignInForm globally available in all templates"""
    return {
        'header_sign_in_form': HeaderSignInForm()
    }

def notifications_context_processor(request):
    if request.user.is_authenticated:
        # Get recent notifications for the header dropdown (limit to 10)
        recent_notifications = Notification.objects.filter(
            user=request.user
        ).exclude(status='archived').order_by('-created_date')[:10]
        
        # Generate history for the header
        notifications_history = generate_notifications_history(request.user, recent_notifications)
        
        # Get counts for the header
        unread_count = Notification.objects.filter(user=request.user, status='new').count()
        total_count = Notification.objects.filter(user=request.user).exclude(status='archived').count()
        
        # Get only unread for the header preview (limit to 3)
        header_notifications = Notification.objects.filter(
            user=request.user, status='new'
        ).order_by('-created_date')[:3]
        header_notifications_history = generate_notifications_history(request.user, header_notifications)
        
    else:
        notifications_history = []
        header_notifications_history = []
        unread_count = 0
        total_count = 0

    return {
        'user_notifications': json.dumps(header_notifications_history),  # For legacy compatibility
        'all_notifications': json.dumps(notifications_history),  # For the enhanced modal
        'notifications_unread_count': unread_count,
        'notifications_total_count': total_count,
    }
    
def google_analytics_context_processor(request):
    """
    Returns analytics and CAPTCHA keys, and checks if the environment is localhost.
    """
    from django.core.cache import cache
    from . import utils

    current_site = get_current_site(request)
    hostname = current_site.domain
    
    # Define localhost identifiers and production domains
    localhost_hosts = ['localhost', '127.0.0.1', '::1']
    is_localhost = hostname in localhost_hosts or hostname.startswith('localhost:')

    # Checking against a production domain or environment variable
    production_domains = ['gendmv.com']
    is_production = hostname in production_domains
    
    # Security tracking for captcha requirement
    client_ip = utils.get_client_ip(request)
    current_path = request.path
    
    # Determine captcha requirements based on current page and security tracking
    captcha_required = False
    if not settings.DEBUG:
        if 'signin' in current_path:
            session_attempts = request.session.get('signin_attempts', 0)
            ip_attempts = cache.get(f'failed_signin_{client_ip}', 0)
            captcha_required = session_attempts >= 2 or ip_attempts >= 3
        elif 'signup' in current_path:
            # Always show captcha for signup in production since form validation requires it
            captcha_required = True
        elif 'recover' in current_path:
            session_attempts = request.session.get('recover_attempts', 0)
            ip_attempts = cache.get(f'failed_recover_{client_ip}', 0)
            captcha_required = session_attempts >= 1 or ip_attempts >= 2
    
    return {
        'google_captcha_site_key': settings.GOOGLE_RECAPTCHA_SITE_KEY if not settings.DEBUG and settings.GOOGLE_RECAPTCHA_SITE_KEY else None,
        'google_maps_site_key': settings.GOOGLE_MAPS_API_KEY,
        'is_localhost': is_localhost,
        'is_production': is_production,
        'captcha_required': captcha_required,
        'client_ip_hash': hash(client_ip) if client_ip else None,  # For debugging without exposing real IP
    }
    
################ RETIRED CODE #################
def chat_context_processor(request):
    if request.user.is_authenticated:
        current_user_chat_history = get_user_chat_history(request.user)
    else:
        current_user_chat_history = []
    return {'user_all_chat_history': json.dumps(current_user_chat_history)}

def chat_support_context_processor(request):
    if request.user.is_authenticated:
        #user_chats = Chat.objects.filter(user=request.user).order_by('-created_date').prefetch_related('dialogue')
        #latest_chat = user_chats.order_by('-updated_date').first()
        
        # Retrieve all chats and their dialogues for the user
        #user_chats_history = generate_chat_history(request.user, user_chats)
        latest_chat = {}
        user_chats_history = {}
    else: 
        latest_chat = {}
        user_chats_history = {}
    return {
        'latest_chat': latest_chat,
        'user_chats_history': json.dumps(user_chats_history),
    }


def breadcrumb_context(request):
    """
    Breadcrumb context processor for automatic breadcrumb generation.
    """
    try:
        current_url = resolve(request.path_info)
        url_name = current_url.url_name
        namespace = current_url.namespace
        
        # Build qualified name
        qualified_name = url_name
        if namespace:
            qualified_name = f"{namespace}:{url_name}"
        
        # Default breadcrumb mapping
        breadcrumb_map = {
            'index': 'Home',
            'view_projects': 'Projects',
            'view_project': 'Project Details',
            'create_project_start': 'Create Project',
            'create_project_step': 'Create Project',
            'view_profile': 'Profile',
            'display_support': 'Support',
            'display_about': 'About',
            'display_contact': 'Contact',
            'view_notifications': 'Notifications',
            'view_mailbox': 'Mailbox',
            'view_chats': 'Chats',
            'display_chat': 'Chat',
            # Add more mappings as needed
        }
        
        current_page_title = breadcrumb_map.get(qualified_name, breadcrumb_map.get(url_name, url_name.replace('_', ' ').title()))
        
        return {
            'current_url_name': url_name,
            'current_namespace': namespace,
            'current_qualified_name': qualified_name,
            'current_page_title': current_page_title,
        }
    except:
        return {
            'current_url_name': '',
            'current_namespace': '',
            'current_qualified_name': '',
            'current_page_title': 'Page',
        }


def page_meta_context(request):
    """
    Page metadata context processor for SEO and breadcrumb enhancement.
    """
    try:
        current_url = resolve(request.path_info)
        url_name = current_url.url_name
        
        # Default meta information
        meta_map = {
            'index': {
                'title': 'Home',
                'description': 'Welcome to GenDMV',
                'icon': 'fas fa-home'
            },
            'view_projects': {
                'title': 'Projects Dashboard',
                'description': 'Manage and view your projects',
                'icon': 'fas fa-project-diagram'
            },
            'view_project': {
                'title': 'Project Details',
                'description': 'View project information and details',
                'icon': 'fas fa-info-circle'
            },
            'create_project_start': {
                'title': 'Create New Project',
                'description': 'Start a new project',
                'icon': 'fas fa-plus'
            },
            'view_profile': {
                'title': 'User Profile',
                'description': 'Manage your profile information',
                'icon': 'fas fa-user'
            },
            'display_support': {
                'title': 'Support',
                'description': 'Get help and support',
                'icon': 'fas fa-life-ring'
            },
            'display_about': {
                'title': 'About',
                'description': 'Learn more about us',
                'icon': 'fas fa-info'
            },
            'display_contact': {
                'title': 'Contact',
                'description': 'Get in touch with us',
                'icon': 'fas fa-envelope'
            },
        }
        
        page_meta = meta_map.get(url_name, {
            'title': url_name.replace('_', ' ').title(),
            'description': f'{url_name.replace("_", " ").title()} page',
            'icon': 'fas fa-page'
        })
        
        return {
            'page_meta': page_meta,
        }
    except:
        return {
            'page_meta': {
                'title': 'Page',
                'description': 'Page content',
                'icon': 'fas fa-page'
            },
        }