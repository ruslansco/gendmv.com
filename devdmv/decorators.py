from functools import wraps
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied

def group_required(group_name):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Check if the user belongs to the specified group
            if not Group.objects.filter(name=group_name, user=request.user).exists():
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator