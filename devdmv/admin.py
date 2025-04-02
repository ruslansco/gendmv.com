from django.contrib import admin
from .models import (
    User, IPAddress, Notification, Chat, Message, TemplateCategory, Template, TemplateImage, ProjectType, ProjectFeatureCategory,
    ProjectFeature, ProjectFeatureSelection, Project, ProjectImage, DomainPricing,
    ServerConfig, UserSubscription
)
from django.conf import settings
import os

# User Admin (unchanged)
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'full_name', 'email', 'phone_number', 'is_email_verified', 'is_phone_verified', 'last_activity')
    search_fields = ('username', 'email', 'full_name', 'phone_number')
    readonly_fields = ('last_activity', 'last_seen', 'date_joined', 'last_login', 'is_superuser', 'is_staff')
    list_filter = ('is_email_verified', 'is_phone_verified', 'is_superuser', 'is_staff')
    filter_horizontal = ('groups', 'user_permissions')

# IPAddress Admin (unchanged)
@admin.register(IPAddress)
class IPAddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'city', 'state', 'country', 'created_date')
    search_fields = ('ip_address', 'city', 'state', 'country')
    list_filter = ('created_date',)

# Notification Admin (unchanged)
@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'sender', 'notification_type', 'status', 'message', 'created_date')
    search_fields = ('user__username', 'sender', 'message')
    list_filter = ('notification_type', 'status', 'created_date')

# Chat Admin (unchanged)
@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('uuid', 'creator', 'is_group_chat', 'is_ai_mode_active', 'name')
    search_fields = ('uuid', 'creator__username', 'name')
    list_filter = ('is_group_chat', 'is_ai_mode_active')

# Message Admin (unchanged)
@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('chat', 'sender', 'created_date', 'is_read', 'status', 'is_edited')
    search_fields = ('chat__uuid', 'sender__username', 'content')
    list_filter = ('is_read', 'status', 'created_date')

# TemplateCategory Admin (unchanged)
@admin.register(TemplateCategory)
class TemplateCategoryAdmin(admin.ModelAdmin):
    filter_horizontal = ('recommended_templates',)
    list_display = ('name', 'slug', 'parent', 'is_active')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'slug', 'description', 'use_case')
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'use_case')}),
        ('Hierarchy', {'fields': ('parent',)}),
        ('Details', {'fields': ('featured_image', 'is_active', 'recommended_templates')}),
    )

# Template Admin (unchanged)
@admin.register(Template)
class TemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'uuid', 'web_platform', 'version', 'is_premium', 'is_active')
    list_filter = ('web_platform', 'is_premium', 'is_active', 'compatible_plans')
    search_fields = ('name', 'description', 'slug', 'tags__contains')
    fieldsets = (
        (None, {'fields': ('name', 'uuid', 'slug', 'description')}),
        ('Files', {'fields': ('template_file', 'featured_image', 'additional_images')}),
        ('Details', {'fields': ('web_platform', 'template_dependencies', 'version', 'tags', 'compatible_plans', 'compatible_project_types', 'is_premium', 'is_active')}),
    )
    filter_horizontal = ('additional_images', 'compatible_project_types')
    readonly_fields = ('uuid',)
    prepopulated_fields = {'slug': ('name',)}

# TemplateImage Admin (unchanged)
@admin.register(TemplateImage)
class TemplateImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'image_path', 'caption', 'order')
    search_fields = ('caption', 'alt_text')
    readonly_fields = ('file_size',)

# ProjectType Admin (unchanged)
@admin.register(ProjectType)
class ProjectTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'default_plan', 'category', 'order', 'is_active')
    list_filter = ('default_plan', 'category', 'is_active')
    search_fields = ('name', 'slug', 'description', 'use_case')
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'use_case', 'category')}),
        ('Details', {'fields': ('default_plan', 'order', 'icon', 'featured_image', 'is_active', 'compatible_pages')}),
        ('Recommendations', {'fields': ('recommended_templates', 'suggested_features')}),
    )
    filter_horizontal = ('recommended_templates', 'suggested_features')

# ProjectFeatureCategory Admin (Updated)
@admin.register(ProjectFeatureCategory)
class ProjectFeatureCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_premium', 'order')  # Added 'slug' and 'is_premium'
    search_fields = ('name', 'description', 'slug')  # Added 'slug'
    list_filter = ('is_premium',)  # Added filter for premium status
    prepopulated_fields = {'slug': ('name',)}  # Auto-generate slug
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'icon', 'order')}),  # Added 'slug' and 'icon'
        ('Status', {'fields': ('is_premium',)}),  # Added 'is_premium'
    )

# ProjectFeature Admin (Updated)
@admin.register(ProjectFeature)
class ProjectFeatureAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'category', 'price', 'pricing_type', 'tier_level', 'is_popular', 'availability', 'order', 'is_enabled', 'is_active', 'is_beta')  # Added 'slug', 'tier_level', 'is_popular'
    list_filter = ('pricing_type', 'tier_level', 'category', 'availability', 'is_enabled', 'is_active', 'is_beta', 'is_popular')  # Added 'tier_level', 'is_popular'
    search_fields = ('name', 'description', 'slug', 'uuid')  # Added 'slug'
    prepopulated_fields = {'slug': ('name',)}  # Auto-generate slug
    fieldsets = (
        (None, {'fields': ('name', 'uuid', 'slug', 'description')}),  # Added 'slug'
        ('Category', {'fields': ('category', 'icon')}),  # Added 'icon'
        ('Pricing', {'fields': ('price', 'pricing_type', 'stripe_price_id', 'tier_level')}),  # Added 'tier_level'
        ('Details', {'fields': ('availability', 'order', 'is_enabled', 'is_active', 'is_beta', 'is_popular', 'prerequisites', 'recommended_for')}),  # Renamed 'dependencies' to 'prerequisites', added 'is_popular'
    )
    filter_horizontal = ('prerequisites', 'recommended_for')  # Updated to 'prerequisites'
    readonly_fields = ('uuid',)

# ProjectImage Inline (unchanged)
class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ('image_path', 'caption')

# ServerConfig Inline (unchanged)
class ServerConfigInline(admin.StackedInline):
    model = ServerConfig
    extra = 0
    fields = ('location', 'ram', 'cpu', 'ssd', 'bandwidth', 'os')

# ProjectFeatureSelection Inline (unchanged)
class ProjectFeatureSelectionInline(admin.TabularInline):
    model = ProjectFeatureSelection
    extra = 1
    fields = ('feature', 'price_at_selection', 'pricing_type')
    autocomplete_fields = ('feature',)

# Project Admin (Updated)
@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('project_name', 'uuid', 'owner', 'status', 'project_type', 'template', 'published_date', 'is_active', 'completion_progress')  # Added 'completion_progress'
    list_filter = ('status', 'project_type', 'is_active', 'generation_status', 'payment_type')
    search_fields = ('project_name', 'description', 'owner__username', 'organization_name', 'uuid')
    inlines = [ProjectFeatureSelectionInline, ProjectImageInline, ServerConfigInline]
    fieldsets = (
        (None, {'fields': ('project_name', 'uuid', 'description', 'owner')}),
        ('Details', {'fields': ('status', 'project_type', 'template', 'platform', 'domain', 'pages', 'custom_features', 'published_date', 'is_active')}),
        ('Organization', {'fields': ('organization_type', 'organization_name', 'organization_industry', 'organization_address', 'organization_fulladdress', 'organization_email', 'organization_phone', 'organization_url')}),
        ('Payment', {'fields': ('subscription_plan', 'payment_transaction_id', 'payment_type', 'pricing_summary', 'feature_costs')}),  # Added 'feature_costs'
        ('Stats', {'fields': ('views', 'likes', 'share_count', 'featured_image')}),
        ('Generation', {'fields': ('generation_status', 'generated_files', 'staging_url', 'revision_history', 'customizations', 'completion_progress')}),  # Replaced 'output' with 'generated_files', added 'completion_progress'
    )
    readonly_fields = ('uuid', 'views', 'likes', 'share_count', 'completion_progress')  # Made 'completion_progress' readonly as it’s system-managed
    autocomplete_fields = ('owner', 'project_type', 'template', 'subscription_plan')

# ProjectImage Admin (unchanged)
@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'image_path', 'caption')
    list_filter = ('project',)
    search_fields = ('project__project_name', 'caption')

# ServerConfig Admin (unchanged)
@admin.register(ServerConfig)
class ServerConfigAdmin(admin.ModelAdmin):
    list_display = ('project', 'location', 'ram', 'cpu', 'ssd')
    list_filter = ('location',)
    search_fields = ('project__project_name',)
    fieldsets = (
        (None, {'fields': ('project',)}),
        ('Configuration', {'fields': ('location', 'ram', 'cpu', 'ssd', 'bandwidth', 'os')}),
    )
    autocomplete_fields = ('project',)

# UserSubscription Admin (Updated)
@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'subscription_plan', 'payment_status', 'base_price', 'total_price', 'billing_cycle', 'subscription_start_date', 'renewal_date', 'is_active')  # Added 'renewal_date'
    list_filter = ('subscription_plan', 'payment_status', 'billing_cycle', 'is_active')
    search_fields = ('user__username', 'stripe_subscription_id', 'discount_code')
    fieldsets = (
        (None, {'fields': ('user', 'subscription_plan')}),
        ('Pricing', {'fields': ('base_price', 'total_price', 'features', 'custom_features', 'billing_cycle', 'trial_period_days', 'discount_code')}),  # Added 'custom_features'
        ('Subscription Details', {'fields': ('stripe_subscription_id', 'payment_status', 'subscription_start_date', 'subscription_end_date', 'renewal_date', 'is_active')}),  # Added 'renewal_date'
    )
    readonly_fields = ('total_price', 'renewal_date')  # Made 'renewal_date' readonly as it’s calculated
    autocomplete_fields = ('user',)

# ProjectFeatureSelection Admin (unchanged)
@admin.register(ProjectFeatureSelection)
class ProjectFeatureSelectionAdmin(admin.ModelAdmin):
    list_display = ('project', 'feature', 'price_at_selection', 'pricing_type')
    list_filter = ('pricing_type',)
    search_fields = ('project__project_name', 'feature__name')
    autocomplete_fields = ('project', 'feature')

# DomainPricing Admin (unchanged)
@admin.register(DomainPricing)
class DomainPricingAdmin(admin.ModelAdmin):
    list_display = ('tld', 'registration_price', 'renewal_price', 'transfer_price', 'special_type', 'is_recent', 'has_discount')
    list_filter = ('special_type',)
    search_fields = ('tld',)
    fieldsets = (
        (None, {'fields': ('tld', 'special_type')}),
        ('Pricing', {'fields': ('registration_price', 'renewal_price', 'transfer_price', 'coupons')}),
    )