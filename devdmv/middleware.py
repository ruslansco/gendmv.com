from django.utils import timezone
from django.conf import settings
from devdmv.models import User

class UpdateLastActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.user.is_authenticated:
            request.user.update_activity()
        return response

class ImpersonateMiddleware:
    """
    Middleware class for impersonating users in a Django application.

    This middleware allows superusers with the 'admin' group to impersonate other users.
    It sets the 'impersonate_uuid' session variable to the UUID of the user being impersonated.
    The original user can be restored by removing the 'impersonate_uuid' session variable.

    Usage:
    1. Add 'ImpersonateMiddleware' to the MIDDLEWARE setting in your Django project's settings.py file.
    2. Append '__impersonate=<user_uuid>' to the URL to impersonate a user.
    3. Append '__unimpersonate' to the URL to stop impersonating and restore the original user.
    """
 
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self.process_request(request)
        response = self.get_response(request)
        return response
    
    def process_request(self, request):
        if request.user.is_authenticated and request.user.is_superuser and request.user.has_group('admin'):
            if "__impersonate" in request.GET:
                request.session['impersonate_uuid'] = request.GET["__impersonate"]
            elif "__unimpersonate" in request.GET:
                request.session.pop('impersonate_uuid', None)
                
            if 'impersonate_uuid' in request.session:
                try:
                    impersonate_user = User.objects.get(uuid=request.session['impersonate_uuid'])
                    request.impersonate_user = impersonate_user
                    request.user = impersonate_user
                except User.DoesNotExist:
                    request.session.pop('impersonate_uuid', None)

    