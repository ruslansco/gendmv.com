from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, pre_save
from django.dispatch import Signal
from django.db.models.signals import post_migrate
from django.core.files.base import ContentFile
from django.contrib.auth.models import Group

from .models import User, IPAddress, Notification, Project
from .utils import compress_image
from .tasks import detect_location_by_ip

import logging
logger = logging.getLogger(__name__)

@receiver(user_logged_in, sender=get_user_model())
def log_user_ip(sender, user, request, **kwargs):
    ip_address = request.META.get('REMOTE_ADDR')
    
    try:
        # Check for existing IP record
        ip_record = IPAddress.objects.filter(user=user, ip_address=ip_address).order_by('-created_date').first()
        if not ip_record:
            # Asynchronous IP detection
            result = detect_location_by_ip.delay(str(ip_address))
            location = result.get(timeout=2) if result.ready() else {}  # Brief wait, fallback to empty dict
            ip_record = IPAddress.objects.create(
                user=user,
                ip_address=ip_address,
                continent=location.get('continent'),
                country=location.get('country'),
                country_short=location.get('country_short'),
                state=location.get('state'),
                state_short=location.get('state_short'),
                city=location.get('city'),
                zipcode=location.get('zipcode'),
                network=location.get('network'),
                latitude=float(location.get('latitude', 0.0)) if location.get('latitude') else None,
                longitude=float(location.get('longitude', 0.0)) if location.get('longitude') else None,
            )

        # Notify user of new sign-in from a new location
        if ip_record.city and ip_record.country:  # Only notify if location data exists
            notification_message = (
                f"New sign-in detected from {ip_record.city}, {ip_record.country}. "
                f"If this wasn’t you, secure your account <a href='/security/' class='text-success'>here</a>."
            )
            Notification.objects.create(
                user=user,
                message=notification_message,
                notification_type='security',
                sender='DevDMV.com',
                link='/security/'
            )

    except Exception as e:
        logger.error(f"Error in log_user_ip for user {user.id}: {str(e)}")

# Define a custom signal
user_signed_in = Signal()

@receiver(post_save, sender=get_user_model())
def compress_image_signal(sender, instance, created, **kwargs):
    if instance.profile_picture and instance.profile_picture != 'default_images/face_images/default-user-image.png':
        try:
            # Only compress if the image exists and has changed
            old_instance = User.objects.get(pk=instance.pk) if not created else None
            if created or (old_instance and instance.profile_picture != old_instance.profile_picture):
                compressed_image_io = compress_image(instance.profile_picture)
                instance.profile_picture.save(
                    instance.profile_picture.name,
                    ContentFile(compressed_image_io.read()),
                    save=False
                )
                instance.save(update_fields=['profile_picture'])
        except Exception as e:
            logger.error(f"Error compressing image for user {instance.id}: {str(e)}")
 
# Define a custom signal
user_signed_in = Signal()


           
@receiver(post_save, sender=Project)
def update_project_progress(sender, instance, **kwargs):
    if instance.generation_status == 'building' and instance.completion_progress < 100.0:
        try:
            # Dynamic increment (could be passed via signal kwargs or a model field)
            increment = kwargs.get('progress_increment', 10.0)
            instance.completion_progress = min(instance.completion_progress + increment, 100.0)
            instance.save(update_fields=['completion_progress'])

            # Notify on milestones
            if instance.completion_progress >= 100.0:
                notification_message = (
                    f"Your project '<a href='/project/{instance.uuid}/' class='text-success'>{instance.project_name}</a>' "
                    f"is now fully generated!"
                )
                Notification.objects.create(
                    user=instance.owner,
                    message=notification_message,
                    notification_type='project',
                    sender='DevDMV.com',
                    link=f"/project/{instance.uuid}/"
                )
            elif instance.completion_progress % 25 == 0:  # Notify at 25%, 50%, 75%
                notification_message = (
                    f"Progress update: '<a href='/project/{instance.uuid}/' class='text-success'>{instance.project_name}</a>' "
                    f"is {instance.completion_progress}% complete."
                )
                Notification.objects.create(
                    user=instance.owner,
                    message=notification_message,
                    notification_type='project',
                    sender='DevDMV.com',
                    link=f"/project/{instance.uuid}/"
                )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error updating project progress for project {instance.id}: {str(e)}")