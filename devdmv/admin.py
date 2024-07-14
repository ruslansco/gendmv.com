from django.contrib import admin
from .models import User

# Optional: Create a custom admin interface for the User model
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'full_name', 'is_email_verified', 'is_phone_verified')
    search_fields = ('username', 'email', 'full_name')
    readonly_fields = ('uuid', 'created_date', 'updated_date')

# Register the User model with the custom admin interface
admin.site.register(User, UserAdmin)
admin.autodiscover()