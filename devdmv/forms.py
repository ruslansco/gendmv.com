from django import forms
from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator, validate_email
from django.db import transaction
from django.utils import timezone
from .models import User, Category, Project, Template, Category, TemplateImage, UserSubscription
from .choices import CATEGORY_CHOICES, PROJECT_STATUS_CHOICES, WEB_PLATFORM_CHOICES, SUBSCRIPTION_CHOICES
import re
from django.conf import settings
import requests
import stripe

"""
    def clean_email(self):
        username = self.cleaned_data.get('username')
        email = self.cleaned_data.get('email')

        if email and User.objects.filter(email=email).exclude(username=username).count():
            raise forms.ValidationError('This email address is already in use. Please supply a different email address.')
        return email
"""
   
class HeaderSignInForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'id': 'Email',
            'class': 'form-input',
            'placeholder': 'Enter Email',
            'required': True,
        }),
    max_length=50,
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'Password',
            'class': 'form-input',
            'placeholder': 'Enter Password',
            'required': True
        }),
    max_length=50,
    )
    def clean(self):
        cleaned_data = super().clean()
        if not settings.DEBUG:
            recaptcha_response = self.data.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            if not result.get('success'):
                self.add_error(None, 'Invalid reCAPTCHA. Please try again.')
        return cleaned_data
     
class SignInForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'id': 'Email',
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none',
            'placeholder': 'Enter Email',
            'required': True,
            'x-model': 'userEmail',
        }),
        max_length=50,
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'Password',
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none',
            'placeholder': 'Enter Password',
            'required': True,
            'x-model': 'userPassword',
            '@focus': 'toggleCaptcha()',
        }),
        max_length=50,
    )

    def clean(self):
        cleaned_data = super().clean()
        if not settings.DEBUG:
            recaptcha_response = self.data.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            if not result.get('success'):
                self.add_error(None, 'Invalid reCAPTCHA. Please try again.')
        return cleaned_data
    
class SignUpForm(forms.Form):
    first_name = forms.CharField(
        label='First Name', 
        min_length=2, 
        max_length=30, 
        widget=forms.TextInput(attrs={
            'id': 'FirstName', 
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 
            'placeholder': 'First Name', 
            'required': True,
            'x-model': 'userFirstName',
        }),
    )
    last_name = forms.CharField(
        label='Last Name', 
        min_length=2, 
        max_length=30, 
        widget=forms.TextInput(attrs={
            'id': 'LastName', 
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 
            'placeholder': 'Last Name', 
            'required': True,
            'x-model': 'userLastName',
        }),
    )
    email = forms.EmailField(
        label='Email', 
        min_length=5, 
        max_length=50, 
        widget=forms.EmailInput(attrs={
            'id': 'Email', 
            'class': 'form-input ps-10 ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark', 
            'placeholder': 'Email', 
            'required': True,
            'x-model': 'userEmail',
        }),
    )
    password = forms.CharField(
        label='Password', 
        widget=forms.PasswordInput(attrs={
            'id': 'Password', 
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 
            'placeholder': 'Enter Password', 
            'required': True,
            'x-model': 'userPassword',
            '@focus': 'toggleCaptcha()',
        }),
    max_length=50,
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            validate_email(email)
        except ValidationError:
            raise forms.ValidationError('Invalid email format.')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('A user with this email already exists. Please click "Recover Account" to reset your password.')
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        try:
            validate_password(password)
        except ValidationError as e:
            raise forms.ValidationError(e.messages)
        return password

    def clean(self):
        cleaned_data = super().clean()
        if not settings.DEBUG:
            recaptcha_response = self.data.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            if not result.get('success'):
                self.add_error(None, 'Invalid reCAPTCHA. Please try again.')
        return cleaned_data


class PasswordResetForm(forms.Form):
    email = forms.EmailField(
    label='Email',
    widget=forms.EmailInput(attrs={
        'id': 'Email',
        'class': 'form-input ps-10 placeholder:text-white-dark',
        'placeholder': 'Enter Email',
        'required': True,
    }),
    max_length=50,
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if not User.objects.filter(email=email).exists():
            raise forms.ValidationError("No user is associated with this email address.")
        return email
    
    def clean(self):
        cleaned_data = super().clean()
        if not settings.DEBUG:
            recaptcha_response = self.data.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            if not result.get('success'):
                self.add_error(None, 'Invalid reCAPTCHA. Please try again.')
        return cleaned_data


class NewPasswordForm(forms.Form):
    new_password = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={
            'id': 'new_password', 
            'class': 'form-input placeholder:text-white-dark',
            'placeholder': 'Enter new password',
            'required': True,
        }),
        max_length=50,
    )
    confirm_password = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'id': 'confirm_password', 
            'class': 'form-input placeholder:text-white-dark', 
            'placeholder': 'Confirm new password',
            'required': True,
        }),
        max_length=50,
    )

    def clean_new_password(self):
        new_password = self.cleaned_data.get('new_password')
        try:
            validate_password(new_password)
        except ValidationError as e:
            raise forms.ValidationError(e.messages)
        return new_password

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get("new_password")
        confirm_password = cleaned_data.get("confirm_password")

        if new_password and confirm_password and new_password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match.")
        
        if not settings.DEBUG:
            recaptcha_response = self.data.get('g-recaptcha-response')
            data = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': recaptcha_response
            }
            r = requests.post('https://www.google.com/recaptcha/api/siteverify', data=data)
            result = r.json()
            if not result.get('success'):
                self.add_error(None, 'Invalid reCAPTCHA. Please try again.')
        
        return cleaned_data


class VerificationForm(forms.Form):
    token = forms.CharField(
        label='Verification Token',
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter your verification token',
            'required': True
        }),
        max_length=64,  # Adjust the length based on your token's length
    )
    

class EditUserForm(forms.ModelForm):
    first_name = forms.CharField(label='First Name', min_length=2, max_length=30, required=False, widget=forms.TextInput(attrs={'id': 'userFirstName', 'class': 'form-input', 'placeholder': 'Enter First Name', 'required': ''}))
    last_name = forms.CharField(label='Last Name', min_length=2, max_length=30, required=False, widget=forms.TextInput(attrs={'id': 'userLastName', 'class': 'form-input', 'placeholder': 'Enter Last Name', 'required': ''}))
    email = forms.EmailField(label='Email', min_length=5, max_length=50, required=False, widget=forms.EmailInput(attrs={'id': 'userEmail', 'class': 'form-input flex-1', 'placeholder': 'Enter Email', 'required': ''}))
    username = forms.CharField(label='Username', min_length=3, max_length=50, required=False, widget=forms.TextInput(attrs={'id': 'userUsername', 'class': 'form-input', 'placeholder': '(Enter New Username)', 'required': ''}))
    phone_number = forms.CharField(label='Phone Number', validators=[RegexValidator(r'^\+?1?\d{9,15}$', 'Enter a valid phone number.')],
                                required=False, widget=forms.TextInput(attrs={'id': 'UserPhoneNumber', 'class': 'form-input', 'placeholder': '(XXX) XXX-XXXX'}))
    role = forms.ModelChoiceField(queryset=Group.objects.all(), required=False, widget=forms.Select(attrs={'id': 'userRole', 'class': 'selectize', 'required': ''}))
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'username', 'role']
    
    def clean_email(self):
        email = self.cleaned_data.get('email', None)
        if email:
            try:
                validate_email(email)
            except ValidationError:
                raise forms.ValidationError(('Invalid email address'))
            if User.objects.filter(email=email).exists():
                raise forms.ValidationError('Error: This email address is not available, please supply a different email address.')
        return email
      
    def clean_username(self):
        username = self.cleaned_data.get('username', None)
        if username and User.objects.filter(username=username).exists():
            raise forms.ValidationError('Error: This username is not available, please supply a different username.')
        return username
    
    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number', None)
        if phone_number:
            pattern = re.compile(r'^\+?1?\d{10}$')
            if not re.match(pattern, phone_number):
                raise forms.ValidationError('Error: Enter a valid phone number.')
            return phone_number
    
    def clean_role(self):
        role = self.cleaned_data.get('role', None)
        if role:
            try:
                Group.objects.get(name=role)
            except Group.DoesNotExist:
                raise forms.ValidationError('Error: Selected role does not exist.')
        return role
    
    def save(self, commit=True):
        user = super().save(commit=False)
        update_fields = []

        for field in self.cleaned_data:
            if field in self.cleaned_data and self.cleaned_data[field]:
                setattr(user, field, self.cleaned_data[field])
                update_fields.append(field)

        if 'role' in self.cleaned_data and self.cleaned_data['role']:
            role = self.cleaned_data['role']
            user.groups.set([role])
            
        # Update full_name field
        user.full_name = f"{user.first_name} {user.last_name}".strip()
        update_fields.append('full_name')
        
        if commit:
            with transaction.atomic():
                user.save(update_fields=update_fields)
        return user

class UserSocialMediaForm(forms.Form):
    linkedin_url = forms.URLField(label='LinkedIn URL', required=False, widget=forms.URLInput(attrs={'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'https://linkedin.com/in/your-username'}))
    facebook_url = forms.URLField(label='Facebook URL', required=False, widget=forms.URLInput(attrs={'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'https://facebook.com/your-username'}))
    twitter_url = forms.URLField(label='Twitter URL', required=False, widget=forms.URLInput(attrs={'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'https://twitter.com/your-username'}))
    github_url = forms.URLField(label='GitHub URL', required=False, widget=forms.URLInput(attrs={'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'https://github.com/your-username'}))
    class Meta:
        model = User
        fields = ['linkedin_url', 'facebook_url', 'twitter_url', 'github_url']


class UserUsernameForm(forms.Form):
    username = forms.CharField(label='Username', required=False, widget=forms.TextInput(attrs={'id': 'userUsername', 'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'Enter New Username'}))
   
    class Meta:
        model = User
        fields = ['username']
        
class UserProfileImageForm(forms.Form):
    profile_picture = forms.ImageField(required=True, error_messages={'required': 'Please upload an image.'})
    def clean_profile_picture(self):
        image = self.cleaned_data.get('profile_picture')
        if image:
            if not image.content_type in ['image/jpeg', 'image/png', 'image/jpg']:
                raise forms.ValidationError('File type is not supported. Please upload a JPEG, PNG, or JPG image.')
            if image.size > 5 * 1024 * 1024:  # 5MB limit
                raise forms.ValidationError('Image file too large ( > 5MB ).')
        return image
        
class NewMessageForm(forms.Form):
    sender_input_text = forms.CharField(max_length=1000)
    
    def clean(self):
        cleaned_data = super().clean()
        sender_input_text = cleaned_data.get('sender_input_text')

        # Validate sender_input_text is a string
        if not isinstance(sender_input_text, str):
            raise forms.ValidationError("sender_input_text must be a string.")
        return cleaned_data
    
    
    
############ Project Forms ############
class CategorySearchForm(forms.Form):
    query = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search Categories...',
            'class': 'form-control',
            'autocomplete': 'off'
        })
    )

    def filter_queryset(self):
        query = self.cleaned_data.get('query', '')
        if query:
            return Category.objects.filter(name__icontains=query)
        return Category.objects.all()
    
    
class NewProjectStep1(forms.Form):
    selected_category = forms.CharField()

    def clean_selected_category(self):
        selected_category = self.cleaned_data.get('selected_category')
        if not Category.objects.filter(slug=selected_category).exists():
            raise forms.ValidationError('Invalid category selected.')
        return selected_category


class NewProjectStep2(forms.Form):
    address = forms.CharField(max_length=200)
    city = forms.CharField(max_length=100)


class NewProjectStep3(forms.Form):
    confirm = forms.BooleanField()


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            'category', 'template', 'domain', 'platform', 'status'
        ]

    def __init__(self, *args, **kwargs):
        # The `owner` should be passed as an additional parameter
        self.owner = kwargs.pop('owner', None)
        super().__init__(*args, **kwargs)

        # Automatically set the published date and default status
        self.initial['published_date'] = timezone.now()
        self.initial['status'] = 'draft'

    # Validation for category
    def clean_category(self):
        category = self.cleaned_data.get('category')
        if not Category.objects.filter(slug=category.slug).exists():
            raise forms.ValidationError('Invalid category selected.')
        return category

    # Validation for template
    def clean_template(self):
        template = self.cleaned_data.get('template')
        if not Template.objects.filter(uuid=template.uuid).exists():
            raise forms.ValidationError('Invalid template selected.')
        return template

    # Validation for custom domain
    def clean_domain(self):
        domain = self.cleaned_data.get('domain')
        if domain:
            # Basic domain validation using a regex
            domain_regex = re.compile(
                r'^(?:[a-zA-Z0-9]'  # First character of the domain
                r'(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+'  # Subdomain + Domain name
                r'[a-zA-Z]{2,6}$'  # Top-level domain (like .com, .net)
            )
            if not domain_regex.match(domain):
                raise forms.ValidationError("Enter a valid domain name (e.g., example.com).")

            # Ensure domain is unique
            if Project.objects.filter(domain=domain).exists():
                raise forms.ValidationError('Custom domain must be unique.')
        return domain

    # Validation for platform
    def clean_platform(self):
        platform = self.cleaned_data.get('platform')
        valid_platforms = [choice[0] for choice in WEB_PLATFORM_CHOICES]
        if platform and platform not in valid_platforms:
            raise forms.ValidationError(f"Invalid platform: {platform}. Must be one of {valid_platforms}.")
        return platform

    # Override clean method to ensure published date isn't in the past
    def clean(self):
        cleaned_data = super().clean()

        published_date = cleaned_data.get('published_date')
        if published_date and published_date < timezone.now():
            self.add_error('published_date', 'Published date cannot be in the past.')

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Automatically set the published date if not already set
        if not instance.published_date:
            instance.published_date = timezone.now()

        # Automatically assign the owner
        if self.owner:
            instance.owner = self.owner

        # Automatically generate a project name if it's not provided
        if not instance.project_name:
            instance.project_name = self.generate_project_name()

        # Set default project status if not provided
        if not instance.status:
            instance.status = 'draft'

        if commit:
            instance.save()
        return instance

    def generate_project_name(self):
        """
        Generate the project name based on the owner's previous projects.
        It will generate a name like 'Untitled App 1', 'Untitled App 2', etc.
        """
        project_count = Project.objects.filter(
            owner=self.owner,
            status__in=['draft', 'published']
        ).count()
        return f"Untitled App {project_count + 1}"

    
##################  Stripe Payment Form ##################
class CheckoutForm(forms.Form):
    project_uuid = forms.UUIDField()
    subscription_plan = forms.ChoiceField(choices=UserSubscription.SUBSCRIPTION_CHOICES)

    def clean_project_uuid(self):
        uuid = self.cleaned_data.get('project_uuid')
        if not Project.objects.filter(uuid=uuid).exists():
            raise forms.ValidationError("Invalid project UUID.")
        return uuid

    def clean_subscription_plan(self):
        plan = self.cleaned_data.get('subscription_plan')
        if plan not in dict(UserSubscription.SUBSCRIPTION_CHOICES).keys():
            raise forms.ValidationError("Invalid subscription plan.")
        return plan
    
class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = UserSubscription
        fields = ['subscription_plan', 'price', 'features']

    def clean_price(self):
        price = self.cleaned_data['price']
        if price <= 0:
            raise forms.ValidationError("The price must be a positive number.")
        return price

    def save(self, commit=True):
        # First, retrieve the user from the session or context
        user = self.data.get('user')  # Ensure that the user is passed in the form context

        if not user:
            raise ValidationError("User must be specified.")

        # Create or retrieve a Stripe customer
        stripe.api_key = settings.STRIPE_SECRET_KEY
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.username,
            )
        except Exception as e:
            raise ValidationError(f"Error creating Stripe customer: {e}")

        # Create a subscription for the customer
        subscription_data = {
            'customer': customer.id,
            'items': [{'price': self.cleaned_data['price']}],  # Replace with your Stripe price ID
            'expand': ['latest_invoice.payment_intent'],
        }

        try:
            stripe_subscription = stripe.Subscription.create(**subscription_data)
        except Exception as e:
            raise ValidationError(f"Error creating Stripe subscription: {e}")

        # Create the UserSubscription instance
        subscription = super().save(commit=False)
        subscription.stripe_subscription_id = stripe_subscription.id
        subscription.user = user  # Assign the user to the subscription
        subscription.subscription_start_date = timezone.now()
        subscription.subscription_end_date = timezone.now() + timezone.timedelta(days=30)  # Adjust as necessary
        subscription.payment_status = 'active'

        if commit:
            subscription.save()

        return subscription


    
    
    
    
    ################## Temp Code ##################
    """
        def clean_status(self):
        status = self.cleaned_data.get('selected_project_status')
        valid_statuses = [choice[0] for choice in PROJECT_STATUS_CHOICES]

        if status not in valid_statuses:
            raise forms.ValidationError(f"Invalid status: {status}. Must be one of {valid_statuses}.")
        return status
        
    name = forms.CharField(
        label='Project Name',
        widget=forms.TextInput(attrs={'id':'project_name', 'class': 'form-input', 'placeholder': 'Enter project name'})
    )
    description = forms.CharField(
        label='Description',
        required=False,
        widget=forms.Textarea(attrs={'id':'project_description', 'class': 'form-input rounded-lg border border-gray-300 bg-white px-3 focus:outline-none py-2 w-full', 'placeholder': 'Enter project description', 'rows': '5'})
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        widget=forms.Select(attrs={'id':'project_category', 'class': 'form-input'})
    )
    template = forms.ModelChoiceField(
        queryset=Template.objects.all(),
        required=False,
        widget=forms.Select(attrs={'id':'project_template','class': 'form-input'})
    )
    
    platform = forms.ChoiceField(
        label='Platform',
        choices=WEB_PLATFORM_CHOICES,
        required=False,
        widget=forms.Select(attrs={'id':'project_platform', 'class': 'form-input'})
    )
    custom_domain = forms.URLField(
        label='Custom Domain',
        required=False,
        widget=forms.URLInput(attrs={'id':'project_custom_domain', 'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none', 'placeholder': 'Ex: yourwebsite.com'})
    )
    """