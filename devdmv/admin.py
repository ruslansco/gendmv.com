from django.contrib import admin
from .models import (
    User, IPAddress, Notification, Chat, Message,
    Template, TemplateImage, Category, Project, ProjectImage, UserSubscription
)

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'full_name', 'email', 'phone_number', 'is_email_verified', 'is_phone_verified', 'last_activity')
    search_fields = ('username', 'email', 'full_name', 'phone_number')
    readonly_fields = ('last_activity', 'last_seen', 'date_joined', 'last_login', 'is_superuser', 'is_staff')
    list_filter = ('is_email_verified', 'is_phone_verified', 'is_superuser', 'is_staff')
    filter_horizontal = ('groups', 'user_permissions')

@admin.register(IPAddress)
class IPAddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'city', 'state', 'country', 'created_date')
    search_fields = ('ip_address', 'city', 'state', 'country')
    list_filter = ('created_date',)

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'sender', 'notification_type', 'status', 'message', 'created_date')
    search_fields = ('user__username', 'sender', 'message')
    list_filter = ('notification_type', 'status', 'created_date')

@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('uuid', 'creator', 'is_group_chat', 'is_ai_mode_active', 'name')
    search_fields = ('uuid', 'creator__username', 'name')
    list_filter = ('is_group_chat', 'is_ai_mode_active')

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('chat', 'sender', 'created_date', 'is_read', 'status', 'is_edited')
    search_fields = ('chat__uuid', 'sender__username', 'content')
    list_filter = ('is_read', 'status', 'created_date')

class TemplateImageInline(admin.TabularInline):
    model = TemplateImage
    fields = ('image_path', 'caption', 'alt_text', 'is_featured')  # Add your fields
    extra = 1  # Number of empty image upload fields to display

@admin.register(Template)
class TemplateAdmin(admin.ModelAdmin):
    #inlines = [TemplateImageInline]
    filter_horizontal = ('additional_images',)  # Multi-select widget for additional_images
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

# Register TemplateImage model if not done already
admin.site.register(TemplateImage)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    filter_horizontal = ('recommended_templates',)  # Multi-select widget for additional_images
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        
    list_display = ('name', 'slug', 'description', 'use_case')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('project_name', 'owner', 'status', 'category', 'published_date', 'is_active')
    search_fields = ('project_name', 'owner__username', 'description')
    list_filter = ('status', 'is_active', 'published_date')

@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    list_display = ('project', 'caption', 'image_path')
    search_fields = ('project__project_name', 'caption')

@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'subscription_plan', 'price', 'subscription_start_date', 'subscription_end_date')
    search_fields = ('user__username', 'subscription_plan')
    list_filter = ('subscription_plan','subscription_start_date', 'subscription_end_date')

