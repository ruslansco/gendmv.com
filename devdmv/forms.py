from django import forms
from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.core.validators import validate_email
from django.core.validators import RegexValidator
from django.db import transaction
from .models import User
from .choices import JOB_CHOICES, OCCUPATION_CHOICES
import re

"""
    def clean_email(self):
        username = self.cleaned_data.get('username')
        email = self.cleaned_data.get('email')

        if email and User.objects.filter(email=email).exclude(username=username).count():
            raise forms.ValidationError('This email address is already in use. Please supply a different email address.')
        return email
"""
    
class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'form-input ps-10 placeholder:text-white-dark',
        'placeholder': 'Enter Email',
        'id': 'Email'
    }))
    password = forms.CharField(widget=forms.PasswordInput(attrs={
        'class': 'form-input ps-10 placeholder:text-white-dark',
        'placeholder': 'Enter Password',
        'id': 'Password'
    }))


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