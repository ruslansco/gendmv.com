from django.db import models
from django.contrib.auth.models import Group
from django.contrib.auth.models import AbstractUser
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
                f"Welcome to DevDMV, {self.username}! Your account with email {self.email} has been created. "
            )
            Notification.objects.create(
                user=self,
                message=notification_message,
                notification_type='system',
                sender='DevDMV.com',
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
    sender = models.CharField(max_length=100, null=True, help_text="Sender of the notification.")
    message = models.TextField(max_length=2500, help_text="Content of the notification message.")
    status = models.CharField(max_length=20, choices=NOTIFICATION_STATUS_CHOICES, default='new', help_text="Status of the notification (e.g., new, read, archived).")
    link = models.URLField(blank=True, null=True, help_text="Optional link associated with the notification.")

    def __str__(self):
        return f"{self.sender}: {self.message[:20]}"

    def mark_as_read(self):
        """Mark the notification as read."""
        if self.status != 'read':
            self.status = 'read'
            self.save(update_fields=['status'])

    def is_older_than(self, days):
        """Check if the notification is older than a specified number of days."""
        return self.created_date < timezone.now() - timedelta(days=days)
    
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
        if self.pricing_type == 'recurring' and not self.stripe_price_id:
            self.stripe_price_id = f"price_{self.slug.replace('-', '_')}"
        super().save(*args, **kwargs)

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
    how_heard_about_us = models.CharField(max_length=50, choices=HOW_HEARD_ABOUT_US_CHOICES, blank=True, null=True, help_text="How the client heard about DevDMV.")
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
            feature_cost = sum(Decimal(str(v)) for v in self.features_and_upgrades.values()) # Summing all values in the combined JSONField
            return self.base_price + feature_cost
        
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
