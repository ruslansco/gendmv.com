from django.conf import settings
from django.template.loader import render_to_string
from .models import Notification
from .utils import generate_notifications_history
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

def google_analytics(request):
    """
    Returns analytics key.
    """
    return {'google_analytics_key': settings.GOOGLE_ANALYTICS_KEY if not settings.DEBUG and settings.GOOGLE_ANALYTICS_KEY else None,
            'google_captcha_site_key': settings.GOOGLE_RECAPTCHA_SITE_KEY if not settings.DEBUG and settings.GOOGLE_RECAPTCHA_SITE_KEY else None}