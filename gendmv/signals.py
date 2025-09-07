"""
Django signals for GenDMV application
Handles automatic actions on model changes and user events
"""
from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, pre_save
from django.dispatch import Signal
from django.db.models.signals import post_migrate
from django.core.files.base import ContentFile
from django.contrib.auth.models import Group
from django.utils import timezone
from django.conf import settings
import logging

from .models import User, IPAddress, Notification, Project, UserSubscription
from .utils import compress_image
from .tasks import detect_location_by_ip

# Import email service functions
try:
    from .email_service import (
        send_welcome_email,
        send_project_created_email,
        send_project_submitted_email,
        send_security_alert,
        email_service
    )
    EMAIL_SERVICE_AVAILABLE = True
except ImportError:
    EMAIL_SERVICE_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("Email service not available - emails will not be sent")

logger = logging.getLogger(__name__)

# Define custom signals
user_signed_in = Signal()


@receiver(post_save, sender=User)
def user_post_save_handler(sender, instance, created, **kwargs):
    """Handle user creation and updates"""
    if created:
        # Send welcome email to new users
        if EMAIL_SERVICE_AVAILABLE:
            try:
                send_welcome_email(instance)
                logger.info(f"Welcome email sent to new user: {instance.email}")
            except Exception as e:
                logger.error(f"Failed to send welcome email to {instance.email}: {str(e)}")
                # Create a notification as fallback if email fails
                try:
                    instance.create_notification(
                        'system',
                        'Welcome to GenDMV!',
                        'Welcome to GenDMV! Your account has been successfully created. Start exploring our platform.',
                        link="/dashboard/"
                    )
                except Exception as notification_error:
                    logger.error(f"Failed to create welcome notification: {str(notification_error)}")


@receiver(post_save, sender=Project)
def project_post_save_handler(sender, instance, created, **kwargs):
    """Handle project creation and status changes"""
    if created:
        # Create notification for project creation
        instance.create_notification(
            'project',
            'Project Created',
            f"New project '{instance.project_name}' has been created. Track its progress.",
            link=f"/projects/{instance.uuid}/"
        )
        
        # Send project created email
        if EMAIL_SERVICE_AVAILABLE:
            try:
                send_project_created_email(instance)
                logger.info(f"Project created email sent for project: {instance.uuid}")
            except Exception as e:
                logger.error(f"Failed to send project created email for {instance.uuid}: {str(e)}")
    
    else:
        # Check for status changes
        try:
            # Get the previous state from database
            old_instance = Project.objects.get(pk=instance.pk)
            
            # Project submitted (status changed to submitted/under_review)
            if (old_instance.status != instance.status and 
                instance.status in ['submitted', 'under_review']):
                
                instance.create_notification(
                    'project',
                    'Project Submitted',
                    f"Project '{instance.project_name}' has been submitted for review.",
                    link=f"/projects/{instance.uuid}/"
                )
                
                if EMAIL_SERVICE_AVAILABLE:
                    try:
                        send_project_submitted_email(instance)
                        logger.info(f"Project submitted email sent for project: {instance.uuid}")
                    except Exception as e:
                        logger.error(f"Failed to send project submitted email for {instance.uuid}: {str(e)}")
            
            # Project completed
            elif (old_instance.status != instance.status and 
                  instance.status == 'completed'):
                
                instance.create_notification(
                    'project',
                    'Project Completed',
                    f"Your project '{instance.project_name}' has been completed successfully!",
                    link=f"/projects/{instance.uuid}/"
                )
                
                if EMAIL_SERVICE_AVAILABLE:
                    try:
                        email_service.send_project_notification(
                            instance,
                            'completion',
                            'Your project has been completed successfully!'
                        )
                        logger.info(f"Project completed email sent for project: {instance.uuid}")
                    except Exception as e:
                        logger.error(f"Failed to send project completed email for {instance.uuid}: {str(e)}")
            
            # Project milestone reached (if generation_status changed to completed)
            elif (old_instance.generation_status != instance.generation_status and 
                  instance.generation_status == 'completed'):
                
                instance.create_notification(
                    'project',
                    'Project Generation Complete',
                    f"Your project '{instance.project_name}' has been successfully generated and is ready for review!",
                    link=f"/projects/{instance.uuid}/"
                )
                
                if EMAIL_SERVICE_AVAILABLE:
                    try:
                        email_service.send_project_notification(
                            instance,
                            'milestone_reached',
                            'Your project has been successfully generated and is ready for review!',
                            milestone_title='Project Generation Complete'
                        )
                        logger.info(f"Project generation completed email sent for project: {instance.uuid}")
                    except Exception as e:
                        logger.error(f"Failed to send project generation email for {instance.uuid}: {str(e)}")
                        
        except Project.DoesNotExist:
            # This shouldn't happen in normal circumstances
            logger.warning(f"Could not find previous instance of project {instance.pk} for comparison")
        except Exception as e:
            logger.error(f"Error in project status change handler: {str(e)}")


@receiver(post_save, sender=UserSubscription)
def subscription_post_save_handler(sender, instance, created, **kwargs):
    """Handle subscription changes"""
    if created:
        # Create notification for new subscription
        instance.user.create_notification(
            'subscription',
            'Subscription Activated',
            f"Your {instance.get_subscription_plan_display()} subscription has been activated.",
            link="/subscription/"
        )
        
        # Send subscription confirmation email
        if EMAIL_SERVICE_AVAILABLE:
            try:
                context = {
                    'user': instance.user,
                    'subscription': instance,
                    'plan_name': instance.get_subscription_plan_display(),
                    'billing_cycle': instance.get_billing_cycle_display(),
                    'total_price': instance.total_price,
                    'renewal_date': instance.renewal_date,
                }
                email_service.create_email(
                    'subscription_notification',
                    instance.user,
                    context,
                    priority='high'
                )
                logger.info(f"Subscription confirmation email sent to: {instance.user.email}")
            except Exception as e:
                logger.error(f"Failed to send subscription confirmation email: {str(e)}")


@receiver(user_logged_in, sender=get_user_model())
def log_user_ip(sender, user, request, **kwargs):
    """Handle user login and IP tracking"""
    ip_address = get_client_ip(request)
    user_agent = request.META.get('HTTP_USER_AGENT', '')
    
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
            
            # Send security alert for new IP addresses
            #if EMAIL_SERVICE_AVAILABLE and getattr(settings, 'SEND_LOGIN_ALERTS', True):
            #    try:
            #        send_security_alert(
            #            user,
            #            'login_success',
            #            {
            #                'ip_address': ip_address,
            #                'location': f"{ip_record.city}, {ip_record.state}" if ip_record.city else "Unknown",
            #                'device_info': parse_user_agent(user_agent),
            #                'browser_info': parse_user_agent(user_agent),
            #                'os_info': parse_user_agent(user_agent),
            #                'event_time': timezone.now(),
            #            }
            #        )
            #        logger.info(f"Security alert sent for new login from {ip_address}")
            #    except Exception as e:
           #         logger.error(f"Failed to send security alert: {str(e)}")

            # Create notification for new location sign-in
            if ip_record.city and ip_record.country:  # Only notify if location data exists
                user.create_notification(
                    'security',
                    'New Sign-in Location',
                    f"New sign-in detected from {ip_record.city}, {ip_record.country}. If this wasn't you, secure your account immediately.",
                    link="/security/"
                )

        # Update user's last activity
        user.update_activity()
        
    except Exception as e:
        logger.error(f"Error in log_user_ip: {str(e)}")


@receiver(user_login_failed)
def user_login_failed_handler(sender, credentials, request, **kwargs):
    """Handle failed login attempts"""
    try:
        email = credentials.get('username')  # Assuming username is email
        if not email:
            return
            
        ip_address = get_client_ip(request)
        
        # Try to find the user
        try:
            user = User.objects.get(email=email)
            
            # Send security alert for failed login attempts
            if EMAIL_SERVICE_AVAILABLE:
                send_security_alert(
                    user,
                    'login_failed',
                    {
                        'ip_address': ip_address,
                        'event_time': timezone.now(),
                        'attempt_count': get_recent_failed_attempts(email, ip_address),
                    }
                )
                
        except User.DoesNotExist:
            # Log the attempt but don't send email for non-existent users
            logger.warning(f"Failed login attempt for non-existent email: {email}")
            
    except Exception as e:
        logger.error(f"Error in user_login_failed_handler: {str(e)}")


@receiver(post_save, sender=get_user_model())
def compress_image_signal(sender, instance, created, **kwargs):
    """Handle image compression for user profile pictures"""
    if instance.profile_picture and instance.profile_picture != 'default_images/face_images/default-user-image.png':
        try:
            # Only compress if the image exists and has changed
            if created:
                # For new users, compress the image
                compressed_result = compress_image(instance.profile_picture)
                if compressed_result:
                    instance.profile_picture.save(
                        instance.profile_picture.name,
                        ContentFile(compressed_result.read()),
                        save=False
                    )
                    instance.save(update_fields=['profile_picture'])
            else:
                # For existing users, check if image changed
                try:
                    old_instance = User.objects.get(pk=instance.pk)
                    if instance.profile_picture != old_instance.profile_picture:
                        compressed_result = compress_image(instance.profile_picture)
                        if compressed_result:
                            instance.profile_picture.save(
                                instance.profile_picture.name,
                                ContentFile(compressed_result.read()),
                                save=False
                            )
                            instance.save(update_fields=['profile_picture'])
                except User.DoesNotExist:
                    logger.warning(f"Could not find previous instance of user {instance.pk} for image comparison")
                    
        except Exception as e:
            logger.error(f"Error compressing image for user {instance.id}: {str(e)}")
            # Continue without compression if there's an error


@receiver(post_save, sender=Project)
def update_project_progress(sender, instance, **kwargs):
    """Handle project progress updates and notifications"""
    if instance.generation_status == 'building' and instance.completion_progress < 100.0:
        try:
            # Dynamic increment (could be passed via signal kwargs or a model field)
            increment = kwargs.get('progress_increment', 10.0)
            instance.completion_progress = min(instance.completion_progress + increment, 100.0)
            instance.save(update_fields=['completion_progress'])

            # Notify on milestones
            if instance.completion_progress >= 100.0:
                instance.create_notification(
                    'project',
                    'Project Fully Generated',
                    f"Your project '{instance.project_name}' is now fully generated!",
                    link=f"/project/{instance.uuid}/"
                )
            elif instance.completion_progress % 25 == 0:  # Notify at 25%, 50%, 75%
                instance.create_notification(
                    'project',
                    'Progress Update',
                    f"Progress update: '{instance.project_name}' is {instance.completion_progress}% complete.",
                    link=f"/project/{instance.uuid}/"
                )
        except Exception as e:
            logger.error(f"Error updating project progress for project {instance.id}: {str(e)}")


def get_client_ip(request):
    """Extract client IP from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def parse_user_agent(user_agent_string):
    """Parse user agent string to extract device info"""
    try:
        if 'Mobile' in user_agent_string:
            device_type = 'Mobile'
        elif 'Tablet' in user_agent_string:
            device_type = 'Tablet'
        else:
            device_type = 'Desktop'
            
        # Extract browser info
        if 'Chrome' in user_agent_string:
            browser = 'Chrome'
        elif 'Firefox' in user_agent_string:
            browser = 'Firefox'
        elif 'Safari' in user_agent_string and 'Chrome' not in user_agent_string:
            browser = 'Safari'
        elif 'Edge' in user_agent_string:
            browser = 'Edge'
        else:
            browser = 'Unknown'
            
        return f"{browser} on {device_type}"
        
    except:
        return "Unknown device"


def get_recent_failed_attempts(email, ip_address, hours=24):
    """Count recent failed login attempts"""
    try:
        from datetime import timedelta
        from .models import UserActivityLog
        
        since = timezone.now() - timedelta(hours=hours)
        
        # Count failed attempts from this IP
        count = UserActivityLog.objects.filter(
            created_date__gte=since,
            event_type='login_failed',
            ip_address=ip_address
        ).count()
        
        return count
        
    except:
        return 1  # Default to 1 if we can't count