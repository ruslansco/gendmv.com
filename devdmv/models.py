from django.db import models
from django.contrib.auth.models import Group
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
import uuid
from .choices import COUNTRY_CHOICES, STATE_CHOICES, STATUS_CHOICES, OCCUPATION_CHOICES, JOB_CHOICES

        
def get_profile_pic_upload_path(instance, filename):
    return f"profile_pics/{instance.user.username}/{filename}"

def get_chat_pic_upload_path(instance, filename):
    return f"chat_pics/{instance.chat.username}/{filename}"

def get_image_upload_path(instance, filename):
    return f"article_images/{instance.article.uuid}/{uuid.uuid4()}/{filename}"

# Create your models here.
class TimestampAbstract(models.Model):
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class User(AbstractUser):
    updated_date = models.DateTimeField(auto_now=True)
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    full_name = models.CharField(max_length=255, blank=True)
    phone_number = models.CharField(max_length=17, blank=True, null=True)
    
    profile_picture = models.ImageField(upload_to=get_profile_pic_upload_path, blank=True, default='ai-avatar.jpeg')
    date_of_birth = models.DateField(blank=True, null=True)
    
    city = models.CharField(max_length=255, blank=True, null=True)
    state = models.CharField(max_length=2, choices=STATE_CHOICES, blank=True, null=True)
    country = models.CharField(max_length=2, choices=COUNTRY_CHOICES, blank=True, null=True)
    zipcode = models.CharField(max_length=10, blank=True, null=True)
    
    website = models.URLField(blank=True, null=True)
    preferred_contact_method = models.CharField(max_length=20, blank=True)
    
    is_email_verified = models.BooleanField(default=False)
    is_phone_verified = models.BooleanField(default=False)

    job = models.CharField(max_length=255, choices=JOB_CHOICES, blank=True, null=True)
    job_occupation = models.CharField(max_length=255, choices=OCCUPATION_CHOICES, blank=True, null=True)
    other_job = models.CharField(max_length=255, blank=True, null=True)
    other_job_occupation = models.CharField(max_length=255, blank=True, null=True)
    work_place = models.CharField(max_length=255, blank=True, null=True)
    
    linkedin_url = models.URLField(blank=True, null=True)
    twitter_url = models.URLField(blank=True, null=True)
    facebook_url = models.URLField(blank=True, null=True)
    github_url = models.URLField(blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    
    last_activity = models.DateTimeField(default=timezone.now)
    last_seen = models.DateTimeField(blank=True, null=True)
    
    def __str__(self):
        return self.username
    
    class Meta:
        db_table = 'auth_user'
        managed = True

    # Methods
    def get_group_name(self):
        """
        Returns the name of the user's group.
        """
        groups = self.groups.all()
        if groups.exists():
            return groups.first().name
        return 'No group'

    def has_group(self, group_name):
        """
        Checks if the user belongs to a specific group.
        """
        return self.groups.filter(name=group_name).exists()
    
    def update_activity(self):
        """
        Save last activity using middleware
        """
        self.last_activity = timezone.now()
        self.save()
        
    def address(self):
        """
        Returns the address composed of city, state, zipcode, and country.
        """
        parts = [self.city, self.state, self.zipcode, self.country]
        return ", ".join(part for part in parts if part)
    
    # Overrides
    def save(self, *args, **kwargs):
        # If the user selects 'other' job or job_occupation, store the user-defined values
        if self.job != 'other_job_choice':
            self.other_job = None
        if self.job_occupation != 'other_job_occupation':
            self.other_job_occupation = None
            
        super().save(*args, **kwargs)
        # If user is not already assigned to a group
        if not self.groups.exists():
            # Get or create the 'free' group
            free_group, created = Group.objects.get_or_create(name='free')
            self.groups.add(free_group)

            # Create a notification record for new user accounts
            notification_message = f"Account with email address {self.email} has been created."
            Notification.objects.create(user=self, message=notification_message, notification_type='system', sender='devdmv-system')

class IPAddress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ip_addresses')
    ip_address = models.GenericIPAddressField()
    
    continent = models.CharField(max_length=1000, null=True, blank=True)
    country = models.CharField(max_length=1000, null=True, blank=True)
    country_short = models.CharField(max_length=50, null=True, blank=True)
    state = models.CharField(max_length=1000, null=True, blank=True)
    state_short = models.CharField(max_length=50, null=True, blank=True)
    city = models.CharField(max_length=1000, null=True, blank=True)
    zipcode = models.CharField(max_length=1000, null=True, blank=True)
    network = models.CharField(max_length=1000, null=True, blank=True)

    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username

    class Meta:
        db_table = 'auth_iprecord'
        managed = True
        
class Notification(TimestampAbstract):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    notification_type = models.CharField(max_length=50, null=True, blank=True)
    sender = models.CharField(max_length=100, null=True)
    message = models.TextField(max_length=2500)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    def __str__(self):
        return f"{self.sender}: {self.message}"

    class Meta:
        db_table = 'auth_notification'
        managed = True

class Chat(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    creator = models.ForeignKey(User, on_delete=models.CASCADE, related_name='chats_created', null=True)
    participants = models.ManyToManyField(User, related_name='chats')
    name = models.CharField(max_length=255, blank=True, null=True)
    is_group_chat = models.BooleanField(default=False)
    is_ai_mode_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"Chat {self.uuid} by {self.creator}"

    class Meta:
        db_table = 'chat'
        managed = True
        
class Message(TimestampAbstract):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='messages_sent')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    is_edited = models.BooleanField(default=False)
    attachment = models.FileField(upload_to='attachments/', blank=True, null=True)
    reply_to = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True, related_name='replies')
    
    def __str__(self):
        return f"{self.sender.username}: {self.content[:20]}"
    
    class Meta:
        db_table = 'message'
        managed = True


""" 
class ChatDialogue(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    user_input_text = models.TextField()
    gpt_response_text = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    def __str__(self):
        return f"Dialogue {self.uuid}"

    class Meta:
        db_table = 'chat_dialogue'
        managed = True
        
class ChatDialogueRelationship(models.Model):
    chat = models.ForeignKey('Chat', on_delete=models.CASCADE)
    dialogue = models.ForeignKey('ChatDialogue', on_delete=models.CASCADE)
    created_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'chat_dialogue_relationship'
        managed = True

class Chat(TimestampAbstract):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    dialogue = models.ManyToManyField(ChatDialogue, through=ChatDialogueRelationship, related_name='chats')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name_ai = models.CharField(max_length=255, blank=True)
    pic_ai = models.ImageField(upload_to=get_chat_pic_upload_path, blank=True, default='chat_pics/placeholder.png')
    job_ai = models.CharField(max_length=155, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    def __str__(self):
        return f"Chat {self.uuid} by {self.user}"

    class Meta:
        db_table = 'chat'
        managed = True
"""