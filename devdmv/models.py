from django.db import models
from django.contrib.auth.models import Group
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.utils.text import slugify
import uuid
import os
from datetime import datetime, timedelta
from .choices import COUNTRY_CHOICES, STATE_CHOICES, OCCUPATION_CHOICES, JOB_CHOICES, MESSAGE_STATUS_CHOICES, PROJECT_STATUS_CHOICES, CATEGORY_CHOICES, NOTIFICATION_STATUS_CHOICES, WEB_PLATFORM_CHOICES
from .utils import compress_image

def get_profile_image_upload_path(instance, filename):
    now = timezone.now()
    return f'user_images/{instance.username}/{now.year}/{now.month:02d}/{filename}'

def get_project_image_upload_path(instance, filename):
    return f'project_images/{instance.project.uuid}/{filename}'

def get_category_image_upload_path(instance, filename):
    return f'category_images/{instance.slug}/{filename}'


def get_template_featured_image_upload_path(instance, filename):
    return f'default_images/featured_images/{filename}'

def get_template_image_upload_path(instance, filename):
    now = timezone.now()
    return f'template_images/{now.year}/{now.month:02d}/{filename}'

def get_template_file_upload_path(instance, filename):
    now = timezone.now()
    return f'template_files/{now.year}/{now.month:02d}/{filename}'


class TimestampAbstract(models.Model):
    created_date = models.DateTimeField(auto_now_add=True, help_text="Date and time when the record was created.")
    updated_date = models.DateTimeField(auto_now=True, help_text="Date and time when the record was last updated.")

    class Meta:
        abstract = True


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
    preferred_contact_method = models.CharField(max_length=20, blank=True, help_text="User's preferred method of contact.")
    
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

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.groups.exists():
            free_group, created = Group.objects.get_or_create(name='free')
            self.groups.add(free_group)
            notification_message = f"Account with email address {self.email} has been created."
            Notification.objects.create(user=self, message=notification_message, notification_type='system', sender='DevDMV.com')
        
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
        super().save(*args, **kwargs)
        notification_message = f"New message has been sent in the <a href='/chat' class='text-success'>Chat</a>."
        Notification.objects.create(user=self.sender, message=notification_message, notification_type='system', sender='DevDMV.com')

    class Meta:
        db_table = 'message'
        managed = True
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'


### User Project Models ###
class Template(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the template.")
    name = models.CharField(max_length=255, help_text="The name of the template.")
    description = models.TextField(blank=True, null=True, help_text="A brief description of the template.")
    template_file = models.FileField(upload_to=get_template_file_upload_path, blank=False, null=False, help_text="The file containing the template.")
    featured_image = models.ImageField(upload_to=get_template_featured_image_upload_path, blank=True, null=True, default='default_images/default-template-image.png', help_text="The featured image representing the template.")
    web_platform = models.CharField(max_length=50, choices=WEB_PLATFORM_CHOICES, help_text="The web platform this template is designed for.")
    is_premium = models.BooleanField(default=False, help_text="Indicates if the template is premium.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the template is active.")
    additional_images = models.ManyToManyField('TemplateImage', related_name='templates', blank=True, help_text="Additional images for the template.")

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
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
        

class Category(TimestampAbstract):
    slug = models.SlugField(max_length=255, unique=True, blank=True, help_text="Unique slug for the category.")
    name = models.CharField(max_length=255, null=True, help_text="The name of the category.")
    description = models.TextField(blank=True, null=True, help_text="A brief description of the category.")
    use_case = models.TextField(blank=True, null=True, help_text="The primary use cases for this category.")
    featured_image = models.ImageField(upload_to=get_category_image_upload_path, blank=True, default='default_images/default-category-image.png', help_text="The featured image representing the category.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the category is active.")
    recommended_templates = models.ManyToManyField('Template', related_name='categories', blank=True, help_text="Templates recommended for this category.")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        db_table = 'project_category'
        managed = True
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['slug']),
        ]

class ProjectFeature(models.Model):
    #uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the project feature.")
    name = models.CharField(max_length=255, unique=True, help_text="Name of the feature or add-on.")
    description = models.TextField(help_text="Brief description of what the feature does.")
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00, help_text="Price of the feature (if applicable).")
    category = models.CharField(max_length=255, blank=True, null=True, help_text="Category of the feature (e.g., design, functionality).")
    order = models.PositiveIntegerField(default=0, help_text="Order of this feature in the list.")
    is_enabled = models.BooleanField(default=False, help_text="Is this feature enabled for the project?")
    is_active = models.BooleanField(default=True, help_text="Indicates if the features is currently available for sale.")

    def __str__(self):
        return self.name
    
    class Meta:
        db_table = 'project_feature'
        managed = True
        verbose_name = 'Project Feature'
        verbose_name_plural = 'Project Features'


        
class Project(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, help_text="Unique identifier for the project.")
    project_name = models.CharField(max_length=255, help_text="Name of the project.")
    description = models.TextField(blank=True, null=True, help_text="Detailed description of the project.")
    status = models.CharField(max_length=25, choices=PROJECT_STATUS_CHOICES, default='draft', help_text="Current status of the project.")

    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_projects', help_text="Owner of the project.")
    subscription_plan = models.ForeignKey('UserSubscription', on_delete=models.SET_NULL, null=True, blank=True, help_text="Subscription plan associated with the project.")
    
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects', help_text="Category of the project.")
    template = models.ForeignKey(Template, on_delete=models.SET_NULL, null=True, blank=True, related_name='projects_using_template', help_text="Template used for the project.")
    platform = models.CharField(max_length=255, choices=WEB_PLATFORM_CHOICES, null=True, blank=True, help_text="Platform used for this project.")
    domain = models.CharField(max_length=255, blank=True, null=True, help_text="Domain used for the project, if any.")
    
    features = models.ManyToManyField(ProjectFeature, blank=True, help_text="Features selected for the website.")
    custom_features = models.TextField(blank=True, null=True, help_text="Any custom features specified by the user.")

    organization_type = models.CharField(max_length=25, blank=True, null=True, help_text="Type of organization (if applicable).")
    organization_name = models.CharField(max_length=255, blank=True, null=True, help_text="Name of the organization (if applicable).")
    organization_industry = models.CharField(max_length=255, blank=True, null=True, help_text="Industry of the organization (if applicable).")
    
    organization_address = models.CharField(max_length=512, blank=True, null=True, help_text="Address of the organization (if applicable).")
    organization_fulladdress = models.JSONField(blank=True, null=True, help_text="Full address of the organization (if applicable).")
    
    organization_email = models.EmailField(max_length=255, help_text="Email address for project contact.")
    organization_phone = models.CharField(max_length=20, blank=True, null=True, help_text="Phone number for project contact (optional).")
    organization_url = models.URLField(max_length=255, blank=True, null=True, help_text="Website URL for the organization (if applicable).")
    
    server_location = models.CharField(max_length=255, blank=True, null=True, help_text="Location of the server for the project.")
    server_ram = models.CharField(max_length=10, blank=True, null=True, help_text="Amount of RAM required for the server.")
    server_cpu = models.CharField(max_length=10, blank=True, null=True, help_text="Number of CPU cores required for the server.")
    server_ssd = models.CharField(max_length=10, blank=True, null=True, help_text="SSD storage required for the server.")
    server_bandwidth = models.CharField(max_length=10, blank=True, null=True, help_text="Bandwidth required for the server.")
    server_os = models.CharField(max_length=255, blank=True, null=True, help_text="Operating system required for the server.")
    
    published_date = models.DateTimeField(blank=True, null=True, help_text="Date the project was published.")
    featured_image = models.ImageField(upload_to=get_project_image_upload_path, blank=True, null=True, default='default_images/default-project-image.png', help_text="Featured image for the project.")

    views = models.PositiveIntegerField(default=0, help_text="Number of views this project has received.")
    likes = models.PositiveIntegerField(default=0, help_text="Number of likes this project has received.")
    share_count = models.PositiveIntegerField(default=0, help_text="Number of times this project has been shared.")
    is_active = models.BooleanField(default=True, help_text="Is the project active?")

    def __str__(self):
        return self.project_name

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
        super().save(*args, **kwargs)
        # Log activity and notify
        user_activity_action_details = f"A new app '{self.project_name}' has been submitted by {self.owner}"
        UserActivity.objects.create(user=self.owner, performed_action="New App", performed_action_details=user_activity_action_details, performed_by=self.owner)
        notification_message = f"<span class='text-success'>Congratulations!</span> You have launched a new app: <a href='/apps/{self.uuid}' class='text-success'>{self.project_name}</a>."
        Notification.objects.create(user=self.owner, message=notification_message, notification_type='system', sender='DevDMV.com')

    class Meta:
        ordering = ['-published_date']
        indexes = [
            models.Index(fields=['status', 'published_date']),
            models.Index(fields=['project_name']),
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
        return self.updated_at >= timezone.now() - timedelta(hours=24)

    def has_discount(self):
        """Check if there are any available coupons."""
        return bool(self.coupons)

    class Meta:
        db_table = "project_domain_pricing"
        managed = True
        verbose_name = "Domain Pricing"
        verbose_name_plural = "Domain Pricing"



### User Subscription Models ###
class UserSubscription(TimestampAbstract):
    BASIC = 'basic'
    PRO = 'pro'
    ENTERPRISE = 'enterprise'

    SUBSCRIPTION_CHOICES = [
        (BASIC, 'Basic'),
        (PRO, 'Pro'),
        (ENTERPRISE, 'Enterprise'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription', help_text="The user who owns this subscription.")
    subscription_plan = models.CharField(max_length=20, choices=SUBSCRIPTION_CHOICES, default=BASIC, help_text="The subscription plan selected by the user.")
    features = models.JSONField(help_text="A JSON field to store a list of features for flexibility.")
    
    stripe_subscription_id = models.CharField(max_length=255, blank=True, null=True, help_text="Stripe subscription ID for this subscription.")
    payment_status = models.CharField(max_length=20, choices=[
        ('active', 'Active'),
        ('canceled', 'Canceled'),
        ('past_due', 'Past Due'),
        ('incomplete', 'Incomplete'),
    ], default='active', help_text="Current payment status of the subscription.")
    
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], help_text="Price of the subscription.")
    
    subscription_start_date = models.DateTimeField(blank=True, null=True, help_text="Date when the subscription starts.")
    subscription_end_date = models.DateTimeField(blank=True, null=True, help_text="Date when the subscription ends.")
    is_active = models.BooleanField(default=True, help_text="Indicates if the subscription is currently active.")

    def __str__(self):
        return f"{self.user.username} - {self.get_subscription_plan_display()}"

    def is_active(self):
        """Check if the subscription is currently active based on end date."""
        return self.subscription_end_date and self.subscription_end_date > timezone.now()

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
        self.subscription_end_date = timezone.now()
        self.save()

    class Meta:
        db_table = 'user_subscription'
        verbose_name = 'User Subscription'
        verbose_name_plural = 'User Subscriptions'
