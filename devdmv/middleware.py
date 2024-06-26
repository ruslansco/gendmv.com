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
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        self.process_request(request)
        response = self.get_response(request)
        return response

    def process_request(self, request):
        if request.user.is_superuser and request.user.has_group('admin') and "__impersonate" in request.GET:
            request.session['impersonate_uuid'] = str(request.GET["__impersonate"])
        elif "__unimpersonate" in request.GET:
            del request.session['impersonate_uuid']
        if request.user.is_superuser and request.user.has_group('admin') and 'impersonate_uuid' in request.session:
            try:
                impersonate_user = User.objects.get(uuid=request.session['impersonate_uuid'])
                request.impersonate_user = impersonate_user  # Pass impersonated user to request object
                print(request.impersonate_user)
            except User.DoesNotExist:
                # Handle the case where the user does not exist
                request.session.pop('impersonate_uuid', None)
                
            request.user = User.objects.get(uuid=request.session['impersonate_uuid']) 