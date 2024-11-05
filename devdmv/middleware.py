from django.utils import timezone
from django.conf import settings
from devdmv.models import User, UserActivityLog, IPAddress
from django.utils.deprecation import MiddlewareMixin
from .tasks import detect_location_by_ip  # Import the location detection utility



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


class UserActivityLogMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        # Only track authenticated users
        if request.user.is_authenticated:
            user = request.user
            path = request.path
            method = request.method
            session_id = request.session.session_key
            ip_address = request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            referrer = request.META.get('HTTP_REFERER', '')
            query_params = request.META.get('QUERY_STRING', '')

            # Detect the location using the IP address
            location = detect_location_by_ip(ip_address)

            # Create a new IPAddress record with the detected location data
            if location:
                ip_info = IPAddress.objects.create(
                    user=user,
                    ip_address=ip_address,
                    continent=location['continent'],
                    country=location['country'],
                    country_short=location['country_short'],
                    state=location['state'],
                    state_short=location['state_short'],
                    city=location['city'],
                    zipcode=location['zipcode'],
                    network=location['network'],
                    latitude=location['latitude'],
                    longitude=location['longitude'],
                )
            else:
                ip_info = IPAddress.objects.create(
                    user=user,
                    ip_address=ip_address
                )

            # Create the UserActivityLog record, linking it to the newly created IP address record
            activity = UserActivityLog.objects.create(
                user=user,
                session_id=session_id,
                path=path,
                method=method,
                ip_address=ip_address,
                ip_info=ip_info,  # Link the IP information record
                user_agent=user_agent,
                referrer=referrer,
                query_params=query_params,
                event_type='page_view'
            )

            # Temporarily store the Log object in the request for later use in process_response
            request.user_activity = activity

        return None

    def process_response(self, request, response):
        # Update the status code of the UserActivityLog record after the response has been processed
        if hasattr(request, 'user_activity'):
            request.user_activity.status_code = response.status_code
            request.user_activity.save(update_fields=['status_code'])

        return response

