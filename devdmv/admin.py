from django.contrib import admin
from .models import (
    User, IPAddress, Notification, Chat, Message, TemplateCategory, Template, TemplateImage, ProjectType, ProjectFeatureCategory,
    ProjectFeature, ProjectFeatureSelection, Project, ProjectImage, DomainPricing,
    ServerConfig, UserSubscription
)

# --- User & Auth Related Admin ---
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'full_name', 'email', 'phone_number', 'is_email_verified', 'is_phone_verified', 'last_activity')
    search_fields = ('username', 'email', 'full_name', 'phone_number')
    readonly_fields = ('last_activity', 'last_seen', 'date_joined', 'last_login', 'uuid')
    list_filter = ('is_email_verified', 'is_phone_verified', 'is_superuser', 'is_staff', 'is_active')
    filter_horizontal = ('groups', 'user_permissions')
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('full_name', 'email', 'phone_number', 'profile_picture', 'date_of_birth')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Contact & Location', {'fields': ('preferred_contact_method', 'city', 'state', 'country', 'zipcode', 'website')}),
        ('Verification', {'fields': ('is_email_verified', 'is_phone_verified')}),
        ('Professional', {'fields': ('job', 'job_occupation', 'other_job', 'other_job_occupation', 'work_place')}),
        ('Social Links', {'fields': ('linkedin_url', 'twitter_url', 'facebook_url', 'github_url', 'telegram_url', 'bio')}),
        ('Advanced Settings', {'fields': ('timezone', 'language_preference', 'marketing_consent', 'referral_code_used')}),
        ('Important dates', {'fields': ('last_login', 'date_joined', 'last_activity', 'last_seen', 'uuid')}),
    )

@admin.register(IPAddress)
class IPAddressAdmin(admin.ModelAdmin):
    list_display = ('user', 'ip_address', 'city', 'state_short', 'country_short', 'created_date')
    search_fields = ('ip_address', 'city', 'state', 'country')
    list_filter = ('country_short', 'state_short', 'created_date')
    autocomplete_fields = ('user',)

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'sender', 'notification_type', 'status', 'message', 'created_date', 'link')
    search_fields = ('user__username', 'sender', 'message')
    list_filter = ('notification_type', 'status', 'created_date')
    readonly_fields = ('uuid',)
    autocomplete_fields = ('user',)

@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('uuid', 'creator', 'is_group_chat', 'is_ai_mode_active', 'name', 'created_date')
    search_fields = ('uuid', 'creator__username', 'name')
    list_filter = ('is_group_chat', 'is_ai_mode_active', 'created_date')
    filter_horizontal = ('participants',)
    readonly_fields = ('uuid',)
    autocomplete_fields = ('creator',)

@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('chat', 'sender', 'created_date', 'is_read', 'status', 'is_edited', 'reply_to')
    search_fields = ('chat__uuid', 'sender__username', 'content')
    list_filter = ('is_read', 'status', 'created_date')
    readonly_fields = ('is_edited',)
    autocomplete_fields = ('chat', 'sender', 'reply_to')

# --- Project & Template Related Admin ---
@admin.register(TemplateCategory)
class TemplateCategoryAdmin(admin.ModelAdmin):
    filter_horizontal = ('recommended_templates',)
    # This list_display should be correct if 'order' and 'complexity' exist on the model
    list_display = ('name', 'slug', 'parent', 'is_active', 'complexity', 'order')
    list_filter = ('is_active', 'parent', 'complexity')
    search_fields = ('name', 'slug', 'description', 'use_case', 'keywords')
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'use_case', 'icon', 'order')}),
        ('Hierarchy', {'fields': ('parent',)}),
        ('Details', {'fields': ('featured_image', 'is_active', 'recommended_templates')}),
        ('Metadata', {'fields': ('keywords', 'complexity', 'target_audience', 'version')}),
    )
    autocomplete_fields = ('recommended_templates',)

@admin.register(Template)
class TemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'uuid', 'web_platform', 'version', 'is_premium', 'is_active', 'preview_mode')
    list_filter = ('web_platform', 'is_premium', 'is_active', 'preview_mode', 'compatible_plans')
    search_fields = ('name', 'description', 'slug', 'tags')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('uuid',)
    filter_horizontal = ('additional_images', 'compatible_project_types')
    fieldsets = (
        (None, {'fields': ('name', 'uuid', 'slug', 'description')}),
        ('Files & Images', {'fields': ('template_file', 'featured_image', 'additional_images')}),
        ('Details', {'fields': ('web_platform', 'template_dependencies', 'version', 'tags', 'compatible_plans', 'compatible_project_types', 'is_premium', 'is_active', 'demo_url', 'preview_mode')}),
    )
    autocomplete_fields = ('compatible_project_types',)

@admin.register(TemplateImage)
class TemplateImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'image_path', 'caption', 'order', 'file_size')
    search_fields = ('caption', 'alt_text')
    readonly_fields = ('file_size',)

@admin.register(ProjectType)
class ProjectTypeAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'default_plan', 'category', 'order', 'is_active', 'complexity')
    list_filter = ('default_plan', 'category', 'is_active', 'complexity')
    search_fields = ('name', 'slug', 'description', 'use_case', 'keywords')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('recommended_templates', 'suggested_features')
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'use_case', 'category', 'order', 'icon', 'featured_image')}),
        ('Plan & Features', {'fields': ('default_plan', 'default_features', 'is_premium')}),
        ('Recommendations', {'fields': ('recommended_templates', 'suggested_features')}),
        ('Compatibility & Metadata', {'fields': ('compatible_pages', 'estimated_setup_time', 'target_audience', 'complexity', 'keywords', 'version', 'is_active')}),
    )
    autocomplete_fields = ('recommended_templates', 'suggested_features',)

@admin.register(ProjectFeatureCategory)
class ProjectFeatureCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'order', 'is_premium')
    search_fields = ('name', 'description', 'slug')
    list_filter = ('is_premium',)
    prepopulated_fields = {'slug': ('name',)}
    fieldsets = (
        (None, {'fields': ('name', 'slug', 'description', 'icon', 'order')}),
        ('Status', {'fields': ('is_premium',)}),
    )

@admin.register(ProjectFeature)
class ProjectFeatureAdmin(admin.ModelAdmin):
    # This list_display should be correct if 'is_popular' and 'order' exist on the model
    list_display = (
        'name',
        'slug',
        'category',
        'price',
        'pricing_type',
        'tier_level',
        'is_popular',
        'is_active',
        'is_beta',
        'order',
    )
    # This list_filter should be correct if 'is_popular' exists as a field
    list_filter = (
        'pricing_type',
        'tier_level',
        'category',
        'is_active',
        'is_beta',
        'is_popular',
    )
    search_fields = ('name', 'description', 'slug', 'uuid')
    prepopulated_fields = {'slug': ('name',)}
    # This ordering should be correct if 'category.order' and 'order' exist
    ordering = ('category__order', 'order',)

    fieldsets = (
        (None, {
            'fields': ('name', 'uuid', 'slug', 'description'),
        }),
        ('Category & Icon', {
            'fields': ('category', 'icon'),
        }),
        ('Pricing & Status', {
            'fields': ('price', 'pricing_type', 'stripe_price_id', 'tier_level', 'is_active', 'is_beta', 'is_popular'),
        }),
        ('Relationships & Order', {
            'fields': ('prerequisites', 'recommended_for', 'order'),
            'classes': ('collapse',),
        }),
    )
    filter_horizontal = ('prerequisites', 'recommended_for')
    readonly_fields = ('uuid',)
    autocomplete_fields = ('category', 'prerequisites', 'recommended_for')

class ProjectFeatureSelectionInline(admin.TabularInline):
    model = ProjectFeatureSelection
    extra = 1
    fields = ('feature', 'price_at_selection', 'pricing_type')
    autocomplete_fields = ('feature',)

class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    extra = 1
    fields = ('image_path', 'caption')

class ServerConfigInline(admin.StackedInline):
    model = ServerConfig
    extra = 0
    fields = ('location', 'ram', 'cpu', 'ssd', 'bandwidth', 'os')


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = (
        'project_name',
        'uuid',
        'owner',
        'status',
        'lead_status',
        'project_type',
        'organization_type',
        'estimated_budget',
        'estimated_timeline',
        'published_date',
        'is_active',
        'completion_progress',
    )
    list_filter = (
        'status',
        'lead_status',
        'project_type',
        'organization_type',
        'is_active',
        'generation_status',
        'payment_type',
        'estimated_timeline',
        'estimated_budget',
        'how_heard_about_us',
    )
    search_fields = (
        'project_name',
        'description',
        'owner__username',
        'organization_name',
        'contact_email',
        'uuid',
        'subdomain'
    )
    inlines = [ProjectFeatureSelectionInline, ProjectImageInline, ServerConfigInline]
    fieldsets = (
        (None, {'fields': ('project_name', 'uuid', 'description', 'owner')}),
        ('Project Details', {'fields': (
            'status', 'lead_status', 'project_type', 'template', 'platform',
            'domain', 'subdomain',
            'pages', 'custom_features', 'published_date', 'is_active'
        )}),
        ('Organizational Info', {'fields': (
            'organization_type', 'organization_name', 'organization_industry',
            'organization_address', 'organization_fulladdress', 'organization_url'
        )}),
        ('Key Contact', {'fields': (
            'contact_email', 'contact_phone'
        )}),
        ('Inquiry Details', {'fields': (
            'estimated_timeline', 'estimated_budget', 'how_heard_about_us', 'source_ip', 'target_launch_date'
        )}),
        ('Internal Management', {'fields': (
            'project_manager',
            'current_step', 'total_steps', 'completed_steps'
        )}),
        ('Financial', {'fields': (
            'subscription_plan', 'payment_transaction_id', 'payment_type', 'pricing_summary'
        )}),
        ('Assets & Media', {'fields': ('featured_image', 'views', 'likes', 'share_count')}),
        ('Generation & Deployment', {'fields': (
            'generation_status', 'completion_progress', 'generated_files', 'output',
            'customizations', 'preview_url', 'staging_url', 'revision_history'
        )}),
    )
    readonly_fields = (
        'uuid', 'views', 'likes', 'share_count', 'completion_progress',
        'generated_files', 'output', 'subdomain', 'pricing_summary',
        'current_step', 'total_steps', 'completed_steps'
    )
    autocomplete_fields = ('owner', 'project_type', 'template', 'subscription_plan', 'project_manager')

@admin.register(ProjectImage)
class ProjectImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'image_path', 'caption')
    list_filter = ('project',)
    search_fields = ('project__project_name', 'caption')
    autocomplete_fields = ('project',)

@admin.register(ServerConfig)
class ServerConfigAdmin(admin.ModelAdmin):
    list_display = ('project', 'location', 'ram', 'cpu', 'ssd')
    list_filter = ('location',)
    search_fields = ('project__project_name',)
    autocomplete_fields = ('project',)
    fieldsets = (
        (None, {'fields': ('project',)}),
        ('Configuration', {'fields': ('location', 'ram', 'cpu', 'ssd', 'bandwidth', 'os')}),
    )

@admin.register(UserSubscription)
class UserSubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'subscription_plan', 'payment_status', 'base_price', 'total_price', 'billing_cycle', 'subscription_start_date', 'renewal_date', 'is_active')
    list_filter = ('subscription_plan', 'payment_status', 'billing_cycle', 'is_active')
    search_fields = ('user__username', 'stripe_subscription_id', 'discount_code')
    readonly_fields = ('total_price', 'renewal_date', 'subscription_start_date', 'subscription_end_date')
    autocomplete_fields = ('user',)
    fieldsets = (
        (None, {'fields': ('user', 'subscription_plan')}),
        ('Pricing', {'fields': ('base_price', 'total_price', 'features_and_upgrades', 'billing_cycle', 'trial_period_days', 'discount_code')}),
        ('Subscription Details', {'fields': ('stripe_subscription_id', 'payment_status', 'subscription_start_date', 'subscription_end_date', 'renewal_date', 'is_active')}),
    )

@admin.register(ProjectFeatureSelection)
class ProjectFeatureSelectionAdmin(admin.ModelAdmin):
    list_display = ('project', 'feature', 'price_at_selection', 'pricing_type')
    list_filter = ('pricing_type',)
    search_fields = ('project__project_name', 'feature__name')
    autocomplete_fields = ('project', 'feature')

@admin.register(DomainPricing)
class DomainPricingAdmin(admin.ModelAdmin):
    list_display = ('tld', 'registration_price', 'renewal_price', 'transfer_price', 'special_type', 'is_recent', 'has_discount')
    list_filter = ('special_type',)
    search_fields = ('tld',)
    fieldsets = (
        (None, {'fields': ('tld', 'special_type')}),
        ('Pricing', {'fields': ('registration_price', 'renewal_price', 'transfer_price', 'coupons')}),
    )