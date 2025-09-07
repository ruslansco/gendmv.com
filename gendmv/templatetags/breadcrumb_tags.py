from django import template
from django.urls import reverse, NoReverseMatch
from django.utils.safestring import mark_safe
import re

register = template.Library()

@register.simple_tag(takes_context=True)
def breadcrumb(context, title, url_name=None, *args, **kwargs):
    """
    Add a breadcrumb item to the context.
    Usage: {% breadcrumb "Home" "home" %}
           {% breadcrumb "Projects" "projects:list" %}
           {% breadcrumb project.name %}  <!-- Current page, no link -->
    """
    request = context['request']
    
    # Initialize breadcrumbs list if it doesn't exist
    if 'breadcrumbs' not in context:
        context['breadcrumbs'] = []
    
    breadcrumb_item = {
        'title': title,
        'url': None,
        'is_current': url_name is None  # If no URL provided, it's the current page
    }
    
    # Generate URL if url_name is provided
    if url_name:
        try:
            breadcrumb_item['url'] = reverse(url_name, args=args, kwargs=kwargs)
            breadcrumb_item['is_current'] = False
        except NoReverseMatch:
            # If URL can't be reversed, treat as text-only breadcrumb
            breadcrumb_item['url'] = None
            breadcrumb_item['is_current'] = True
    
    context['breadcrumbs'].append(breadcrumb_item)
    return ''

@register.inclusion_tag('components/common/breadcrumbs.html', takes_context=True)
def render_breadcrumbs(context):
    """
    Render the breadcrumbs HTML.
    Usage: {% render_breadcrumbs %}
    """
    breadcrumbs = context.get('breadcrumbs', [])
    
    # Always add Home as first breadcrumb if not already present
    if not breadcrumbs or breadcrumbs[0]['title'] != 'Home':
        home_breadcrumb = {
            'title': 'Home',
            'url': reverse('gendmv:index'),
            'is_current': False
        }
        breadcrumbs.insert(0, home_breadcrumb)
    
    return {
        'breadcrumbs': breadcrumbs,
        'request': context['request']
    }

@register.simple_tag(takes_context=True)
def auto_breadcrumb(context):
    """
    Automatically generate breadcrumbs based on URL path.
    Usage: {% auto_breadcrumb %}
    """
    request = context['request']
    path = request.path.strip('/')
    
    if not path:
        return ''
    
    # Initialize breadcrumbs with Home
    context['breadcrumbs'] = [{
        'title': 'Home',
        'url': reverse('gendmv:index'),
        'is_current': False
    }]
    
    # Split path and create breadcrumbs
    path_parts = path.split('/')
    current_path = ''
    
    for i, part in enumerate(path_parts):
        if not part:
            continue
            
        current_path += '/' + part
        is_current = (i == len(path_parts) - 1)
        
        # Clean up the part name for display
        title = part.replace('-', ' ').replace('_', ' ').title()
        
        breadcrumb_item = {
            'title': title,
            'url': current_path if not is_current else None,
            'is_current': is_current
        }
        
        context['breadcrumbs'].append(breadcrumb_item)
    
    return ''

@register.filter
def breadcrumb_title(value):
    """
    Clean up breadcrumb titles.
    Usage: {{ "my-page-name"|breadcrumb_title }}
    """
    if not value:
        return ''
    
    # Replace dashes and underscores with spaces
    title = re.sub(r'[-_]', ' ', str(value))
    
    # Convert to title case
    title = title.title()
    
    # Handle common abbreviations
    replacements = {
        'Api': 'API',
        'Ui': 'UI',
        'Ux': 'UX',
        'Id': 'ID',
        'Url': 'URL',
        'Html': 'HTML',
        'Css': 'CSS',
        'Js': 'JavaScript',
        'Json': 'JSON',
        'Xml': 'XML',
        'Pdf': 'PDF'
    }
    
    for old, new in replacements.items():
        title = re.sub(r'\b' + old + r'\b', new, title)
    
    return title
