from django.conf import settings
import string
import random
import geoip2.database
import os
from django.utils.timesince import timesince
from django.utils import timezone

def generate_notifications_history(user_obj, user_notifications_obj):
    notifications_list = []
   
    for notification in user_notifications_obj:
        record = {}
        record['uuid'] = str(notification.uuid)
        record['image'] = '/media/system-logo.png'
    
        record['created_date'] = str(notification.created_date.strftime("%B %d, %Y"))
        record['time'] =  str(notification.created_date.strftime("%I:%M %p"))
        record['notification_type'] = str(notification.notification_type.title())
        record['sender'] = str(notification.sender)
        record['message'] = str(notification.message)
        record['status'] = notification.status
        """ 
        if notification.status == 'new':
            record['status'] = '<span class="badge bg-success">New</span>'
        elif notification.status == 'read':
            record['status'] = '<span class="badge bg-dark">Read</span>'
        elif notification.status == 'dismissed':
            record['status'] = '<span class="badge bg-warning">Dismissed</span>'
        else:
            record['status'] = '<span class="badge bg-danger">N/A</span>'
        """
        time_ago = timesince(notification.created_date, timezone.now())
        
        record['time_ago'] = f'{str(time_ago)} ago'
        notifications_list.append(record)
    return notifications_list

def generate_username(first_name, last_name):
    # Remove any leading or trailing whitespace
    first_name = first_name.strip()
    last_name = last_name.strip()

    # Convert first and last name to lowercase
    first_name = first_name.lower()
    last_name = last_name.lower()

    # Remove any non-alphanumeric characters from the names
    allowed_chars = string.ascii_lowercase + string.digits
    first_name = ''.join(c for c in first_name if c.isalnum())
    last_name = ''.join(c for c in last_name if c.isalnum())

    # Combine the first and last name with an underscore
    username = first_name + '_' + last_name + '_'

    # Add a random string of characters at the end of the username to make it unique
    random_chars = ''.join(random.choices(allowed_chars, k=4))
    username += random_chars

    return username

def detect_location_by_ip(ip_address):
    if settings.DEBUG == 0:
        try:
            # Get the absolute path to the GeoLite2-City.mmdb file
            base_dir = '/home/devdmv-dev/htdocs/devdmv.com/'
            mmdb_file = os.path.join(base_dir, 'GeoLite2-City.mmdb')
            
            # Check if the file exists
            if not os.path.exists(mmdb_file):
                print(f"Error: File '{mmdb_file}' not found")
                return None
            
            # Open the GeoLite2 database
            reader = geoip2.database.Reader(mmdb_file)
            
            # Get the location details
            response = reader.city(ip_address)
            continent = response.continent
            country = response.country.name
            country_short = response.country.iso_code 
            state = response.subdivisions.most_specific.name
            state_short = response.subdivisions.most_specific.iso_code
            city = response.city.name
            zipcode = response.postal.code
            network = response.traits.network
            
            latitude = response.location.latitude
            longitude = response.location.longitude

            location = {
                "ip_address": ip_address,
                "continent": continent,
                "country": country,
                "country_short": country_short,
                "state": state,
                "state_short": state_short,
                "city": city,
                "zipcode": zipcode,
                "latitude": float(latitude) if latitude else None,  # Ensure it's a float
                "longitude": float(longitude) if longitude else None,  # Ensure it's a float
                "network": network,
            }

            # Close the reader
            reader.close()

            return location

        except geoip2.errors.AddressNotFoundError:
            print("Location not found for the provided IP address")
            return None
        except Exception as e:
            print(f"An error occurred: {e}")
            return None
