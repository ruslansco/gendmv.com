from django import template

register = template.Library()

@register.filter(name='get_group_name')
def get_group_name(user):
    """
    Returns the name of the user's group.
    """
    groups = user.groups.all()
    if groups.exists():
        return groups.first().name
    return 'No group'

@register.filter(name='has_group')
def has_group(user, group_name):
    """
    Checks if the user belongs to a specific group.
    """
    return user.groups.filter(name=group_name).exists()