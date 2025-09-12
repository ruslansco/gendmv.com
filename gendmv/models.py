from django.db import models
from django.contrib.auth.models import Group
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.utils.text import slugify
import uuid
import os
from datetime import datetime, timedelta
from decimal import Decimal
#import pytz # Added for timezone field

# Ensure these choices are robust and imported correctly from your choices.py
from .choices import (
    COUNTRY_CHOICES, STATE_CHOICES, OCCUPATION_CHOICES, JOB_CHOICES,
    MESSAGE_STATUS_CHOICES, PROJECT_STATUS_CHOICES, ORG_TYPE_CHOICES,
    PROJECT_GOAL_CHOICES, NOTIFICATION_STATUS_CHOICES, WEB_PLATFORM_CHOICES, 
    PREFERRED_CONTACT_CHOICES, LEAD_STATUS_CHOICES, ESTIMATED_TIMELINE_CHOICES,
    ESTIMATED_BUDGET_CHOICES, HOW_HEARD_ABOUT_US_CHOICES, INDUSTRY_CHOICES
)


# Custom Managers for common queries
class NotificationManager(models.Manager):
    def unread_for_user(self, user):
        """Get unread notifications for a user"""
        return self.filter(user=user, status='new')
    
    def high_priority(self):
        """Get high priority notifications"""
        return self.filter(notification_type__in=['security', 'payment'])
    
    def cleanup_old_read(self, days=30):
        """Clean up old read notifications"""
        cutoff = timezone.now() - timedelta(days=days)
        return self.filter(status='read', created_date__lt=cutoff).delete()
    
    def by_type(self, notification_type):
        """Get notifications by type"""
        return self.filter(notification_type=notification_type)
    
    def for_user_dashboard(self, user, limit=5):
        """Get recent notifications for user dashboard"""
        return self.filter(user=user).exclude(status='archived').order_by('-created_date')[:limit]
    
    def get_system_stats(self):
        """Get system-wide notification statistics"""
        from django.db.models import Count, Q
        
        stats = self.aggregate(
            total=Count('id'),
            unread=Count('id', filter=Q(status='new')),
            high_priority=Count('id', filter=Q(notification_type__in=['security', 'payment'])),
            today=Count('id', filter=Q(created_date__date=timezone.now().date()))
        )
        
        return stats


class ProjectManager(models.Manager):
    def active_for_user(self, user):
        """Get active projects for a user"""
        return self.filter(owner=user, status__in=['draft', 'active', 'under_review'])
    
    def completed_for_user(self, user):
        """Get completed projects for a user"""
        return self.filter(owner=user, status__in=['completed', 'published'])
    
    def by_status(self, status):
        """Get projects by status"""
        return self.filter(status=status)
    
    def needs_attention(self):
        """Get projects that need attention"""
        return self.filter(status__in=['revision_needed', 'under_review'])


class EmailManager(models.Manager):
    def pending_send(self):
        """Get emails pending to be sent"""
        return self.filter(status='scheduled', scheduled_at__lte=timezone.now())
    
    def failed_retryable(self, max_retries=3):
        """Get failed emails that can be retried"""
        return self.filter(status='failed', retry_count__lt=max_retries)
    
    def by_campaign_type(self, email_type):
        """Get emails by campaign type"""
        return self.filter(email_type=email_type)
    
    def engagement_stats(self, days=30):
        """Get engagement statistics"""
        from datetime import timedelta
        since = timezone.now() - timedelta(days=days)
        
        queryset = self.filter(sent_at__gte=since)
        total = queryset.count()
        
        if total == 0:
            return {'total': 0, 'delivered': 0, 'opened': 0, 'clicked': 0}
        
        return {
            'total': total,
            'delivered': queryset.filter(status__in=['delivered', 'opened', 'clicked']).count(),
            'opened': queryset.exclude(opened_at__isnull=True).count(),
            'clicked': queryset.exclude(clicked_at__isnull=True).count()
        }


class UserManager(BaseUserManager):
    def get_by_natural_key(self, username):
        """Required method for Django authentication"""
        return self.get(**{self.model.USERNAME_FIELD: username})
    
    def create_user(self, email, password=None, **extra_fields):
        """Create and return a regular user with an email and password."""
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        
        # Set username to email if not provided in extra_fields
        if 'username' not in extra_fields:
            extra_fields['username'] = email
        
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """Create and return a superuser with an email and password."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)
    
    def active_subscribers(self):
        """Get users with active subscriptions"""
        return self.filter(
            subscriptions__is_active=True,
            subscriptions__subscription_end_date__gt=timezone.now()
        ).distinct()
    
    def trial_ending_soon(self, days=3):
        """Get users whose trials are ending soon"""
        from datetime import timedelta
        cutoff = timezone.now() + timedelta(days=days)
        return self.filter(
            subscriptions__is_trial=True,
            subscriptions__subscription_end_date__lte=cutoff
        ).distinct()
    
    def by_signup_date(self, days):
        """Get users who signed up in the last N days"""
        from datetime import timedelta
        since = timezone.now() - timedelta(days=days)
        return self.filter(date_joined__gte=since)

# Email-related choices
EMAIL_STATUS_CHOICES = [
    ('draft', 'Draft'),
    ('scheduled', 'Scheduled'),
    ('sent', 'Sent'),
    ('delivered', 'Delivered'),
    ('opened', 'Opened'),
    ('clicked', 'Clicked'),
    ('bounced', 'Bounced'),
    ('failed', 'Failed'),
    ('unsubscribed', 'Unsubscribed'),
]

EMAIL_TYPE_CHOICES = [
    ('welcome', 'Welcome Email'),
    ('email_verification', 'Email Verification'),
    ('password_reset', 'Password Reset'),
    ('project_notification', 'Project Notification'),
    ('project_created', 'Project Created'),
    ('project_submitted', 'Project Submitted'),
    ('project_completed', 'Project Completed'),
    ('contact_response', 'Contact Response'),
    ('newsletter', 'Newsletter'),
    ('security_alert', 'Security Alert'),
    ('subscription_notification', 'Subscription Notification'),
    ('payment_confirmation', 'Payment Confirmation'),
    ('custom', 'Custom Email'),
]

EMAIL_PRIORITY_CHOICES = [
    ('low', 'Low'),
    ('normal', 'Normal'),
    ('high', 'High'),
    ('urgent', 'Urgent'),
]

# Support Ticket choices
SUPPORT_TICKET_STATUS_CHOICES = [
    ('open', 'Open'),
    ('in_progress', 'In Progress'),
    ('waiting_response', 'Waiting for Response'),
    ('resolved', 'Resolved'),
    ('closed', 'Closed'),
]

SUPPORT_TICKET_PRIORITY_CHOICES = [
    ('low', 'Low'),
    ('medium', 'Medium'),
    ('high', 'High'),
]

SUPPORT_TICKET_CATEGORY_CHOICES = [
    ('technical', 'Technical Support'),
    ('billing', 'Billing & Payments'),
    ('general', 'General Questions'),
    ('feature', 'Feature Request'),
    ('bug', 'Bug Report'),
]

from .utils import compress_image # Assuming this utility is correctly implemented


# --- Upload Path Functions ---
def get_profile_image_upload_path(instance, filename):
    now = timezone.now()
    return f'user_images/{instance.username}/{now.year}/{now.month:02d}/{filename}'

def get_project_image_upload_path(instance, filename):
    return f'project_images/{instance.uuid}/{filename}' # Use project UUID for uniqueness

def get_category_image_upload_path(instance, filename):
    return f'category_images/{instance.slug}/{filename}'

def get_template_featured_image_upload_path(instance, filename):
    # Changed to use instance.slug for unique paths per template
    return f'template_featured_images/{instance.slug}/{filename}'

def get_template_image_upload_path(instance, filename):
    now = timezone.now()
    return f'template_images/{now.year}/{now.month:02d}/{filename}'

def get_template_file_upload_path(instance, filename):
    now = timezone.now()
    return f'template_files/{now.year}/{now.month:02d}/{filename}'

# --- Abstract Base Model ---
class TimestampAbstract(models.Model):
    created_date = models.DateTimeField(auto_now_add=True, help_text="Date and time when the record was created.")
    updated_date = models.DateTimeField(auto_now=True, help_text="Date and time when the record was last updated.")

    class Meta:
        abstract = True


# --- User & Authentication Models ---
class User(AbstractUser, TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the user.")
    full_name = models.CharField(max_length=255, blank=True, help_text="User's full name.")
    phone_number = models.CharField(max_length=17, blank=True, null=True, help_text="User's phone number.")
    
    profile_picture = models.ImageField(upload_to=get_profile_image_upload_path, blank=True, default='default_images/face_images/default-user-image.png', help_text="User's profile picture.")
    date_of_birth = models.DateField(blank=True, null=True, help_text="User's date of birth.")
    
    city = models.CharField(max_length=255, blank=True, null=True, help_text="User's city of residence.")
    state = models.CharField(max_length=2, choices=STATE_CHOICES, blank=True, null=True, help_text="User's state of residence.")
    country = models.CharField(max_length=2, choices=COUNTRY_CHOICES, blank=True, null=True, help_text="User's country of residence.")
    zipcode = models.CharField(max_length=10, blank=True, null=True, help_text="User's ZIP code.")
    
    website = models.URLField(blank=True, null=True, help_text="User's personal website URL.")
    # Added choices for preferred_contact_method
    preferred_contact_method = models.CharField(
        max_length=20,
        choices=PREFERRED_CONTACT_CHOICES, # Define these choices in choices.py
        blank=True,
        help_text="User's preferred method of contact (e.g., Email, Phone, Chat)."
    )
    
    is_email_verified = models.BooleanField(default=False, help_text="Indicates if the user's email has been verified.")
    is_phone_verified = models.BooleanField(default=False, help_text="Indicates if the user's phone number has been verified.")
    
    job = models.CharField(max_length=255, choices=JOB_CHOICES, blank=True, null=True, help_text="User's job title.")
    job_occupation = models.CharField(max_length=255, choices=OCCUPATION_CHOICES, blank=True, null=True, help_text="User's occupation.")
    other_job = models.CharField(max_length=255, blank=True, null=True, help_text="User's job title if not in predefined choices.")
    other_job_occupation = models.CharField(max_length=255, blank=True, null=True, help_text="User's occupation if not in predefined choices.")
    work_place = models.CharField(max_length=255, blank=True, null=True, help_text="User's place of work.")
    
    linkedin_url = models.URLField(blank=True, null=True, help_text="User's LinkedIn profile URL.")
    twitter_url = models.URLField(blank=True, null=True, help_text="User's Twitter profile URL.")
    facebook_url = models.URLField(blank=True, null=True, help_text="User's Facebook profile URL.")
    github_url = models.URLField(blank=True, null=True, help_text="User's GitHub profile URL.")
    telegram_url = models.CharField(max_length=255, blank=True, null=True, help_text="User's Telegram profile URL.")
    bio = models.TextField(blank=True, null=True, help_text="User's biography.")
    
    last_activity = models.DateTimeField(default=timezone.now, help_text="Date and time of the user's last activity.")
    last_seen = models.DateTimeField(blank=True, null=True, help_text="Date and time when the user was last seen online.")

    # New fields
    #timezone = models.CharField(max_length=50, blank=True, null=True, choices=[(tz, tz) for tz in pytz.common_timezones], help_text="User's preferred timezone.")
    language_preference = models.CharField(max_length=10, default='en-us', help_text="User's preferred language (e.g., 'en-us', 'es').")
    marketing_consent = models.BooleanField(default=False, help_text="User consents to receive marketing communications.")
    referral_code_used = models.CharField(max_length=50, blank=True, null=True, help_text="Referral code used during sign-up, if any.")

    # Custom manager
    objects = UserManager()

    def __str__(self):
        return self.username
    
    class Meta:
        db_table = 'auth_user'
        managed = True
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def get_group_name(self):
        groups = self.groups.all()
        return groups.first().name if groups.exists() else 'No group'

    def has_group(self, group_name):
        return self.groups.filter(name=group_name).exists()

    def update_activity(self):
        self.last_activity = timezone.now()
        self.save(update_fields=['last_activity'])

    def address(self):
        parts = [self.city, self.state, self.zipcode, self.country]
        return ", ".join(part for part in parts if part)

    def has_active_subscription(self):
        """Check if the user has an active subscription."""
        return self.subscriptions.filter(is_active=True, subscription_end_date__gt=timezone.now()).exists()

    def get_subscription_plan(self):
        """Get the current active subscription plan or None if none exists."""
        active_sub = self.subscriptions.filter(is_active=True, subscription_end_date__gt=timezone.now()).first()
        return active_sub.subscription_plan if active_sub else None
    
    def create_notification(self, notification_type, title, message, link=None, sender=None):
        """Create a notification for this user"""
        return self.notifications.create(
            notification_type=notification_type,
            title=title,
            sender=sender or 'GenDMV System',
            message=message,
            link=link
        )
    
    def get_unread_notifications_count(self):
        """Get count of unread notifications"""
        return self.notifications.filter(status='new').count()
    
    def mark_all_notifications_read(self):
        """Mark all notifications as read"""
        return self.notifications.filter(status='new').update(status='read')
    
    def get_recent_activity(self, days=7):
        """Get recent user activity within specified days"""
        from datetime import timedelta
        since = timezone.now() - timedelta(days=days)
        return self.activities.filter(created_date__gte=since).order_by('-created_date')
    
    def get_subscription_status(self):
        """Get detailed subscription status"""
        subscription = self.get_subscription_plan()
        if not subscription:
            return {
                'status': 'free',
                'plan': 'Free',
                'expires_at': None,
                'days_remaining': None,
                'is_trial': False
            }
        
        days_remaining = (subscription.subscription_end_date - timezone.now()).days
        return {
            'status': 'active' if subscription.is_active else 'expired',
            'plan': subscription.subscription_plan,
            'expires_at': subscription.subscription_end_date,
            'days_remaining': max(0, days_remaining),
            'is_trial': subscription.is_trial if hasattr(subscription, 'is_trial') else False
        }
    
    def get_project_stats(self):
        """Get user's project statistics"""
        projects = self.user_projects.all()
        return {
            'total': projects.count(),
            'draft': projects.filter(status='draft').count(),
            'active': projects.filter(status='active').count(),
            'completed': projects.filter(status='completed').count(),
            'published': projects.filter(status='published').count(),
        }
    
    def can_create_project(self):
        """Check if user can create a new project based on their plan"""
        subscription_status = self.get_subscription_status()
        current_projects = self.user_projects.filter(status__in=['draft', 'active', 'completed']).count()
        
        # Define project limits per plan
        limits = {
            'free': 1,
            'Starter': 1,
            'Pro': 5,
            'E-Commerce': 25
        }
        
        plan = subscription_status['plan']
        limit = limits.get(plan, 1)
        return current_projects < limit
    
    def get_available_features(self):
        """Get features available to user based on their subscription"""
        subscription_status = self.get_subscription_status()
        plan = subscription_status['plan']
        
        # Define feature access per plan
        if plan in ['free', 'Free']:
            return ['basic-contact-form', 'responsive-design']
        elif plan == 'Starter':
            return ['basic-contact-form', 'responsive-design', 'ssl-certificate', 'seo-basics']
        elif plan == 'Pro':
            # Add Pro features
            return ['basic-contact-form', 'responsive-design', 'ssl-certificate', 'seo-basics', 
                   'advanced-analytics', 'custom-domain', 'priority-support']
        elif plan == 'E-Commerce':
            # Add all features
            return ['all-features']  # Simplified - you'd list all actual features
        
        return []
    
    def is_online(self, minutes=15):
        """Check if user has been active recently"""
        if not self.last_activity:
            return False
        from datetime import timedelta
        threshold = timezone.now() - timedelta(minutes=minutes)
        return self.last_activity > threshold
    
    @property
    def display_name(self):
        """Get user's display name with fallbacks"""
        return self.full_name or self.get_full_name() or self.username
    
    @property
    def initials(self):
        """Get user's initials for avatar display"""
        if self.full_name:
            parts = self.full_name.split()
            return ''.join([part[0].upper() for part in parts[:2]])
        return self.username[0].upper() if self.username else 'U'
    
    @classmethod
    def get_engagement_stats(cls, days=30):
        """Get user engagement statistics"""
        from datetime import timedelta
        since = timezone.now() - timedelta(days=days)
        
        total_users = cls.objects.count()
        active_users = cls.objects.filter(last_login__gte=since).count()
        new_users = cls.objects.filter(date_joined__gte=since).count()
        verified_users = cls.objects.filter(is_email_verified=True).count()
        
        return {
            'total_users': total_users,
            'active_users': active_users,
            'new_users': new_users,
            'verified_users': verified_users,
            'engagement_rate': (active_users / total_users * 100) if total_users > 0 else 0,
            'verification_rate': (verified_users / total_users * 100) if total_users > 0 else 0
        }
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        # Uncomment and ensure compress_image is working as expected
        # if self.profile_picture and self.profile_picture.name != 'default_images/face_images/default-user-image.png':
        #     self.profile_picture = compress_image(self.profile_picture)
        super().save(*args, **kwargs)
        
        # Recommendation: Consider moving notification and UserActivity creation to Django signals
        # (e.g., post_save for User) to decouple them from the model's save method.
        if is_new and not self.groups.exists():
            free_group, created = Group.objects.get_or_create(name='free')
            self.groups.add(free_group)
            notification_message = (
                f"Welcome to GenDMV, {self.username}! Your account with email {self.email} has been created. "
            )
            Notification.objects.create(
                user=self,
                message=notification_message,
                notification_type='system',
                sender='GenDMV.com',
                #link="/projects/new/"
            )
        
        
class IPAddress(TimestampAbstract):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ip_addresses', help_text="User associated with this IP address.")
    ip_address = models.GenericIPAddressField(help_text="IP address of the user.")
    continent = models.CharField(max_length=1000, blank=True, null=True, help_text="Continent of the IP address.")
    country = models.CharField(max_length=1000, blank=True, null=True, help_text="Country of the IP address.")
    country_short = models.CharField(max_length=50, blank=True, null=True, help_text="Short country code of the IP address.")
    state = models.CharField(max_length=1000, blank=True, null=True, help_text="State of the IP address.")
    state_short = models.CharField(max_length=50, blank=True, null=True, help_text="Short state code of the IP address.")
    city = models.CharField(max_length=1000, blank=True, null=True, help_text="City of the IP address.")
    zipcode = models.CharField(max_length=1000, blank=True, null=True, help_text="ZIP code of the IP address.")
    network = models.CharField(max_length=1000, blank=True, null=True, help_text="Network of the IP address.")
    latitude = models.FloatField(blank=True, null=True, help_text="Latitude of the IP address.")
    longitude = models.FloatField(blank=True, null=True, help_text="Longitude of the IP address.")

    def __str__(self):
        return self.ip_address
    
    @property
    def location_display(self):
        """Get formatted location string"""
        parts = []
        if self.city:
            parts.append(self.city)
        if self.state_short:
            parts.append(self.state_short)
        if self.country_short:
            parts.append(self.country_short)
        return ', '.join(parts) or 'Unknown Location'
    
    @property
    def is_suspicious(self):
        """Check if this IP might be suspicious based on activity patterns"""
        # Simple heuristic - you can expand this
        recent_logins = self.user.ip_addresses.filter(
            created_date__gte=timezone.now() - timedelta(hours=24)
        ).count()
        return recent_logins > 5  # More than 5 different IPs in 24 hours
    
    def get_distance_from(self, other_ip):
        """Calculate distance between two IP locations in km"""
        if not all([self.latitude, self.longitude, other_ip.latitude, other_ip.longitude]):
            return None
        
        from math import radians, sin, cos, sqrt, atan2
        
        # Haversine formula
        R = 6371  # Earth's radius in km
        
        lat1, lon1 = radians(self.latitude), radians(self.longitude)
        lat2, lon2 = radians(other_ip.latitude), radians(other_ip.longitude)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c

    class Meta:
        db_table = 'auth_iprecord'
        managed = True
        verbose_name = 'IP Address'
        verbose_name_plural = 'IP Addresses'

class UserActivity(TimestampAbstract):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='activities', help_text="User associated with this activity.")
    performed_action = models.CharField(max_length=255, help_text="Action performed by the user.")
    performed_action_details = models.TextField(null=True, blank=True, help_text="Additional details about the action performed.")
    performed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='activities_performed', help_text="User who performed the action (if different from the associated user).")
    
    def __str__(self):
        return f"{self.user} - {self.performed_action} - {self.created_date}"
    
    class Meta:
        db_table = 'auth_user_activity'
        managed = True
        verbose_name = 'User Activity'
        verbose_name_plural = 'User Activities'

class UserActivityLog(TimestampAbstract):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='activity_logs', help_text="User associated with this activity log.")
    session_id = models.CharField(max_length=100, null=True, blank=True, help_text="Session ID for the user activity.")
    path = models.CharField(max_length=255, help_text="Path of the page accessed.")
    method = models.CharField(max_length=10, help_text="HTTP method used for the request.")
    next_page_time = models.DateTimeField(null=True, blank=True, help_text="Time when the user navigated to the next page.")
    time_spent = models.DurationField(null=True, blank=True, help_text="Time spent on the page.")
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="IP address of the user for this activity.")
    ip_info = models.ForeignKey(IPAddress, on_delete=models.SET_NULL, null=True, blank=True, related_name='user_activity_logs', help_text="Detailed IP information for this activity.")
    user_agent = models.TextField(null=True, blank=True, help_text="User agent string of the browser used.")
    referrer = models.URLField(max_length=500, null=True, blank=True, help_text="Referrer URL for this activity.")
    status_code = models.IntegerField(null=True, blank=True, help_text="HTTP status code of the response.")
    query_params = models.TextField(null=True, blank=True, help_text="Query parameters of the request.")
    event_type = models.CharField(max_length=50, default='page_view', help_text="Type of event logged (e.g., page_view, button_click).")

    def __str__(self):
        return f"{self.user} - {self.path} - {self.created_date}"
    
    class Meta:
        db_table = 'auth_user_activity_log'
        managed = True
        verbose_name = 'User Activity Log'
        verbose_name_plural = 'User Activity Logs'


class Notification(TimestampAbstract):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', help_text="User to whom the notification is sent.")
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the notification.")
    notification_type = models.CharField(max_length=50, blank=True, null=True, help_text="Type of notification (e.g., system, message, project).")
    title = models.CharField(max_length=200, blank=True, null=True, help_text="Title/subject of the notification.")
    sender = models.CharField(max_length=100, null=True, help_text="Sender of the notification.")
    message = models.TextField(max_length=2500, help_text="Content of the notification message.")
    status = models.CharField(max_length=20, choices=NOTIFICATION_STATUS_CHOICES, default='new', help_text="Status of the notification (e.g., new, read, archived).")
    link = models.URLField(blank=True, null=True, help_text="Optional link associated with the notification.")

    # Custom manager
    objects = NotificationManager()

    def __str__(self):
        return f"{self.title or self.sender}: {self.message[:30]}"

    def mark_as_read(self):
        """Mark the notification as read."""
        if self.status != 'read':
            self.status = 'read'
            self.save(update_fields=['status'])

    def is_older_than(self, days):
        """Check if the notification is older than a specified number of days."""
        return self.created_date < timezone.now() - timedelta(days=days)
    
    @property
    def is_read(self):
        """Check if notification is read"""
        return self.status == 'read'
    
    @property
    def display_title(self):
        """Get display title with fallback"""
        return self.title or f"Notification from {self.sender}"
    
    @property
    def age_display(self):
        """Get human-readable age of notification"""
        from datetime import timedelta
        
        age = timezone.now() - self.created_date
        
        if age < timedelta(minutes=1):
            return "Just now"
        elif age < timedelta(hours=1):
            minutes = int(age.total_seconds() / 60)
            return f"{minutes}m ago"
        elif age < timedelta(days=1):
            hours = int(age.total_seconds() / 3600)
            return f"{hours}h ago"
        elif age < timedelta(days=7):
            days = age.days
            return f"{days}d ago"
        else:
            return self.created_date.strftime("%b %d")
    
    @property
    def priority_level(self):
        """Get notification priority based on type"""
        priority_map = {
            'security': 'high',
            'payment': 'high',
            'project': 'medium',
            'system': 'medium',
            'chat': 'low',
            'message': 'low'
        }
        return priority_map.get(self.notification_type, 'low')
    
    @property
    def icon_class(self):
        """Get appropriate icon for notification type"""
        icon_map = {
            'security': 'shield-exclamation',
            'payment': 'credit-card',
            'project': 'folder-open',
            'system': 'cog',
            'chat': 'chat-bubble',
            'message': 'envelope',
            'subscription': 'star'
        }
        return icon_map.get(self.notification_type, 'bell')
    
    def archive(self):
        """Archive the notification"""
        self.status = 'archived'
        self.save(update_fields=['status'])
    
    @classmethod
    def cleanup_old(cls, days=30):
        """Clean up old read notifications"""
        cutoff = timezone.now() - timedelta(days=days)
        return cls.objects.filter(
            status='read',
            created_date__lt=cutoff
        ).delete()
    
    @classmethod
    def get_system_stats(cls):
        """Get notification system statistics"""
        total = cls.objects.count()
        unread = cls.objects.filter(status='new').count()
        read = cls.objects.filter(status='read').count()
        archived = cls.objects.filter(status='archived').count()
        
        return {
            'total': total,
            'unread': unread,
            'read': read,
            'archived': archived,
            'unread_percentage': (unread / total * 100) if total > 0 else 0
        }
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Recommendation: Consider moving UserActivity creation to a Django signal (e.g., post_save for Notification)
        # if self.pk is None: # This check means it only logs on initial creation
        #     UserActivity.objects.create(
        #         user=self.user,
        #         performed_action="Received Notification",
        #         performed_action_details=f"Notification: {self.message[:50]}",
        #     )
            
    class Meta:
        db_table = 'auth_notification'
        managed = True
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'


class Chat(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the chat.")
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_chats', null=True, help_text="User who created the chat.")
    participants = models.ManyToManyField(User, related_name='chats', help_text="Users participating in the chat.")
    name = models.CharField(max_length=255, blank=True, null=True, help_text="Name of the chat (for group chats).")
    is_group_chat = models.BooleanField(default=False, help_text="Indicates if this is a group chat.")
    is_ai_mode_active = models.BooleanField(default=True, help_text="Indicates if AI assistance is active in this chat.")

    def __str__(self):
        return f"Chat {self.uuid} by {self.creator}"

    def get_unread_count(self, user):
        """Get the number of unread messages for a specific user."""
        return self.messages.filter(is_read=False).exclude(sender=user).count()

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        # Recommendation: Consider moving notification creation to a Django signal (e.g., post_save for Chat)
        # if is_new:
        #     chat_name = self.name if self.is_group_chat and self.name else "a new chat"
        #     notification_message = (
        #         f"{self.creator.username} started {chat_name}. "
        #         f"Join the conversation <a href='/chat/{self.uuid}/' class='text-success'>here</a>."
        #     )
        #     for participant in self.participants.exclude(id=self.creator.id):
        #         Notification.objects.create(
        #             user=participant,
        #             message=notification_message,
        #             notification_type='chat',
        #             sender=self.creator.username,
        #             link=f"/chat/{self.uuid}/"
        #         )

    class Meta:
        db_table = 'chat'
        managed = True
        verbose_name = 'Chat'
        verbose_name_plural = 'Chats'


class Message(TimestampAbstract):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages', help_text="The chat this message belongs to.")
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages', help_text="The user who sent this message.")
    content = models.TextField(help_text="The content of the message.")
    is_read = models.BooleanField(default=False, help_text="Indicates if the message has been read.")
    status = models.CharField(max_length=20, choices=MESSAGE_STATUS_CHOICES, default='new', help_text="The current status of the message.")
    is_edited = models.BooleanField(default=False, help_text="Indicates if the message has been edited.")
    attachment = models.FileField(upload_to='chat_attachments/', blank=True, null=True, help_text="Any file attached to this message.")
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True, related_name='replies', help_text="The message this message is replying to, if any.")

    def __str__(self):
        return f"{self.sender.username}: {self.content[:20]}"

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)

        # Recommendation: Consider moving notification creation to a Django signal (e.g., post_save for Message)
        # if is_new:
        #     chat_name = self.chat.name if self.chat.is_group_chat and self.chat.name else "your chat"
        #     notification_message = (
        #         f"{self.sender.username} sent a new message in "
        #         f"<a href='/chat/{self.chat.uuid}/' class='text-success'>{chat_name}</a>: "
        #         f"'{self.content[:50]}{'...' if len(self.content) > 50 else ''}'"
        #     )
        #     for participant in self.chat.participants.exclude(id=self.sender.id):
        #         Notification.objects.create(
        #             user=participant,
        #             message=notification_message,
        #             notification_type='message',
        #             sender=self.sender.username,
        #             link=f"/chat/{self.chat.uuid}/"
        #         )

        #     if self.reply_to and self.reply_to.sender != self.sender:
        #         reply_notification_message = (
        #             f"{self.sender.username} replied to your message in "
        #             f"<a href='/chat/{self.chat.uuid}/' class='text-success'>{chat_name}</a>: "
        #             f"'{self.content[:50]}{'...' if len(self.content) > 50 else ''}'"
        #         )
        #         Notification.objects.create(
        #             user=self.reply_to.sender,
        #             message=reply_notification_message,
        #             notification_type='message_reply',
        #             sender=self.sender.username,
        #             link=f"/chat/{self.chat.uuid}/"
        #         )

    class Meta:
        db_table = 'message'
        managed = True
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'


# --- Email System Models ---
class EmailTemplate(TimestampAbstract):
    """Store reusable email templates"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the email template.")
    name = models.CharField(max_length=255, unique=True, help_text="Name of the email template.")
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="URL-friendly identifier for the template.")
    email_type = models.CharField(max_length=50, choices=EMAIL_TYPE_CHOICES, help_text="Type of email this template is for.")
    
    subject_template = models.CharField(max_length=255, help_text="Email subject template with variables like {{ user.first_name }}.")
    html_template = models.TextField(help_text="HTML template content with Django template syntax.")
    text_template = models.TextField(blank=True, null=True, help_text="Plain text version of the email template.")
    
    # Template variables documentation
    available_variables = models.JSONField(default=dict, blank=True, help_text="Documentation of available template variables, e.g., {'user': 'User object', 'project': 'Project object'}.")
    
    is_active = models.BooleanField(default=True, help_text="Whether this template is active and available for use.")
    is_default = models.BooleanField(default=False, help_text="Whether this is the default template for its email type.")
    
    # Email settings
    from_name = models.CharField(max_length=255, default="GenDMV Team", help_text="Display name for the sender.")
    from_email = models.EmailField(default="hello@gendmv.com", help_text="Email address for the sender.")
    reply_to = models.EmailField(blank=True, null=True, help_text="Reply-to email address.")
    
    # Analytics and testing
    usage_count = models.PositiveIntegerField(default=0, help_text="Number of times this template has been used.")
    last_used = models.DateTimeField(blank=True, null=True, help_text="When this template was last used.")
    
    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            self.slug = base_slug
            counter = 1
            while EmailTemplate.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        
        # Ensure only one default template per email type
        if self.is_default:
            EmailTemplate.objects.filter(email_type=self.email_type, is_default=True).exclude(pk=self.pk).update(is_default=False)
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.name} ({self.get_email_type_display()})"
    
    def increment_usage(self):
        """Increment usage count and update last used timestamp"""
        self.usage_count += 1
        self.last_used = timezone.now()
        self.save(update_fields=['usage_count', 'last_used'])
    
    class Meta:
        db_table = 'email_template'
        managed = True
        verbose_name = 'Email Template'
        verbose_name_plural = 'Email Templates'
        indexes = [
            models.Index(fields=['email_type', 'is_active']),
            models.Index(fields=['slug']),
        ]


class Email(TimestampAbstract):
    """Store individual email records"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the email.")
    
    # Email metadata
    email_type = models.CharField(max_length=50, choices=EMAIL_TYPE_CHOICES, help_text="Type of email being sent.")
    template = models.ForeignKey(EmailTemplate, on_delete=models.SET_NULL, null=True, blank=True, related_name='emails', help_text="Template used for this email.")
    
    # Recipient information
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_emails', help_text="User who received this email.")
    to_email = models.EmailField(help_text="Email address where the email was sent.")
    to_name = models.CharField(max_length=255, blank=True, null=True, help_text="Display name of the recipient.")
    
    # Sender information
    from_email = models.EmailField(help_text="Email address from which the email was sent.")
    from_name = models.CharField(max_length=255, default="GenDMV Team", help_text="Display name of the sender.")
    reply_to = models.EmailField(blank=True, null=True, help_text="Reply-to email address.")
    
    # Email content
    subject = models.CharField(max_length=255, help_text="Email subject line.")
    html_content = models.TextField(help_text="Rendered HTML content of the email.")
    text_content = models.TextField(blank=True, null=True, help_text="Plain text version of the email content.")
    
    # Email status and delivery
    status = models.CharField(max_length=20, choices=EMAIL_STATUS_CHOICES, default='draft', help_text="Current status of the email.")
    priority = models.CharField(max_length=10, choices=EMAIL_PRIORITY_CHOICES, default='normal', help_text="Priority level of the email.")
    
    # Scheduling
    scheduled_at = models.DateTimeField(blank=True, null=True, help_text="When the email is scheduled to be sent.")
    sent_at = models.DateTimeField(blank=True, null=True, help_text="When the email was actually sent.")
    delivered_at = models.DateTimeField(blank=True, null=True, help_text="When the email was delivered.")
    
    # Analytics
    opened_at = models.DateTimeField(blank=True, null=True, help_text="When the email was first opened.")
    clicked_at = models.DateTimeField(blank=True, null=True, help_text="When links in the email were first clicked.")
    unsubscribed_at = models.DateTimeField(blank=True, null=True, help_text="When the user unsubscribed via this email.")
    
    # Error handling
    error_message = models.TextField(blank=True, null=True, help_text="Error message if email sending failed.")
    retry_count = models.PositiveIntegerField(default=0, help_text="Number of times sending this email has been retried.")
    
    # Context data used for rendering
    context_data = models.JSONField(default=dict, blank=True, help_text="Context data used to render the email template.")
    
    # External service integration
    external_id = models.CharField(max_length=255, blank=True, null=True, help_text="ID from external email service (e.g., SendGrid message ID).")
    
    # Related objects
    related_project = models.ForeignKey('Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='emails', help_text="Project related to this email, if any.")
    related_notification = models.ForeignKey(Notification, on_delete=models.SET_NULL, null=True, blank=True, related_name='emails', help_text="Notification that triggered this email, if any.")
    
    # Custom manager
    objects = EmailManager()
    
    def __str__(self):
        return f"{self.get_email_type_display()} to {self.to_email} - {self.status}"
    
    def mark_as_sent(self):
        """Mark email as sent and set sent timestamp"""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save(update_fields=['status', 'sent_at'])
    
    def mark_as_delivered(self):
        """Mark email as delivered and set delivered timestamp"""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])
    
    def mark_as_opened(self):
        """Mark email as opened and set opened timestamp"""
        if not self.opened_at:
            self.opened_at = timezone.now()
            self.status = 'opened'
            self.save(update_fields=['status', 'opened_at'])
    
    def mark_as_clicked(self):
        """Mark email as clicked and set clicked timestamp"""
        if not self.clicked_at:
            self.clicked_at = timezone.now()
            self.status = 'clicked'
            self.save(update_fields=['status', 'clicked_at'])
    
    @property
    def delivery_time(self):
        """Get time taken to deliver email"""
        if self.sent_at and self.delivered_at:
            return self.delivered_at - self.sent_at
        return None
    
    @property
    def engagement_score(self):
        """Calculate email engagement score (0-100)"""
        score = 0
        if self.status == 'delivered':
            score += 25
        if self.opened_at:
            score += 35
        if self.clicked_at:
            score += 40
        return score
    
    @property
    def is_marketing_email(self):
        """Check if this is a marketing email"""
        marketing_types = ['newsletter', 'subscription_notification', 'custom']
        return self.email_type in marketing_types
    
    def get_open_time_delta(self):
        """Get time between delivery and first open"""
        if self.delivered_at and self.opened_at:
            return self.opened_at - self.delivered_at
        return None
    
    @classmethod
    def get_campaign_stats(cls, email_type=None, days=30):
        """Get email campaign statistics"""
        from datetime import timedelta
        
        queryset = cls.objects.filter(
            sent_at__gte=timezone.now() - timedelta(days=days)
        )
        
        if email_type:
            queryset = queryset.filter(email_type=email_type)
        
        total = queryset.count()
        if total == 0:
            return {
                'sent': 0, 'delivered': 0, 'opened': 0, 'clicked': 0,
                'delivery_rate': 0, 'open_rate': 0, 'click_rate': 0
            }
        
        delivered = queryset.filter(status__in=['delivered', 'opened', 'clicked']).count()
        opened = queryset.exclude(opened_at__isnull=True).count()
        clicked = queryset.exclude(clicked_at__isnull=True).count()
        
        return {
            'sent': total,
            'delivered': delivered,
            'opened': opened,
            'clicked': clicked,
            'delivery_rate': round((delivered / total) * 100, 2),
            'open_rate': round((opened / delivered) * 100, 2) if delivered > 0 else 0,
            'click_rate': round((clicked / opened) * 100, 2) if opened > 0 else 0
        }
    
    def mark_as_failed(self, error_message):
        """Mark email as failed and store error message"""
        self.status = 'failed'
        self.error_message = error_message
        self.retry_count += 1
        self.save(update_fields=['status', 'error_message', 'retry_count'])
    
    def can_retry(self, max_retries=3):
        """Check if email can be retried"""
        return self.status in ['failed', 'bounced'] and self.retry_count < max_retries
    
    def get_tracking_pixel_url(self):
        """Generate tracking pixel URL for open tracking"""
        from django.urls import reverse
        # For now, return a placeholder until we implement email tracking
        return f"/email/track/pixel/{self.uuid}/"
    
    def get_unsubscribe_url(self):
        """Generate unsubscribe URL"""
        from django.urls import reverse
        return reverse('gendmv:unsubscribe_via_link', kwargs={'email_uuid': self.uuid})
    
    class Meta:
        db_table = 'email'
        managed = True
        verbose_name = 'Email'
        verbose_name_plural = 'Emails'
        indexes = [
            models.Index(fields=['recipient', 'status']),
            models.Index(fields=['email_type', 'status']),
            models.Index(fields=['sent_at']),
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['related_project']),
        ]


class EmailAttachment(TimestampAbstract):
    """Store email attachments"""
    email = models.ForeignKey(Email, on_delete=models.CASCADE, related_name='attachments', help_text="Email this attachment belongs to.")
    filename = models.CharField(max_length=255, help_text="Original filename of the attachment.")
    file_path = models.FileField(upload_to='email_attachments/', help_text="Path to the attachment file.")
    content_type = models.CharField(max_length=100, help_text="MIME content type of the attachment.")
    file_size = models.PositiveIntegerField(help_text="Size of the attachment in bytes.")
    
    def __str__(self):
        return f"{self.filename} ({self.email})"
    
    def save(self, *args, **kwargs):
        if self.file_path:
            self.file_size = self.file_path.size
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'email_attachment'
        managed = True
        verbose_name = 'Email Attachment'
        verbose_name_plural = 'Email Attachments'


class EmailQueue(TimestampAbstract):
    """Queue for managing email sending"""
    email = models.OneToOneField(Email, on_delete=models.CASCADE, related_name='queue_item', help_text="Email to be sent.")
    priority = models.CharField(max_length=10, choices=EMAIL_PRIORITY_CHOICES, default='normal', help_text="Priority of this email in the queue.")
    scheduled_at = models.DateTimeField(default=timezone.now, help_text="When this email should be sent.")
    max_retries = models.PositiveIntegerField(default=3, help_text="Maximum number of retry attempts.")
    retry_delay = models.PositiveIntegerField(default=300, help_text="Delay between retries in seconds.")
    
    is_processing = models.BooleanField(default=False, help_text="Whether this email is currently being processed.")
    processed_at = models.DateTimeField(blank=True, null=True, help_text="When this email was processed.")
    
    def __str__(self):
        return f"Queue item for {self.email}"
    
    def mark_as_processing(self):
        """Mark this queue item as currently being processed"""
        self.is_processing = True
        self.save(update_fields=['is_processing'])
    
    def mark_as_processed(self):
        """Mark this queue item as processed"""
        self.is_processing = False
        self.processed_at = timezone.now()
        self.save(update_fields=['is_processing', 'processed_at'])
    
    class Meta:
        db_table = 'email_queue'
        managed = True
        verbose_name = 'Email Queue Item'
        verbose_name_plural = 'Email Queue Items'
        indexes = [
            models.Index(fields=['scheduled_at', 'is_processing']),
            models.Index(fields=['priority', 'scheduled_at']),
        ]


class EmailClick(TimestampAbstract):
    """Track email link clicks"""
    email = models.ForeignKey(Email, on_delete=models.CASCADE, related_name='clicks', help_text="Email that was clicked.")
    url = models.URLField(help_text="URL that was clicked.")
    ip_address = models.GenericIPAddressField(blank=True, null=True, help_text="IP address of the user who clicked.")
    user_agent = models.TextField(blank=True, null=True, help_text="User agent string of the browser.")
    
    def __str__(self):
        return f"Click on {self.url} from {self.email}"
    
    class Meta:
        db_table = 'email_click'
        managed = True
        verbose_name = 'Email Click'
        verbose_name_plural = 'Email Clicks'


class EmailUnsubscribe(TimestampAbstract):
    """Track email unsubscribes"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='email_unsubscribes', help_text="User who unsubscribed.")
    email = models.ForeignKey(Email, on_delete=models.SET_NULL, null=True, blank=True, related_name='unsubscribes', help_text="Email that triggered the unsubscribe.")
    email_type = models.CharField(max_length=50, choices=EMAIL_TYPE_CHOICES, blank=True, null=True, help_text="Type of email to unsubscribe from (if specific type).")
    reason = models.TextField(blank=True, null=True, help_text="Reason provided by user for unsubscribing.")
    ip_address = models.GenericIPAddressField(blank=True, null=True, help_text="IP address when unsubscribing.")
    
    # Unsubscribe preferences
    unsubscribe_all = models.BooleanField(default=False, help_text="Whether user unsubscribed from all emails.")
    unsubscribe_marketing = models.BooleanField(default=False, help_text="Whether user unsubscribed from marketing emails.")
    unsubscribe_notifications = models.BooleanField(default=False, help_text="Whether user unsubscribed from notification emails.")
    
    def __str__(self):
        return f"{self.user.email} unsubscribed on {self.created_date}"
    
    class Meta:
        db_table = 'email_unsubscribe'
        managed = True
        verbose_name = 'Email Unsubscribe'
        verbose_name_plural = 'Email Unsubscribes'
        unique_together = ['user', 'email_type']


class EmailCampaign(TimestampAbstract):
    """Manage email campaigns and bulk sending"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the campaign.")
    name = models.CharField(max_length=255, help_text="Name of the email campaign.")
    description = models.TextField(blank=True, null=True, help_text="Description of the campaign.")
    
    template = models.ForeignKey(EmailTemplate, on_delete=models.PROTECT, related_name='campaigns', help_text="Template used for this campaign.")
    
    # Targeting
    target_users = models.ManyToManyField(User, through='EmailCampaignRecipient', related_name='email_campaigns', help_text="Users targeted by this campaign.")
    
    # Campaign settings
    scheduled_at = models.DateTimeField(blank=True, null=True, help_text="When the campaign is scheduled to be sent.")
    sent_at = models.DateTimeField(blank=True, null=True, help_text="When the campaign was actually sent.")
    
    status = models.CharField(max_length=20, choices=[
        ('draft', 'Draft'),
        ('scheduled', 'Scheduled'),
        ('sending', 'Sending'),
        ('sent', 'Sent'),
        ('paused', 'Paused'),
        ('cancelled', 'Cancelled'),
    ], default='draft', help_text="Current status of the campaign.")
    
    # Analytics
    total_recipients = models.PositiveIntegerField(default=0, help_text="Total number of recipients.")
    emails_sent = models.PositiveIntegerField(default=0, help_text="Number of emails successfully sent.")
    emails_delivered = models.PositiveIntegerField(default=0, help_text="Number of emails delivered.")
    emails_opened = models.PositiveIntegerField(default=0, help_text="Number of emails opened.")
    emails_clicked = models.PositiveIntegerField(default=0, help_text="Number of emails clicked.")
    
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_campaigns', help_text="User who created this campaign.")
    
    def __str__(self):
        return self.name
    
    def get_open_rate(self):
        """Calculate email open rate as percentage"""
        if self.emails_sent == 0:
            return 0
        return round((self.emails_opened / self.emails_sent) * 100, 2)
    
    def get_click_rate(self):
        """Calculate email click rate as percentage"""
        if self.emails_sent == 0:
            return 0
        return round((self.emails_clicked / self.emails_sent) * 100, 2)
    
    def get_delivery_rate(self):
        """Calculate email delivery rate as percentage"""
        if self.emails_sent == 0:
            return 0
        return round((self.emails_delivered / self.emails_sent) * 100, 2)
    
    class Meta:
        db_table = 'email_campaign'
        managed = True
        verbose_name = 'Email Campaign'
        verbose_name_plural = 'Email Campaigns'


class EmailCampaignRecipient(TimestampAbstract):
    """Track individual recipients in email campaigns"""
    campaign = models.ForeignKey(EmailCampaign, on_delete=models.CASCADE, related_name='recipients')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    email = models.ForeignKey(Email, on_delete=models.SET_NULL, null=True, blank=True, related_name='campaign_recipients', help_text="Generated email for this recipient.")
    
    status = models.CharField(max_length=20, choices=EMAIL_STATUS_CHOICES, default='draft', help_text="Status of email for this recipient.")
    
    class Meta:
        db_table = 'email_campaign_recipient'
        managed = True
        verbose_name = 'Email Campaign Recipient'
        verbose_name_plural = 'Email Campaign Recipients'
        unique_together = ['campaign', 'user']


# --- User Project Models ---
class TemplateCategory(TimestampAbstract):
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="Unique slug for the category.")
    name = models.CharField(max_length=255, null=True, help_text="The name of the template category.")
    description = models.TextField(blank=True, null=True, help_text="A brief description of the template category.")
    use_case = models.TextField(blank=True, null=True, help_text="The primary use cases for this template category.")
    featured_image = models.ImageField(upload_to=get_category_image_upload_path, blank=True, default='default_images/default-category-image.png', help_text="The featured image representing the template category.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the template category is active.")
    recommended_templates = models.ManyToManyField('Template', related_name='template_category_recommendations', blank=True, help_text="Templates recommended for this template category.")
    parent = models.ForeignKey('self', null=True, blank=True, on_delete=models.CASCADE, help_text="Parent category for nesting.")

    keywords = models.JSONField(default=list)
    complexity = models.CharField(max_length=20, choices=[("Beginner", "Beginner"), ("Intermediate", "Intermediate"), ("Advanced", "Advanced")], default="Beginner")
    target_audience = models.JSONField(default=list)
    version = models.CharField(max_length=10, default="1.0")
    # This 'order' field is the one causing the E108 error in TemplateCategoryAdmin
    order = models.PositiveIntegerField(default=0, help_text="The order in which the template category will appear in lists.")

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            self.slug = base_slug
            counter = 1
            while self.__class__.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        db_table = 'template_category'
        managed = True
        verbose_name = 'Template Category'
        verbose_name_plural = 'Template Categories'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['slug']),
        ]
        
class Template(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the template.")
    name = models.CharField(max_length=255, help_text="The name of the template.")
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="Unique slug for the template.")
    description = models.TextField(blank=True, null=True, help_text="A brief description of the template.")
    featured_image = models.ImageField(upload_to=get_template_featured_image_upload_path, blank=True, null=True, default='default_images/default-template-image.png', help_text="The featured image representing the template.")

    web_platform = models.CharField(max_length=50, choices=WEB_PLATFORM_CHOICES, help_text="The web platform this template is designed for.")
    template_file = models.FileField(upload_to=get_template_file_upload_path, blank=False, null=False, help_text="The file containing the template.")
    template_dependencies = models.JSONField(default=list, blank=True, help_text="List of required libraries or scripts")
    version = models.CharField(max_length=10, default="1.0", help_text="Template version.")
    tags = models.JSONField(default=list, blank=True, help_text="Tags for search and filtering, e.g., ['minimalist', 'e-commerce'].")
    
    compatible_project_types = models.ManyToManyField('ProjectType', related_name='compatible_templates', blank=True)
    compatible_plans = models.JSONField(default=list, blank=True)

    is_premium = models.BooleanField(default=False, blank=True, null=True, help_text="Indicates if the template is premium.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the template is active.")
    additional_images = models.ManyToManyField('TemplateImage', related_name='templates', blank=True, help_text="Additional images for the template.")

    demo_url = models.URLField(blank=True, null=True, help_text="URL to a live demo of the template")
    preview_mode = models.CharField(max_length=20, choices=[('image', 'Image'), ('iframe', 'Iframe'), ('interactive', 'Interactive')], default='image')

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or f"template-{uuid.uuid4().hex[:6]}"
            self.slug = base_slug
            counter = 1
            while self.__class__.objects.filter(slug=self.slug).exclude(pk=self.pk).exists():
                self.slug = f"{base_slug}-{counter}"
                counter += 1
        super().save(*args, **kwargs)
        
    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['uuid', 'slug'])]
        db_table = 'project_template'
        managed = True
        verbose_name = 'Template'
        verbose_name_plural = 'Templates'

class TemplateImage(TimestampAbstract):
    image_path = models.ImageField(upload_to=get_template_image_upload_path, default='default_images/default-template-additional-image.png', help_text="The path to the image.")
    caption = models.CharField(max_length=255, blank=True, null=True, help_text="Optional caption for the image.")
    alt_text = models.CharField(max_length=255, blank=True, null=True, help_text="Alternative text for accessibility.")
    order = models.PositiveIntegerField(default=0, help_text="The order in which the image will appear.")
    file_size = models.PositiveIntegerField(blank=True, null=True, help_text="Size of the image file in bytes.")

    def save(self, *args, **kwargs):
        if self.image_path:
            self.file_size = self.image_path.size
        super().save(*args, **kwargs)

    def __str__(self):
        return self.caption or f"Image {self.id}"

    class Meta:
        db_table = 'project_template_image'
        managed = True
        verbose_name = 'Template Image'
        verbose_name_plural = 'Template Images'
        
class ProjectType(TimestampAbstract):
    name = models.CharField(max_length=255, null=True, help_text="The name of the project type.")
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="Unique slug for the project type.")
    description = models.TextField(blank=True, null=True, help_text="A brief description of the project type.")
    use_case = models.TextField(blank=True, null=True, help_text="The primary use cases for this project type.")
    category = models.CharField(max_length=255, blank=True, null=True, help_text="Category of the project type (e.g., Personal, Business, E-Commerce, Advanced).")
    order = models.PositiveIntegerField(default=0, help_text="The order in which the project type will appear in its' category list.")
    icon = models.TextField(blank=True, null=True, help_text="SVG icon for the project type.")
    
    default_plan = models.CharField(max_length=50, choices=[('Starter', 'Starter'), ('Pro', 'Pro'), ('E-Commerce', 'E-Commerce')], null=True, help_text="Default subscription plan.")
    default_features = models.JSONField(default=list, help_text="Default features for this type, e.g., ['contact-form', 'seo']")
    suggested_features = models.ManyToManyField('ProjectFeature', related_name='suggested_for_project_types', blank=True, help_text="Features suggested for this type.")

    featured_image = models.ImageField(upload_to=get_category_image_upload_path, blank=True, default='default_images/default-category-image.png', help_text="The featured image representing the project type.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the project type is active.")
    is_premium = models.BooleanField(default=False, blank=True, null=True, help_text="Indicates if the template is premium.") # This refers to the ProjectType itself, not template
    
    recommended_templates = models.ManyToManyField('Template', related_name='project_type_recommendations', blank=True, help_text="Templates recommended for this project type.")
    compatible_pages = models.JSONField(default=list, help_text="Default pages for this app type")
    
    estimated_setup_time = models.PositiveIntegerField(null=True, blank=True)
    target_audience = models.JSONField(default=list)
    complexity = models.CharField(max_length=20, choices=[("Beginner", "Beginner"), ("Intermediate", "Intermediate"), ("Advanced", "Advanced")], default="Beginner")
    keywords = models.JSONField(default=list)
    version = models.CharField(max_length=10, default="1.0")
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or f"project-type-{uuid.uuid4().hex[:6]}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_included_features(self):
            """Retrieve all included features for this project type based on its base package."""
            package_hierarchy = ["Starter", "Pro", "E-Commerce"]
            if self.default_plan not in package_hierarchy:
                return ProjectFeature.objects.none()
            # Get all categories up to and including the base package
            cutoff_index = package_hierarchy.index(self.default_plan) + 1
            included_categories = package_hierarchy[:cutoff_index]
            # This logic assumes ProjectFeature.category maps to ProjectFeatureCategory.name
            return ProjectFeature.objects.filter(
                category__name__in=[cat_name for cat_name, _ in ProjectFeatureCategory.objects.filter(name__in=included_categories).values_list('name', 'pk')],
                pricing_type="included"
            )
        
    class Meta:
        ordering = ['name']
        indexes = [models.Index(fields=['slug'])]
        db_table = 'project_type'
        managed = True
        verbose_name = 'Project Type'
        verbose_name_plural = 'Project Types'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['slug']),
        ]
    
class ProjectFeatureCategory(TimestampAbstract):
    name = models.CharField(max_length=255, unique=True, help_text="e.g., Design, Performance")
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="URL-friendly identifier")
    description = models.TextField(blank=True, null=True, help_text="Brief description of what the category is about.")
    icon = models.TextField(blank=True, null=True, help_text="SVG icon.")
    order = models.PositiveIntegerField(default=0)
    is_premium = models.BooleanField(default=False, blank=True, null=True, help_text="Indicates if this category is exclusive to paid plans")
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or f"feature-cat-{uuid.uuid4().hex[:6]}"
        super().save(*args, **kwargs)
        
    def __str__(self):
        return self.name
    
    class Meta:
        db_table = 'project_feature_category'
        indexes = [models.Index(fields=['slug'])]
        managed = True
        verbose_name = 'Project Feature Category'
        verbose_name_plural = 'Project Feature Categories'

class ProjectFeature(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the project feature.")
    name = models.CharField(max_length=255, unique=True, help_text="Name of the feature or add-on.")
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="Slug of the feature or add-on.")
    description = models.TextField(help_text="Brief description of what the feature does.")
    category = models.ForeignKey(ProjectFeatureCategory, on_delete=models.SET_NULL, null=True, help_text="Feature category.")
    icon = models.TextField(blank=True, null=True, help_text="SVG icon for frontend display")

    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Price of the feature (if applicable).")
    pricing_type = models.CharField(max_length=20, choices=[('included', 'Included'), ('one-time', 'One-Time'), ('recurring', 'Recurring'), ('freemium', 'Freemium')], default='included', help_text="Pricing model for the feature")
    stripe_price_id = models.CharField(max_length=50, blank=True, null=True, help_text="Stripe Price ID for recurring features (and one-time products if applicable).")
    tier_level = models.CharField(
        max_length=20,
        choices=[('basic', 'Basic'), ('advanced', 'Advanced'), ('premium', 'Premium')],
        default='basic',
        help_text="Feature complexity/value tier"
    )

    # This 'is_popular' field is one of the fields causing E108/E116 errors
    is_popular = models.BooleanField(default=False, help_text="Highlight as a popular feature")
    is_active = models.BooleanField(default=True, help_text="Indicates if the feature is currently available for selection/sale.")
    is_beta = models.BooleanField(default=False, help_text="Indicates if the feature is currently in beta mode.")
    # This 'order' field is the other one causing E033/E108 errors
    order = models.PositiveIntegerField(default=0, help_text="Order of this feature in the list.") # THIS IS THE FIELD

    prerequisites = models.ManyToManyField('self', symmetrical=False, blank=True, help_text="Features required before enabling this one")
    recommended_for = models.ManyToManyField('ProjectType', blank=True, help_text="Project types this feature is recommended for.")

    def __str__(self):
        return self.name

    def has_prerequisites_met(self, project):
        """Check if all prerequisites are met for this feature in a given project."""
        if not project or not hasattr(project, 'features'):
            return False
        return all(prereq in project.features.all() for prereq in self.prerequisites.all())

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name) or f"feature-{uuid.uuid4().hex[:6]}"
        
        # Set Stripe price IDs from settings if available
        if self.pricing_type == 'recurring' and not self.stripe_price_id:
            from django.conf import settings
            feature_key = self.slug.replace('-', '_')
            self.stripe_price_id = settings.STRIPE_FEATURE_PRICE_IDS.get(feature_key, f"price_{feature_key}")
        elif self.pricing_type == 'one-time' and not self.stripe_price_id:
            from django.conf import settings
            feature_key = f"{self.slug.replace('-', '_')}_onetime"
            self.stripe_price_id = settings.STRIPE_FEATURE_PRICE_IDS.get(feature_key, f"price_{feature_key}")
            
        super().save(*args, **kwargs)
    
    def get_stripe_price_id(self, payment_type='recurring'):
        """Get appropriate Stripe price ID based on payment type"""
        from django.conf import settings
        
        if payment_type == 'one-time':
            feature_key = f"{self.slug.replace('-', '_')}_onetime"
            return settings.STRIPE_FEATURE_PRICE_IDS.get(feature_key, self.stripe_price_id)
        else:
            feature_key = self.slug.replace('-', '_')
            return settings.STRIPE_FEATURE_PRICE_IDS.get(feature_key, self.stripe_price_id)

    class Meta:
        db_table = 'project_feature'
        managed = True
        verbose_name = 'Project Feature'
        verbose_name_plural = 'Project Features'

class ProjectFeatureSelection(TimestampAbstract):
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='feature_selections')
    feature = models.ForeignKey('ProjectFeature', on_delete=models.CASCADE)
    price_at_selection = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price of the feature at the time of selection")
    pricing_type = models.CharField(max_length=20, choices=[('included', 'Included'), ('one-time', 'One-Time'), ('recurring', 'Recurring'), ('freemium', 'Freemium')]) # Keep pricing type for historical record

    class Meta:
        db_table = 'project_feature_selection'
        unique_together = ('project', 'feature')
        indexes = [models.Index(fields=['project', 'feature'])]
        managed = True
        verbose_name = 'Project Feature Selection'
        verbose_name_plural = 'Project Feature Selections'


# Central model storing all form data (Steps 1–6).
class Project(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the project.")
    project_name = models.CharField(max_length=255, blank=True, null=True, help_text="Name of the project. Can be the proposed name from form.") # Made blank/null true to accommodate initial form state
    project_type = models.ForeignKey(ProjectType, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects', help_text="Category of the project.")
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_projects', help_text="Owner of the project.")

    goal = models.CharField(max_length=255, choices=PROJECT_GOAL_CHOICES, blank=True, null=True, help_text="Primary goal of the project.") # blank=True, null=True to match form structure
    description = models.TextField(blank=True, null=True, help_text="Detailed description of the project.")
    status = models.CharField(max_length=25, choices=PROJECT_STATUS_CHOICES, default='draft', help_text="Current status of the project.")
    
    # New fields from form
    estimated_timeline = models.CharField(max_length=50, choices=ESTIMATED_TIMELINE_CHOICES, blank=True, null=True, help_text="Estimated project timeline from form.")
    estimated_budget = models.CharField(max_length=50, choices=ESTIMATED_BUDGET_CHOICES, blank=True, null=True, help_text="Estimated project budget from form.")
    how_heard_about_us = models.CharField(max_length=50, choices=HOW_HEARD_ABOUT_US_CHOICES, blank=True, null=True, help_text="How the client heard about GenDMV.")
    source_ip = models.GenericIPAddressField(blank=True, null=True, help_text="IP address from which the project inquiry was submitted.")
    lead_status = models.CharField(max_length=20, choices=LEAD_STATUS_CHOICES, default='new_inquiry', help_text="Status of the project lead in the sales pipeline.") # Define LEAD_STATUS_CHOICES
    target_launch_date = models.DateField(blank=True, null=True, help_text="Desired project launch date.")
    project_manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_projects', help_text="Internal project manager assigned to this project.")


    subscription_plan = models.ForeignKey('UserSubscription', on_delete=models.SET_NULL, null=True, blank=True, help_text="Subscription plan associated with the project.")
    
    template = models.ForeignKey(Template, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects_using_template', help_text="Template used for the project.")
    platform = models.CharField(max_length=255, default='static', choices=WEB_PLATFORM_CHOICES, null=True, blank=True, help_text="Platform used for this project.")
    domain = models.CharField(max_length=255, blank=True, null=True, help_text="Domain used for the project, if any.")
    subdomain = models.CharField(max_length=100, unique=True, blank=True, null=True, help_text="Subdomain for the project (e.g., 'user1')")
    
    pages = models.JSONField(default=list, help_text="Selected pages for the project")
    features = models.ManyToManyField(ProjectFeature, through='ProjectFeatureSelection', blank=True)
    custom_features = models.TextField(blank=True, null=True, help_text="Any custom features specified by the user.")

    organization_type = models.CharField(max_length=255, choices=ORG_TYPE_CHOICES, blank=True, null=True, help_text="Type of organization (if applicable).")
    organization_name = models.CharField(max_length=255, blank=True, null=True, help_text="Name of the organization (if applicable).")
    organization_industry = models.CharField(max_length=255, choices=INDUSTRY_CHOICES, blank=True, null=True, help_text="Industry of the organization (if applicable).")
    organization_address = models.CharField(max_length=512, blank=True, null=True, help_text="Address of the organization (if applicable).")
    organization_fulladdress = models.JSONField(blank=True, null=True, help_text="Full address of the organization (if applicable).") # For structured address
    
    # Renamed from organization_email/phone for clarity given form context
    contact_email = models.EmailField(max_length=255, help_text="Primary email address for project contact.")
    contact_phone = models.CharField(max_length=20, blank=True, null=True, help_text="Primary phone number for project contact (optional).")
    
    organization_url = models.URLField(max_length=255, blank=True, null=True, help_text="Website URL for the organization (if applicable).")
    
    payment_transaction_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe transaction ID for payment")
    payment_type = models.CharField(max_length=20, choices=[('one-time', 'One-Time'), ('recurring', 'Recurring')], null=True, blank=True, help_text="Indicates if the base package is one-time or recurring.")
    pricing_summary = models.JSONField(default=dict, blank=True, help_text="Stores calculated one-time and recurring costs, e.g., {'one_time': 99.00, 'recurring': 15.00}") # Removed duplicate definition
    
    published_date = models.DateTimeField(blank=True, null=True, help_text="Date the project was published.")
    featured_image = models.ImageField(upload_to=get_project_image_upload_path, blank=True, null=True, default='default_images/default-project-image.png', help_text="Featured image for the project.")

    views = models.PositiveIntegerField(default=0, help_text="Number of views this project has received.")
    likes = models.PositiveIntegerField(default=0, help_text="Number of likes this project has received.")
    share_count = models.PositiveIntegerField(default=0, help_text="Number of times this project has been shared.")
    is_active = models.BooleanField(default=True, help_text="Is the project active?")
    
    generation_status = models.CharField(max_length=20, choices=[('pending', 'Pending'), ('building', 'Building'), ('completed', 'Completed'), ('failed', 'Failed')], default='pending')
    completion_progress = models.FloatField(default=0.0, validators=[MinValueValidator(0.0), MaxValueValidator(100.0)], help_text="Generation progress percentage")
    generated_files = models.JSONField(default=dict, help_text="Paths to generated files, e.g., {'html': '/path/to/index.html', 'css': '/path/to/styles.css'}")
    output = models.CharField(max_length=255, blank=True, null=True, help_text="Path or URL to the generated site")
    customizations = models.JSONField(default=dict, blank=True, help_text="Custom Settings")
    
    preview_url = models.URLField(blank=True, null=True, help_text="URL to preview the generated site")
    staging_url = models.URLField(max_length=255, blank=True, null=True, help_text="URL for staging/preview environment.")
    revision_history = models.JSONField(default=list, blank=True, help_text="List of revisions, e.g., [{'version': '1.0', 'date': '2025-03-05', 'changes': '...'}].")
    
    current_step = models.PositiveIntegerField(default=1, help_text="Current step in the project creation process (1-6).")
    total_steps = models.PositiveIntegerField(default=6, help_text="Total number of steps in the project creation process.")
    completed_steps = models.JSONField(default=list, blank=True, help_text="List of steps already visited by the user, e.g., [1, 2, 3].")
    
    # Custom manager
    objects = ProjectManager()
    
    def __str__(self):
        return self.project_name if self.project_name else f"Project {self.uuid}"

    def increase_views(self):
        self.views += 1
        self.save()

    def increase_sharecount(self):
        self.share_count += 1
        self.save()

    def increase_likes(self):
        self.likes += 1
        self.save()
    
    def create_notification(self, notification_type, title, message, link=None, sender=None):
        """Create a notification for the project owner"""
        return self.owner.create_notification(
            notification_type=notification_type,
            title=title,
            message=message,
            link=link or f"/projects/{self.uuid}/",
            sender=sender or 'GenDMV Project Manager'
        )
    
    @property
    def progress_percentage(self):
        """Calculate project completion progress based on steps"""
        if not self.completed_steps:
            return 0
        return (len(self.completed_steps) / self.total_steps) * 100
    
    @property
    def next_step(self):
        """Get the next incomplete step"""
        completed = set(self.completed_steps or [])
        for step in range(1, self.total_steps + 1):
            if step not in completed:
                return step
        return None
    
    @property
    def is_completed(self):
        """Check if all steps are completed"""
        return len(self.completed_steps or []) >= self.total_steps
    
    @property
    def estimated_completion_date(self):
        """Estimate completion date based on current progress"""
        if self.is_completed:
            return timezone.now()
        
        # Simple estimation: 1 week per remaining step
        remaining_steps = self.total_steps - len(self.completed_steps or [])
        from datetime import timedelta
        return timezone.now() + timedelta(weeks=remaining_steps)
    
    @property
    def status_display(self):
        """Get human-readable status with emoji"""
        status_map = {
            'draft': '📝 Draft',
            'active': '🚀 Active',
            'under_review': '👀 Under Review',
            'revision_needed': '🔄 Needs Revision',
            'approved': '✅ Approved',
            'rejected': '❌ Rejected',
            'completed': '🎉 Completed',
            'published': '🌐 Published',
            'archived': '📦 Archived'
        }
        return status_map.get(self.status, self.status.title())
    
    def get_total_cost(self):
        """Calculate total project cost"""
        pricing = self.pricing_summary or {}
        one_time = Decimal(str(pricing.get('one_time', 0)))
        recurring = Decimal(str(pricing.get('recurring', 0)))
        return {
            'one_time': one_time,
            'recurring': recurring,
            'first_year': one_time + (recurring * 12),
            'monthly': recurring
        }
    
    def get_selected_features_by_category(self):
        """Get features grouped by category"""
        features = {}
        for selection in self.feature_selections.select_related('feature__category'):
            category = selection.feature.category.name if selection.feature.category else 'Other'
            if category not in features:
                features[category] = []
            features[category].append(selection.feature)
        return features
    
    def can_be_published(self):
        """Check if project is ready for publishing"""
        return (
            self.is_completed and 
            self.status in ['completed', 'approved'] and
            self.project_name and
            self.template
        )
    
    def get_activity_timeline(self):
        """Get project activity timeline"""
        from django.contrib.contenttypes.models import ContentType
        
        timeline = []
        
        # Add step completions
        for step in (self.completed_steps or []):
            timeline.append({
                'type': 'step_completed',
                'title': f'Step {step} Completed',
                'date': self.updated_date,  # Simplified - you might want step-specific dates
                'icon': 'check-circle'
            })
        
        # Add status changes (you'd track these in a separate model ideally)
        timeline.append({
            'type': 'status_change',
            'title': f'Status changed to {self.status_display}',
            'date': self.updated_date,
            'icon': 'arrow-right'
        })
        
        return sorted(timeline, key=lambda x: x['date'], reverse=True)
    
    def clone(self, new_name=None):
        """Create a copy of this project"""
        new_project = Project.objects.create(
            project_name=new_name or f"{self.project_name} (Copy)",
            project_type=self.project_type,
            owner=self.owner,
            goal=self.goal,
            description=self.description,
            organization_type=self.organization_type,
            organization_name=self.organization_name,
            organization_industry=self.organization_industry,
            estimated_budget=self.estimated_budget,
            platform=self.platform,
            payment_type=self.payment_type,
            # Reset progress
            current_step=1,
            completed_steps=[],
            status='draft'
        )
        
        # Copy feature selections
        for selection in self.feature_selections.all():
            ProjectFeatureSelection.objects.create(
                project=new_project,
                feature=selection.feature,
                price_at_selection=selection.price_at_selection,
                pricing_type=selection.pricing_type
            )
        
        return new_project
        
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_instance = None
        if not is_new:
            try:
                old_instance = Project.objects.get(pk=self.pk)
            except Project.DoesNotExist:
                pass # Instance not found, treat as new or handle appropriately

        # Generate subdomain if not present and project_name exists
        if not self.subdomain and self.project_name:
            base_subdomain = slugify(self.project_name)
            subdomain = base_subdomain
            counter = 1
            while Project.objects.filter(subdomain=subdomain).exclude(pk=self.pk).exists():
                subdomain = f"{base_subdomain}-{counter}"
                counter += 1
            self.subdomain = subdomain
            
        super().save(*args, **kwargs) # Save the instance first to get a PK for M2M relations

        # Recommendation: Move pricing_summary calculation and notifications to signals or a separate service method
        # This ensures M2M (features) are fully saved before calculation and avoids recursive saves.
        if not self.pricing_summary or 'recalculate_pricing_summary' in kwargs: # Recalculate on demand or if empty
            one_time = sum(fs.price_at_selection for fs in self.feature_selections.filter(pricing_type__in=['one-time', 'freemium'])) # Include freemium if it has a one-time cost
            recurring = sum(fs.price_at_selection for fs in self.feature_selections.filter(pricing_type='recurring'))
            # Use update_fields to avoid re-saving the entire model and triggering save() again unnecessarily
            Project.objects.filter(pk=self.pk).update(pricing_summary={'one_time': float(one_time), 'recurring': float(recurring)})
            self.pricing_summary = {'one_time': float(one_time), 'recurring': float(recurring)} # Update in-memory instance

        # The notification and UserActivity creation logic is better placed in Django signals (e.g., post_save)
        # for Project, ProjectFeatureSelection, etc. This makes the save method cleaner and prevents issues.
        # Example:
        # from django.db.models.signals import post_save
        # from django.dispatch import receiver
        #
        # @receiver(post_save, sender=Project)
        # def project_post_save_actions(sender, instance, created, **kwargs):
        #     if created:
        #         # Logic for new project notifications and UserActivity
        #     else:
        #         # Logic for status changes, feature changes etc.
        # pass # Placeholder for existing notification logic that would be in signals


    class Meta:
        ordering = ['-published_date']
        indexes = [
            models.Index(fields=['status', 'published_date']),
            models.Index(fields=['project_name']),
            models.Index(fields=['owner']), # Added for efficient user project lookup
            models.Index(fields=['organization_type']), # Added for efficient filtering
            models.Index(fields=['lead_status']), # Added for lead management
        ]
        db_table = 'project'
        managed = True
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'


class ProjectImage(TimestampAbstract):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='project_images', help_text="Project this image belongs to.")
    image_path = models.ImageField(upload_to=get_project_image_upload_path, default='default_images/adefault-project-additional-image.png', help_text="File path for the project image.")
    caption = models.CharField(max_length=255, blank=True, null=True, help_text="Caption for the project image.")

    def __str__(self):
        return f"Image for {self.project.project_name}"

    class Meta:
        db_table = 'project_image'
        managed = True
        verbose_name = 'Project Image'
        verbose_name_plural = 'Project Images'


class DomainPricing(TimestampAbstract):
    tld = models.CharField(max_length=20, unique=True, help_text="The top-level domain (TLD) part of the domain name (e.g., .com, .net, .org, .photography).")
    registration_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Registration price of the domain in USD.")
    renewal_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Renewal price of the domain in USD.")
    transfer_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, help_text="Transfer price of the domain in USD.")
    coupons = models.JSONField(default=list, blank=True, help_text="List of available coupons for this TLD.")
    special_type = models.CharField(max_length=50, blank=True, null=True, help_text="Special type of the domain (e.g., 'handshake'). Handshake is an experimental and permissionless naming protocol that uses blockchain technology to create a decentralized root zone.")
    
    def __str__(self):
        special = f" ({self.special_type})" if self.special_type else ""
        return f"{self.tld} - ${self.registration_price or 'N/A'}{special}"

    def is_recent(self):
        """Check if the price data was updated within the last 24 hours."""
        return self.updated_date >= timezone.now() - timedelta(hours=24)

    def has_discount(self):
        """Check if there are any available coupons."""
        return bool(self.coupons)

    class Meta:
        db_table = "project_domain_pricing"
        managed = True
        verbose_name = "Domain Pricing"
        verbose_name_plural = "Domain Pricing"


class ServerConfig(TimestampAbstract):
    project = models.OneToOneField('Project', on_delete=models.CASCADE, related_name='server_config')
    location = models.CharField(max_length=255, blank=True, null=True)
    ram = models.CharField(max_length=10, blank=True, null=True)
    cpu = models.CharField(max_length=10, blank=True, null=True)
    ssd = models.CharField(max_length=10, blank=True, null=True)
    bandwidth = models.CharField(max_length=10, blank=True, null=True)
    os = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Server for {self.project.project_name}"

    class Meta:
        db_table = 'server_config'

# --- User Subscription Models ---
class UserSubscription(TimestampAbstract):
    BASIC = 'Starter'
    PRO = 'Pro'
    ECOMMERCE = 'E-Commerce'

    SUBSCRIPTION_CHOICES = [
        (BASIC, 'Starter'),
        (PRO, 'Pro'),
        (ECOMMERCE, 'E-Commerce'),
    ]
    BILLING_CYCLE_CHOICES = [('monthly', 'Monthly'), ('yearly', 'Yearly')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions', help_text="The user who owns this subscription.")
    subscription_plan = models.CharField(max_length=20, choices=SUBSCRIPTION_CHOICES, default=BASIC, help_text="The subscription plan selected by the user.")
    
    # Combined recurring features and custom features for simplicity in a single JSONField
    features_and_upgrades = models.JSONField(default=dict, help_text="Stores details of all recurring features and custom upgrades (e.g., {'Daily Backups': 5.00, 'Custom API': 50.00}).")
    
    renewal_date = models.DateTimeField(blank=True, null=True, help_text="Next billing date")
    
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe subscription ID for this subscription.")
    payment_status = models.CharField(max_length=20, choices=[
        ('active', 'Active'),
        ('canceled', 'Canceled'),
        ('past_due', 'Past Due'),
        ('incomplete', 'Incomplete'),
        ('trialing', 'Trialing'), # Added trialing status
    ], default='active', help_text="Current payment status of the subscription.")
    
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text="Base price of the subscription plan")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text="Total price including recurring upgrades")

    billing_cycle = models.CharField(max_length=20, choices=BILLING_CYCLE_CHOICES, default='monthly', help_text="Billing frequency.")
    subscription_start_date = models.DateTimeField(blank=True, null=True, help_text="Date when the subscription starts.")
    subscription_end_date = models.DateTimeField(blank=True, null=True, help_text="Date when the subscription ends.")

    trial_period_days = models.PositiveIntegerField(default=0, help_text="Number of trial days for this subscription.")
    discount_code = models.CharField(max_length=50, blank=True, null=True, help_text="Applied discount code, if any.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the subscription is currently active.")
    
    def __str__(self):
        return f"{self.user.username} - {self.get_subscription_plan_display()}"

    def is_subscription_active(self):
        """Check if the subscription is currently active based on end date and payment status."""
        return self.is_active and self.payment_status == 'active' and (self.subscription_end_date is None or self.subscription_end_date > timezone.now())
    
    def calculate_total_price(self):
        """Calculate total price including recurring features and custom upgrades."""
        base = self.base_price or Decimal('0.00')
        feature_cost = sum(Decimal(str(v)) for v in self.features_and_upgrades.values()) if self.features_and_upgrades else Decimal('0.00')
        return base + feature_cost
        
    def extend_subscription(self, days=30):
        """Extend the subscription for a specified number of days."""
        if self.subscription_end_date:
            self.subscription_end_date += timedelta(days=days)
        else:
            self.subscription_end_date = timezone.now() + timedelta(days=days)
        self.save()

    def cancel_subscription(self):
        """Cancel the subscription and mark it as inactive."""
        self.payment_status = 'canceled'
        self.is_active = False # Explicitly set to inactive
        self.subscription_end_date = timezone.now() # Set end date to now
        self.save()
    
    def is_renewal_due_soon(self, days=7):
        """Check if renewal is due within the specified number of days."""
        return self.renewal_date and self.renewal_date <= timezone.now() + timedelta(days=days)
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_instance = None
        if not is_new:
            try:
                old_instance = UserSubscription.objects.get(pk=self.pk)
            except UserSubscription.DoesNotExist:
                pass # Instance not found, handle as appropriate

        if not self.subscription_start_date:
            self.subscription_start_date = timezone.now()
        
        # Calculate renewal_date and subscription_end_date based on billing cycle if not set
        if not self.renewal_date and not self.subscription_end_date:
            duration_days = 30 if self.billing_cycle == 'monthly' else 365
            self.renewal_date = self.subscription_start_date + timezone.timedelta(days=duration_days)
            self.subscription_end_date = self.renewal_date # For initial calculation, can be extended later

        # Always ensure total_price is current
        self.total_price = self.calculate_total_price()
        super().save(*args, **kwargs)

        # Recommendation: Move notification logic to Django signals (post_save for UserSubscription)
        # to ensure decoupling and correct behavior in all scenarios.
        #
        # if is_new:
        #     # New subscription notification
        # elif old_instance:
        #     # Payment status change notifications
        #     # Renewal notifications
        pass # Placeholder for existing notification logic that would be in signals
                
    class Meta:
        db_table = 'user_subscription'
        verbose_name = 'User Subscription'
        verbose_name_plural = 'User Subscriptions'
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['subscription_plan']),
            models.Index(fields=['payment_status']),
        ] # Added indexes for common lookups


# --- Support Ticket Models ---
class SupportTicket(TimestampAbstract):
    """Support ticket model for customer support system"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the support ticket.")
    
    # Ticket identification
    ticket_number = models.CharField(max_length=20, unique=True, help_text="Unique ticket number for easy reference.")
    
    # User information
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='support_tickets', help_text="User who created the ticket.")
    
    # Ticket details
    subject = models.CharField(max_length=255, help_text="Subject/title of the support ticket.")
    description = models.TextField(help_text="Detailed description of the issue or request.")
    category = models.CharField(max_length=50, choices=SUPPORT_TICKET_CATEGORY_CHOICES, help_text="Category of the support ticket.")
    priority = models.CharField(max_length=10, choices=SUPPORT_TICKET_PRIORITY_CHOICES, default='medium', help_text="Priority level of the ticket.")
    status = models.CharField(max_length=20, choices=SUPPORT_TICKET_STATUS_CHOICES, default='open', help_text="Current status of the ticket.")
    
    # Assignment
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tickets', help_text="Support agent assigned to this ticket.")
    
    # Related project (optional)
    related_project = models.ForeignKey('Project', on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets', help_text="Project related to this ticket (if applicable).")
    
    # Timestamps
    resolved_at = models.DateTimeField(null=True, blank=True, help_text="When the ticket was resolved.")
    closed_at = models.DateTimeField(null=True, blank=True, help_text="When the ticket was closed.")
    last_response_at = models.DateTimeField(null=True, blank=True, help_text="When the last response was made.")
    
    def __str__(self):
        return f"#{self.ticket_number} - {self.subject}"
    
    def save(self, *args, **kwargs):
        # Auto-generate ticket number if not set
        if not self.ticket_number:
            # Generate a unique ticket number
            last_ticket = SupportTicket.objects.filter(
                ticket_number__isnull=False
            ).order_by('-id').first()
            
            if last_ticket and last_ticket.ticket_number:
                try:
                    last_number = int(last_ticket.ticket_number.split('-')[-1])
                    new_number = last_number + 1
                except (ValueError, IndexError):
                    new_number = 1
            else:
                new_number = 1
            
            self.ticket_number = f"DMV-{new_number:06d}"
        
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'support_ticket'
        managed = True
        verbose_name = 'Support Ticket'
        verbose_name_plural = 'Support Tickets'
        ordering = ['-created_date']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['assigned_to']),
            models.Index(fields=['category']),
        ]


class SupportTicketResponse(TimestampAbstract):
    """Responses/messages within a support ticket"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the response.")
    
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='responses', help_text="Support ticket this response belongs to.")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ticket_responses', help_text="User who wrote this response.")
    
    message = models.TextField(help_text="Content of the response message.")
    is_internal = models.BooleanField(default=False, help_text="Whether this is an internal note (not visible to customer).")
    
    # Attachments (if needed)
    attachments = models.ManyToManyField('SupportTicketAttachment', blank=True, related_name='responses', help_text="Files attached to this response.")
    
    def __str__(self):
        return f"Response to {self.ticket.ticket_number} by {self.user.username}"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Update last response time on the ticket
        self.ticket.last_response_at = self.created_date
        self.ticket.save(update_fields=['last_response_at'])
    
    class Meta:
        db_table = 'support_ticket_response'
        managed = True
        verbose_name = 'Support Ticket Response'
        verbose_name_plural = 'Support Ticket Responses'
        ordering = ['created_date']


class SupportTicketAttachment(TimestampAbstract):
    """File attachments for support tickets"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the attachment.")
    
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='attachments', help_text="Support ticket this attachment belongs to.")
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, help_text="User who uploaded this attachment.")
    
    file = models.FileField(upload_to='support_attachments/%Y/%m/', help_text="Uploaded file.")
    filename = models.CharField(max_length=255, help_text="Original filename of the uploaded file.")
    file_size = models.BigIntegerField(help_text="Size of the file in bytes.")
    content_type = models.CharField(max_length=100, help_text="MIME type of the file.")
    
    def __str__(self):
        return f"{self.filename} ({self.ticket.ticket_number})"
    
    class Meta:
        db_table = 'support_ticket_attachment'
        managed = True
        verbose_name = 'Support Ticket Attachment'
        verbose_name_plural = 'Support Ticket Attachments'


# --- Payment Transaction Models ---
class PaymentTransaction(TimestampAbstract):
    """Comprehensive payment transaction tracking"""
    
    TRANSACTION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('succeeded', 'Succeeded'),
        ('failed', 'Failed'),
        ('canceled', 'Canceled'),
        ('refunded', 'Refunded'),
        ('partially_refunded', 'Partially Refunded'),
    ]
    
    TRANSACTION_TYPE_CHOICES = [
        ('one_time', 'One-time Payment'),
        ('subscription', 'Subscription Payment'),
        ('refund', 'Refund'),
        ('partial_refund', 'Partial Refund'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the transaction.")
    
    # Core transaction data
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='payment_transactions', help_text="User who made the payment.")
    project = models.ForeignKey('Project', on_delete=models.PROTECT, null=True, blank=True, related_name='payment_transactions', help_text="Project associated with this payment.")
    
    # Stripe data
    stripe_payment_intent_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe PaymentIntent ID.")
    stripe_charge_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe Charge ID.")
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe Subscription ID for recurring payments.")
    stripe_customer_id = models.CharField(max_length=255, help_text="Stripe Customer ID.")
    
    # Transaction details
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES, help_text="Type of transaction.")
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS_CHOICES, default='pending', help_text="Current status of the transaction.")
    
    # Amounts (store in cents for precision, convert to dollars in properties)
    amount_cents = models.BigIntegerField(help_text="Transaction amount in cents.")
    currency = models.CharField(max_length=3, default='USD', help_text="Currency code (ISO 4217).")
    
    # Plan and features
    plan = models.CharField(max_length=50, blank=True, null=True, help_text="Selected plan (Starter, Pro, E-Commerce).")
    payment_type = models.CharField(max_length=20, choices=[('one-time', 'One-Time'), ('recurring', 'Recurring')], help_text="Payment frequency type.")
    
    # Detailed breakdown
    base_plan_amount_cents = models.BigIntegerField(default=0, help_text="Base plan amount in cents.")
    features_amount_cents = models.BigIntegerField(default=0, help_text="Total features amount in cents.")
    features_breakdown = models.JSONField(default=dict, help_text="Breakdown of feature costs, e.g., {'ssl_certificate': 500, 'custom_domain': 1000}")
    
    # Payment metadata
    stripe_metadata = models.JSONField(default=dict, help_text="Additional Stripe metadata.")
    payment_method_details = models.JSONField(default=dict, help_text="Payment method details (card type, last 4 digits, etc.).")
    
    # Billing information
    billing_email = models.EmailField(help_text="Email used for billing.")
    billing_address = models.JSONField(default=dict, blank=True, help_text="Billing address details.")
    
    # Timestamps
    processed_at = models.DateTimeField(null=True, blank=True, help_text="When the payment was successfully processed.")
    failed_at = models.DateTimeField(null=True, blank=True, help_text="When the payment failed (if applicable).")
    
    # Error handling
    failure_reason = models.TextField(blank=True, null=True, help_text="Reason for payment failure.")
    failure_code = models.CharField(max_length=50, blank=True, null=True, help_text="Stripe failure code.")
    
    def __str__(self):
        return f"Payment {self.uuid} - {self.user.username} - ${self.amount_dollars:.2f}"
    
    @property
    def amount_dollars(self):
        """Convert cents to dollars"""
        return self.amount_cents / 100
    
    @property
    def base_plan_amount_dollars(self):
        """Convert base plan cents to dollars"""
        return self.base_plan_amount_cents / 100
    
    @property
    def features_amount_dollars(self):
        """Convert features cents to dollars"""
        return self.features_amount_cents / 100
    
    def mark_as_succeeded(self):
        """Mark transaction as succeeded"""
        self.status = 'succeeded'
        self.processed_at = timezone.now()
        self.save()
    
    def mark_as_failed(self, reason=None, code=None):
        """Mark transaction as failed with optional reason"""
        self.status = 'failed'
        self.failed_at = timezone.now()
        if reason:
            self.failure_reason = reason
        if code:
            self.failure_code = code
        self.save()
    
    class Meta:
        db_table = 'payment_transaction'
        verbose_name = 'Payment Transaction'
        verbose_name_plural = 'Payment Transactions'
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['project']),
            models.Index(fields=['stripe_payment_intent_id']),
            models.Index(fields=['stripe_subscription_id']),
            models.Index(fields=['status', 'created_date']),
        ]


class StripeWebhookLog(TimestampAbstract):
    """Log Stripe webhook events for debugging and audit purposes"""
    
    EVENT_TYPE_CHOICES = [
        ('payment_intent.succeeded', 'Payment Intent Succeeded'),
        ('payment_intent.payment_failed', 'Payment Intent Failed'),
        ('invoice.payment_succeeded', 'Invoice Payment Succeeded'),
        ('invoice.payment_failed', 'Invoice Payment Failed'),
        ('customer.subscription.created', 'Subscription Created'),
        ('customer.subscription.updated', 'Subscription Updated'),
        ('customer.subscription.deleted', 'Subscription Deleted'),
        ('charge.succeeded', 'Charge Succeeded'),
        ('charge.failed', 'Charge Failed'),
        ('other', 'Other'),
    ]
    
    stripe_event_id = models.CharField(max_length=255, unique=True, help_text="Stripe event ID.")
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES, help_text="Type of Stripe event.")
    processed = models.BooleanField(default=False, help_text="Whether the webhook was successfully processed.")
    
    # Raw data
    raw_data = models.JSONField(help_text="Raw webhook payload from Stripe.")
    
    # Processing details
    processing_error = models.TextField(blank=True, null=True, help_text="Error message if processing failed.")
    related_transaction = models.ForeignKey(PaymentTransaction, on_delete=models.SET_NULL, null=True, blank=True, help_text="Related payment transaction if any.")
    
    def __str__(self):
        return f"Webhook {self.stripe_event_id} - {self.event_type}"
    
    class Meta:
        db_table = 'stripe_webhook_log'
        verbose_name = 'Stripe Webhook Log'
        verbose_name_plural = 'Stripe Webhook Logs'
        indexes = [
            models.Index(fields=['stripe_event_id']),
            models.Index(fields=['event_type', 'processed']),
            models.Index(fields=['created_date']),
        ]


# --- Feature Usage & Metering Models ---
class FeatureUsage(TimestampAbstract):
    """Track usage of metered features"""
    
    USAGE_TYPE_CHOICES = [
        ('api_call', 'API Call'),
        ('storage_mb', 'Storage (MB)'),
        ('bandwidth_gb', 'Bandwidth (GB)'),
        ('email_sent', 'Email Sent'),
        ('form_submission', 'Form Submission'),
        ('page_view', 'Page View'),
        ('custom_domain', 'Custom Domain'),
        ('user_account', 'User Account'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feature_usage')
    project = models.ForeignKey('Project', on_delete=models.CASCADE, related_name='feature_usage')
    feature = models.ForeignKey('ProjectFeature', on_delete=models.CASCADE, related_name='usage_records')
    
    usage_type = models.CharField(max_length=20, choices=USAGE_TYPE_CHOICES)
    quantity = models.DecimalField(max_digits=15, decimal_places=2, help_text="Amount of usage")
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4, default=0, help_text="Cost per unit")
    total_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Total cost for this usage")
    
    # Billing period
    billing_period_start = models.DateTimeField(help_text="Start of billing period")
    billing_period_end = models.DateTimeField(help_text="End of billing period")
    
    # Metadata
    metadata = models.JSONField(default=dict, help_text="Additional usage metadata")
    
    def save(self, *args, **kwargs):
        if not self.total_cost:
            self.total_cost = self.quantity * self.unit_cost
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.user.username} - {self.feature.name} - {self.quantity} {self.usage_type}"
    
    class Meta:
        db_table = 'feature_usage'
        verbose_name = 'Feature Usage'
        verbose_name_plural = 'Feature Usage Records'
        indexes = [
            models.Index(fields=['user', 'billing_period_start']),
            models.Index(fields=['project', 'feature']),
            models.Index(fields=['billing_period_start', 'billing_period_end']),
        ]


class SubscriptionInvoice(TimestampAbstract):
    """Track subscription invoices and usage-based billing"""
    
    INVOICE_STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('open', 'Open'),
        ('paid', 'Paid'),
        ('past_due', 'Past Due'),
        ('canceled', 'Canceled'),
        ('void', 'Void'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='invoices')
    subscription = models.ForeignKey('UserSubscription', on_delete=models.CASCADE, related_name='invoices')
    
    # Stripe data
    stripe_invoice_id = models.CharField(max_length=255, unique=True)
    stripe_subscription_id = models.CharField(max_length=255)
    
    # Invoice details
    invoice_number = models.CharField(max_length=100, unique=True)
    status = models.CharField(max_length=20, choices=INVOICE_STATUS_CHOICES, default='draft')
    
    # Amounts in cents
    subtotal_cents = models.BigIntegerField(default=0)
    tax_cents = models.BigIntegerField(default=0)
    total_cents = models.BigIntegerField(default=0)
    amount_paid_cents = models.BigIntegerField(default=0)
    
    # Periods
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    due_date = models.DateTimeField()
    
    # Breakdown
    base_subscription_cost_cents = models.BigIntegerField(default=0)
    usage_charges_cents = models.BigIntegerField(default=0)
    feature_charges_cents = models.BigIntegerField(default=0)
    
    # Usage summary
    usage_summary = models.JSONField(default=dict, help_text="Summary of usage charges")
    
    @property
    def subtotal_dollars(self):
        return self.subtotal_cents / 100
    
    @property
    def total_dollars(self):
        return self.total_cents / 100
    
    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.user.username}"
    
    class Meta:
        db_table = 'subscription_invoice'
        verbose_name = 'Subscription Invoice'
        verbose_name_plural = 'Subscription Invoices'
        indexes = [
            models.Index(fields=['user', 'period_start']),
            models.Index(fields=['stripe_invoice_id']),
            models.Index(fields=['status', 'due_date']),
        ]


class PlanLimit(TimestampAbstract):
    """Define limits for different subscription plans"""
    
    plan_name = models.CharField(max_length=50, help_text="Plan name (Starter, Pro, E-Commerce)")
    feature = models.ForeignKey('ProjectFeature', on_delete=models.CASCADE, related_name='plan_limits')
    
    # Limits
    monthly_limit = models.IntegerField(null=True, blank=True, help_text="Monthly usage limit (null = unlimited)")
    overage_cost_per_unit = models.DecimalField(max_digits=10, decimal_places=4, default=0, help_text="Cost per unit over limit")
    
    # Feature availability
    is_included = models.BooleanField(default=False, help_text="Is this feature included in the plan?")
    requires_upgrade = models.BooleanField(default=False, help_text="Requires plan upgrade to use?")
    
    def __str__(self):
        return f"{self.plan_name} - {self.feature.name} - Limit: {self.monthly_limit or 'Unlimited'}"
    
    class Meta:
        db_table = 'plan_limit'
        verbose_name = 'Plan Limit'
        verbose_name_plural = 'Plan Limits'
        unique_together = ['plan_name', 'feature']
        indexes = [
            models.Index(fields=['plan_name']),
            models.Index(fields=['feature']),
        ]
