from django.conf import settings
from django.template.loader import render_to_string
from .models import Notification, Chat
from .utils import generate_notifications_history, get_user_chat_history
from django.core import serializers
from django.contrib.sites.shortcuts import get_current_site
import json

def notifications_context_processor(request):
    if request.user.is_authenticated:
        nots = Notification.objects.filter(user=request.user, status='new').order_by('-created_date')[:3]
        
        notifications_history = generate_notifications_history(request.user, nots)
    else:
        notifications_history = []

    return {
        'user_notifications': json.dumps(notifications_history)
    }
    
def google_analytics_context_processor(request):
    """
    Returns analytics and CAPTCHA keys, and checks if the environment is localhost.
    """

    current_site = get_current_site(request)
    hostname = current_site.domain
    
    # Define localhost identifiers and production domains
    localhost_hosts = ['localhost', '127.0.0.1', '::1']
    is_localhost = hostname in localhost_hosts or hostname.startswith('localhost:')

    # Checking against a production domain or environment variable
    production_domains = ['devdmv.com']
    is_production = hostname in production_domains
    return {
        'google_captcha_site_key': settings.GOOGLE_RECAPTCHA_SITE_KEY if not settings.DEBUG and settings.GOOGLE_RECAPTCHA_SITE_KEY else None,
        'google_maps_site_key': settings.GOOGLE_MAPS_API_KEY,
        'stripe_public_key': settings.STRIPE_PUBLIC_KEY,
        'is_localhost': is_localhost,
        'is_production': is_production,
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