from django.conf import settings
from django.utils.timesince import timesince
from django.utils import timezone
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from datetime import timedelta
from openai import OpenAI
from faker import Faker
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
import os
import requests
import openai
import string
import json
import random
import geoip2.database
from .choices import DOMAIN_TLD_CHOICES
from .token_helper import token_counter
from .validator import limit_characters
from .api_calls import DomainChecker


fake = Faker()

def is_user_online(user):
    if not user.is_authenticated:
        return False
    now = timezone.now()
    return now - user.last_activity < timedelta(minutes=5)

def generate_notifications_history(user_obj, user_notifications_obj):
    notifications_list = []
   
    for notification in user_notifications_obj:
        record = {}
        record['uuid'] = str(notification.uuid)
        record['image'] = '/media/default_images/default-notification-image.png'
    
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
        elif notification.status == 'archived':
            record['status'] = '<span class="badge bg-warning">Archived</span>'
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

def generate_random_name(gender):
    if gender == 'female':
        # Generate a random name for chat_id using faker.
        random_name = f'{fake.name_female()}'
    if gender == 'male':
        # Generate a random name for chat_id using faker.
        random_name = f'{fake.name_male()}'
    return random_name

def generate_random_job():
    return f'{fake.job()}'

def random_face_picture(current_pics):
    # Get the list of files in the face_pics folder
    folder_path = os.listdir(os.path.join(settings.MEDIA_ROOT, "face_images"))
    # Extract the filenames from the current_pics list
    current_pics_list = [string.replace('/media/default_images/face_images/', '') for string in current_pics]

    if len(current_pics_list) < 1:
        # If current_pics_list is empty, choose a random file from the folder
        updated_folder_path_list = folder_path
    else:
        # Remove the common elements between folder_path and current_pics_list
        updated_folder_path_list = [x for x in folder_path if x not in current_pics_list]

    # Choose a random file from the updated_folder_path_list
    random_file = random.choice(updated_folder_path_list)
    # Determine the gender based on the filename
    gender = 'female' if 'female' in random_file else 'male'
    # Generate a random name based on the gender
    random_name = generate_random_name(gender)
    return random_name, f'default_images/face_images/{random_file}'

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

def get_random_support_user(exclude_users=[]):
    support_group = Group.objects.get(name='support')
    support_users = support_group.user_set.exclude(id__in=exclude_users)
    if support_users.exists():
        return random.choice(support_users)
    return None

def get_user_chat_history(user):
    current_user_history_list = []
    # Calculate the datetime for 24 hours ago
    last_24_hours = timezone.now() - timedelta(hours=24)
    # Filter chats updated within the last 24 hours
    chats = user.chats.filter(updated_date__gte=last_24_hours).prefetch_related('participants', 'messages').order_by('-updated_date')

    for chat in chats:
        participants = chat.participants.exclude(id=user.id)
        if not participants.exists():
            continue
        
        other_user = participants.first()
        messages = chat.messages.order_by('created_date')
        last_message = messages.last()
        # Determine the value for last_message_by
        if last_message:
            if last_message.sender == user:
                last_message_by = str(user.uuid)
            else:
                last_message_by = str(chat.uuid)
        else:
            last_message_by = str(chat.uuid)
            
        chat_history = {
            'chatId': str(chat.uuid),
            'userId': str(other_user.uuid),
            'name': other_user.full_name or other_user.username,
            'path': other_user.profile_picture.url if other_user.profile_picture else 'default-profile.png',
            'time': timezone.localtime(last_message.created_date).strftime('%I:%M %p') if last_message else '',
            'preview': last_message.content if last_message else '',
            'messages': [{
                'fromUserId': str(user.uuid if message.sender.uuid != user.uuid else other_user.uuid),
                'toUserId': str(message.sender.uuid),
                'text': message.content,
                'time': timezone.localtime(message.created_date).strftime('%I:%M%p') if message else '',
            } for message in messages],
            'active': is_user_online(other_user),  # Set the appropriate logic for active state if needed
            'is_ai_mode_active': chat.is_ai_mode_active,
            'last_message_by': last_message_by
        }
        current_user_history_list.append(chat_history)

    return current_user_history_list

def get_existing_categories(categories_obj):
    categories_list = []

    for category in categories_obj:
        categories_list.append({
            'slug': category.slug,
            'name': category.name,
            'description': category.description,
            'use_case': category.use_case,
            'featured_image': category.featured_image.url if category.featured_image else None,
            'recommended_templates': [template.name for template in category.recommended_templates.all()],
        })
    return categories_list

def get_existing_templates(templates_obj):
    templates_list = []
    
    for template in templates_obj:
        templates_list.append({
            'uuid': str(template.uuid),
            'name': template.name,
            'description': template.description,
            'featured_image': template.featured_image.url if template.featured_image else 'default-template.png',
            'web_platform': template.web_platform,
            'is_premium': template.is_premium,
            'additional_images': [image.image_path.url for image in template.additional_images.all()],
        })
    return templates_list

def get_existing_features(features_obj):
    features_list = []
    
    for feature in features_obj:
        features_list.append({
            'feature_category': feature.category,
            'name': feature.name,
            'description': feature.description,
            'price': feature.price,
            'order': feature.order,
            'is_enabled': feature.is_enabled,
        })
    return features_list

def load_initial_instructions():
    if settings.DEBUG:
        instructions_file = os.path.join(settings.BASE_DIR, 'openai_instructions.txt')
    else:
        base_dir = '/home/devdmv-dev/htdocs/devdmv.com/'
        instructions_file = os.path.join(base_dir, 'openai_instructions.txt')
        
    with open(instructions_file, 'r') as file:
        initial_instructions = file.read().strip()
    return initial_instructions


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
        except openai.APIConnectionError as e:
            print(f"Error generating AI response: {e}")
        except openai.RateLimitError as e:
            print(f"Error generating AI response: {e}")
        except openai.APIStatusError as e:
            print(f"Error generating AI response: {e}")
        except:
            print("uncaught")
    return None

def check_domain_availability(provided_domain, tld_offset):
    # Get the corresponding TLDs based on the offset
    available_domains = []
    for tld in DOMAIN_TLD_CHOICES[tld_offset:tld_offset + 3]:
        available_domains.append(f"{provided_domain}{tld['tld']}")

    domain_checker = DomainChecker(available_domains, starting_index = tld_offset + 1)
    checked_domains = domain_checker.process_domains()
    return checked_domains


def convert_image_to_png(image_path):
    # Open the image using Pillow
    image = Image.open(image_path)

    # Convert the image to RGBA (if it is not already)
    image = image.convert("RGBA")

    # Define the new path for the PNG file
    png_image_path = os.path.splitext(image_path)[0] + '.png'

    # Save the image as PNG, replacing the original file
    image.save(png_image_path, format='PNG')
    return png_image_path



def compress_image(image_file):
    # Open the uploaded image file
    image = Image.open(image_file)

    # Resize image using LANCZOS
    width, height = image.size
    image = image.resize((width, height), Image.Resampling.LANCZOS)
    
    # Create a background canvas with desired color
    background_color = (40, 40, 43)
    canvas = Image.new('RGBA', (width, height), background_color)
    
    # Paste the resized image onto the center of the canvas
    canvas.paste(image, (0, 0))

    # Add watermark
    draw = ImageDraw.Draw(canvas)
    watermark_text = "DevDMV"
    font_size = 35

    custom_font_path = os.path.join(settings.BASE_DIR, 'theme/static/assets/fonts/Montserrat-SemiBold.ttf')
    font = ImageFont.truetype(custom_font_path, font_size) if custom_font_path else ImageFont.load_default()

    bbox = draw.textbbox((5, 5), watermark_text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    watermark_position = (canvas.width - text_width - 50, canvas.height - text_height - 50)
    watermark_color = (255, 255, 255)

    draw.text(watermark_position, watermark_text, fill=watermark_color, font=font, stroke_width=2, stroke_fill=(0, 0, 0))

    # Save the image to an in-memory BytesIO object without saving it to disk
    compressed_image_io = BytesIO()

    # Prepare the output without saving it directly
    return compressed_image_io, canvas


"""
def create_stripe_customer_and_subscription(user, subscription_obj):
    # Update the subscription with the selected plan and Stripe subscription ID
    subscription.subscription_plan = plan
    subscription.stripe_subscription_id = stripe_subscription_id
    subscription.subscription_start_date = timezone.now()

    # Get the user's current subscription
    current_subscription = user.subscription
    if current_subscription:
        # Check if the user is already subscribed to the same plan
        if current_subscription.plan == subscription_obj.plan:
            return False, 'You are already subscribed to this plan'
        # Check if the user is subscribed to a different plan
        if current_subscription.plan != subscription_obj.plan:
            # Update the subscription plan
            current_subscription.plan = subscription_obj.plan
            current_subscription.save()
            return True, 'Your subscription plan has been updated successfully'
    else:
        # Create a new subscription record
        user.subscription = subscription_obj
        user.save()
        return True, 'Your subscription has been activated successfully'
"""  
######## Retired Codebase ##########
"""
    for chat in user_chats_obj:
    user = {}
    user['relatedUserID'] = str(user_obj.uuid)
    user['agentID'] = str(chat.uuid)
    user['agentName'] = str(chat.name_ai)
    user['agentImagePath'] =  str(chat.pic_ai.url)
    user['time'] = str(chat.updated_date.strftime('%Y-%m-%d %H:%M:%S'))
    
    #Check if chat doesn't have any dialogues
    if len(chat.dialogue.all()) > 0:
        most_recent_dialogue = chat.dialogue.order_by('-created_date').first()
        user['preview'] = validator.limit_characters(most_recent_dialogue.user_input_text, 25)
    else:
        user['preview'] = 'New Chat'
        
    messages = [] 
    for dialogue in chat.dialogue.all():
        message = {}
        message['fromAgentID'] = str(chat.uuid)
        message['toUserID'] = str(user_obj.uuid)
        message['text'] = dialogue.user_input_text
        #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
        message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
        messages.append(message)

        message = {}
        message['fromUserID'] = str(user_obj.uuid)
        message['toAgentID'] = str(chat.uuid)
        message['userText'] = dialogue.gpt_response_text
        #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
        message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
        messages.append(message)
        # Sort the messages based on the 'date' and 'time'
        messages = sorted(messages, key=lambda m: ( m['time']))
        
    user['active'] = 1
    user['messages'] = messages
    chat_list.append(user)
    
    The GPT family of models process text using tokens, which are common sequences of characters found in text. 
    The models understand the statistical relationships between these tokens, and excel at producing the next token in a sequence of tokens.
    A helpful rule of thumb is that one token generally corresponds to ~4 characters of text for common English text. 
    This translates to roughly ¾ of a word (so 100 tokens ~= 75 words).

def generate_ai_response(chat_obj, user_dialogue, user_input_text, token_limit):

#This ensures that the AI model receives the user's input as part of the conversation history and can generate a response based on that input.
conversation = [{'role': 'system', 'content': f'You are an AI Assistant based in Washington DC, your nickname is {chat_obj.name_ai} and your occupation is {chat_obj.job_ai}'}]
for dialogue in user_dialogue:
    conversation.append({'role': 'user', 'content': dialogue.user_input_text})
    conversation.append({'role': 'assistant', 'content': dialogue.gpt_response_text})
#The constructed conversation is used as input to the OpenAI API, providing the necessary context for the model to generate a response 
    # based on the conversation history.
# Append the current user input to the conversation
conversation.append({'role': 'user', 'content': user_input_text})

# Make a POST request to the ChatGPT API
# Process the user input and get the GPT response
client = OpenAI(api_key=settings.OPENAI_KEY)
response = client.chat.completions.create(
        model='gpt-3.5-turbo',
        messages=conversation,
        max_tokens=token_limit,  # Adjust the max tokens as needed
)
response_data = response.choices[0].message.content
return response_data

def generate_chat_history(user_obj, user_chats_obj):
chat_list = []
for chat in user_chats_obj:
    user = {}
    user['relatedUserID'] = str(user_obj.uuid)
    user['agentID'] = str(chat.uuid)
    user['agentName'] = str(chat.name_ai)
    user['agentImagePath'] =  str(chat.pic_ai.url)
    user['time'] = str(chat.updated_date.strftime('%Y-%m-%d %H:%M:%S'))
    
    #Check if chat doesn't have any dialogues
    if len(chat.dialogue.all()) > 0:
        most_recent_dialogue = chat.dialogue.order_by('-created_date').first()
        user['preview'] = validator.limit_characters(most_recent_dialogue.user_input_text, 25)
    else:
        user['preview'] = 'New Chat'
        
    messages = [] 
    for dialogue in chat.dialogue.all():
        message = {}
        message['fromAgentID'] = str(chat.uuid)
        message['toUserID'] = str(user_obj.uuid)
        message['text'] = dialogue.user_input_text
        #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
        message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
        messages.append(message)

        message = {}
        message['fromUserID'] = str(user_obj.uuid)
        message['toAgentID'] = str(chat.uuid)
        message['userText'] = dialogue.gpt_response_text
        #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
        message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
        messages.append(message)
        # Sort the messages based on the 'date' and 'time'
        messages = sorted(messages, key=lambda m: ( m['time']))
        
    user['active'] = 1
    user['messages'] = messages
    chat_list.append(user)
    print(chat_list)
return chat_list

"""