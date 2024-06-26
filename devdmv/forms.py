from django import forms
from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator, validate_email
from django.db import transaction
from .models import User
from .choices import JOB_CHOICES, OCCUPATION_CHOICES
import re
from django.conf import settings
import requests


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
            '@focus': 'toggleCaptcha()',
        })
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'Password',
            'class': 'form-input',
            'placeholder': 'Enter Password',
            'required': True
        })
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
            'class': 'form-input ps-10 placeholder:text-white-dark',
            'placeholder': 'Enter Email',
            'required': True,
            '@focus': 'toggleCaptcha()',
        })
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'Password',
            'class': 'form-input ps-10 placeholder:text-white-dark',
            'placeholder': 'Enter Password',
            'required': True
        })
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
            'class': 'form-input ps-10 placeholder:text-white-dark', 
            'placeholder': 'First Name', 
            'required': True
        })
    )
    last_name = forms.CharField(
        label='Last Name', 
        min_length=2, 
        max_length=30, 
        widget=forms.TextInput(attrs={
            'id': 'LastName', 
            'class': 'form-input ps-10 placeholder:text-white-dark', 
            'placeholder': 'Last Name', 
            'required': True
        })
    )
    email = forms.EmailField(
        label='Email', 
        min_length=5, 
        max_length=50, 
        widget=forms.EmailInput(attrs={
            'id': 'Email', 
            'class': 'form-input ps-10 placeholder:text-white-dark', 
            'placeholder': 'Email', 
            'required': True,
            '@focus': 'toggleCaptcha()',
        })
    )
    password = forms.CharField(
        label='Password', 
        widget=forms.PasswordInput(attrs={
            'id': 'Password', 
            'class': 'form-input ps-10 placeholder:text-white-dark', 
            'placeholder': 'Enter Password', 
            'required': True
        })
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        try:
            validate_email(email)
        except ValidationError:
            raise forms.ValidationError('Invalid email format.')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('A user with this email already exists.')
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
        
class NewMessageForm(forms.Form):
    sender_input_text = forms.CharField(max_length=1000)
    
    def clean(self):
        cleaned_data = super().clean()
        sender_input_text = cleaned_data.get('sender_input_text')

        # Validate sender_input_text is a string
        if not isinstance(sender_input_text, str):
            raise forms.ValidationError("sender_input_text must be a string.")
        return cleaned_data