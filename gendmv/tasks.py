from django.conf import settings
from django.core.mail import EmailMessage, EmailMultiAlternatives
from django.core.cache import cache
from django.template.loader import render_to_string

from celery import shared_task
from openai import OpenAI, APIConnectionError, RateLimitError, APIStatusError
import geoip2.database
import requests
import json
import os

from .choices import PORKBUN_TLD_CHOICES
from .token_helper import token_counter
from .validator import limit_characters
from .api_calls import DomainChecker
from .utils import get_user_chat_history

################### GeoLite2-City Location Detection ##################### 
@shared_task
def detect_location_by_ip(ip_address):
    if settings.DEBUG == 0:
        try:
            # Get the absolute path to the GeoLite2-City.mmdb file
            base_dir = '/home/gendmv-dev/htdocs/gendmv.com/'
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
        
        
################### EMAILS ##################### 
@shared_task
def send_verification_email(user_email, user_full_name, uid, token, domain):
    """Send verification email to newly created user."""

    mail_subject = 'Activate your account'

    # Render the HTML content for the email
    html_content = render_to_string('emails/email_verification.html', {
        'user_full_name': user_full_name,
        'domain': domain,
        'uid': uid,
        'token': token,
    })

    # Use EmailMultiAlternatives for sending HTML email
    email = EmailMultiAlternatives(
        subject=mail_subject,
        body=html_content,  # Plain text body (optional, can also be left empty)
        to=[user_email]
    )

    # Attach the HTML content
    email.attach_alternative(html_content, "text/html")
    
    # Send the email
    email.send()  # django-anymail will handle sending via SendGrid


@shared_task
def send_password_reset_email(user_email, user_full_name, uid, token, domain):
    """Send a password reset email to the user."""

    mail_subject = 'Reset your password'

    # Render the HTML content for the email
    html_content = render_to_string('emails/password_reset_email.html', {
        'user_full_name': user_full_name,
        'domain': domain,
        'uid': uid,
        'token': token,
    })

    # Use EmailMultiAlternatives for sending HTML email
    email = EmailMultiAlternatives(
        subject=mail_subject,
        body=html_content,  # Plain text body (optional, can also be left empty)
        to=[user_email]
    )

    # Attach the HTML content
    email.attach_alternative(html_content, "text/html")
    
    # Send the email
    email.send()

@shared_task
def send_custom_email(subject, message, recipient_list):
    """Send a custom email."""
    email = EmailMessage(subject, message, to=recipient_list)
    email.send()
    
    
################### TELEGRAM ##################### 
@shared_task
def send_telegram_message(chat_id, text):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text
    }
    requests.post(url, json=payload)
    
    
################### OPEN AI #####################  
def load_initial_instructions():
    if settings.DEBUG:
        instructions_file = os.path.join(settings.BASE_DIR, 'openai_instructions.txt')
    else:
        base_dir = '/home/gendmv-dev/htdocs/gendmv.com/'
        instructions_file = os.path.join(base_dir, 'openai_instructions.txt')
        
    with open(instructions_file, 'r') as file:
        initial_instructions = file.read().strip()
    return initial_instructions

@shared_task
def generate_ai_response(user, chat_obj, user_input_text, max_tokens_limit):
    # Load initial instructions
    initial_instructions = load_initial_instructions()

  # Get the chat history
    messages = chat_obj.messages.all().order_by('created_date')
    chat_history = []
    for msg in messages:
        role = 'user' if msg.sender == user else 'assistant'
        chat_history.append({'role': role, 'content': msg.content.replace('\n', ' ')})

    # Add the user's current message
    chat_history.append({'role': 'user', 'content': user_input_text})

    # Combine initial instructions and chat history
    conversation = [{'role': 'system', 'content': initial_instructions}] + chat_history

    # Count tokens in the current string
    prompt = json.dumps(conversation)
    counted_tokens = token_counter(prompt, "gpt-3.5-turbo")
    
    if counted_tokens <= max_tokens_limit:
        client = OpenAI(api_key=settings.OPENAI_KEY)
        try:
            response = client.chat.completions.create(
            model='gpt-3.5-turbo',
            messages=conversation,
            max_tokens=max_tokens_limit,
            )
            response_data = response.choices[0].message.content
            print(response_data)
            return response_data
        except APIConnectionError as e:
            print(f"Error generating AI response: {e}")
        except RateLimitError as e:
            print(f"Error generating AI response: {e}")
        except APIStatusError as e:
            print(f"Error generating AI response: {e}")
        except:
            print("uncaught")
    return None


@shared_task
def check_domain_availability(provided_domain, tld_offset):
    # Get the corresponding TLDs based on the offset
    available_domains = []
    selected_tlds = PORKBUN_TLD_CHOICES[tld_offset:tld_offset + 4]

    for tld_data in selected_tlds:
        available_domains.append({
            "domain_name": f"{provided_domain}{tld_data['tld']}",
            "rank": tld_data["rank"],
            "tld": tld_data["tld"],
            "description": tld_data["description"]
        })

    domain_checker = DomainChecker(
        [domain["domain_name"] for domain in available_domains],
        starting_index=tld_offset + 1
    )

    checked_domains = domain_checker.process_domains()

    # Merge additional TLD data with results
    for domain in checked_domains:
        for tld_data in selected_tlds:
            if domain["domain_name"].endswith(tld_data["tld"]):
                domain["rank"] = tld_data["rank"]
                domain["tld"] = tld_data["tld"]
                domain["description"] = tld_data["description"]
    print(checked_domains)
    return checked_domains

@shared_task
def cache_chat_messages(user_id):
    """
    Fetches the user's chat history and stores it in the cache.
    """
    from gendmv.models import User
    
    try:
        # Get the user object from the user_id
        user = User.objects.get(id=user_id)
        # Fetch the user's updated chat history
        chat_history = list(json.dumps(get_user_chat_history(user)))
        # Cache the chat messages for 50 seconds
        cache_key = f"chat_history_{user_id}"
        cache.set(cache_key, chat_history, timeout=50)
    except User.DoesNotExist:
        # Handle case where user doesn't exist
        print(f"User with id {user_id} does not exist")
        return