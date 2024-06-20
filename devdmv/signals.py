from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.dispatch import Signal
from django.db.models.signals import post_migrate

from django.contrib.auth.models import Group
from .models import User, IPAddress, Notification
from devdmv.utils import detect_location_by_ip
from django.db.models.signals import post_save

import logging

logger = logging.getLogger(__name__)

#logger.debug('This is a debug message')
#logger.info('This is an info message')
#logger.warning('This is a warning message')
#logger.error('This is an error message')
#logger.critical('This is a critical message')

@receiver(user_logged_in, sender=get_user_model())
def log_user_ip(sender, user, request, **kwargs):
    ip_address = request.META.get('REMOTE_ADDR')
    location = detect_location_by_ip(str(ip_address))

    if location:
        IPAddress.objects.create (
            user=user,
            ip_address=ip_address,
            continent=location['continent'],
            country=location['country'],
            country_short=location['country_short'],
            state=location['state'],
            state_short=location['state_short'],
            city=location['city'],
            zipcode=location['zipcode'],
            network=location['network'],
            latitude=float(location['latitude']),
            longitude=float(location['longitude']),
        )   

        # Create a notification message
        notification_message = f"New sign-in detected. Location: {location['city']}, {location['state']}, {location['country']}"
    else:
        IPAddress.objects.create(user=user, ip_address=ip_address)
        
        # Default notification message if location is not found
        notification_message = "New sign-in detected. Location information could not be determined."

    # Create a notification record for the user
    Notification.objects.create(
        user=user,
        message=notification_message,
        notification_type='system',
        sender='devdmv-system'
    )

# Define a custom signal
user_signed_in = Signal()

 