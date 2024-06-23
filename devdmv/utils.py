from django.conf import settings
from django.utils.timesince import timesince
from django.utils import timezone
from datetime import timedelta
import string
import random
import geoip2.database
import os
from openai import OpenAI
from faker import Faker
from . import validator

fake = Faker()

def is_user_online(user):
    if not user.is_authenticated:
        return False
    now = timezone.now()
    return now - user.customuser.last_activity < timedelta(minutes=5)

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
    folder_path = os.listdir(os.path.join(settings.MEDIA_ROOT, "face_pics"))

    # Extract the filenames from the current_pics list
    current_pics_list = [string.replace('/media/face_pics/', '') for string in current_pics]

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

    # Return the random name and file path
    return random_name, f'face_pics/{random_file}'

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

def generate_ai_response(chat_obj, user_dialogue, user_input_text, token_limit):
    """
        The GPT family of models process text using tokens, which are common sequences of characters found in text. 
        The models understand the statistical relationships between these tokens, and excel at producing the next token in a sequence of tokens.
        A helpful rule of thumb is that one token generally corresponds to ~4 characters of text for common English text. 
        This translates to roughly ¾ of a word (so 100 tokens ~= 75 words).
    """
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
    random_num = 0
    for chat in user_chats_obj:
        user ={}
    
        user['related_user_Id'] = str(user_obj.uuid)
        user['userId'] = str(chat.uuid)
        random_num += 1
        user['name'] = str(chat.name_ai)
        user['path'] =  str(chat.pic_ai.url)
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
            message['fromUserId'] = str(chat.id)
            message['toUserId'] = str(user_obj.uuid)
            message['text'] = dialogue.user_input_text
            #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
            message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
            
            messages.append(message)
            message = {}
            message['fromUserId'] = str(user_obj.uuid)
            message['toUserId'] = str(chat.id)
            message['text'] = dialogue.gpt_response_text
            #message['date'] = str(dialogue.created_at.strftime('%m-%d-%Y'))
            message['time'] = str(dialogue.created_date.strftime('%Y-%m-%d %H:%M:%S'))
            messages.append(message)
            # Sort the messages based on the 'date' and 'time'
            messages = sorted(messages, key=lambda m: ( m['time']))
            
        user['active'] = 1
        user['messages'] = messages
        chat_list.append(user)
    return chat_list