from django import forms
from django.contrib.auth.models import Group
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.contrib.auth.password_validation import validate_password
from django.core.validators import RegexValidator, validate_email
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from decimal import Decimal
from .models import User, Project, Template, ProjectType, TemplateImage, UserSubscription, ProjectFeature, ProjectFeatureSelection
from .choices import CATEGORY_CHOICES, PROJECT_STATUS_CHOICES, WEB_PLATFORM_CHOICES, SUBSCRIPTION_CHOICES, PROJECT_GOAL_CHOICES, ORG_TYPE_CHOICES, ESTIMATED_BUDGET_CHOICES, INDUSTRY_CHOICES
import re
import json
import requests
import stripe
   
def validate_recaptcha(data, debug=settings.DEBUG):
    if debug:
        return True
    recaptcha_response = data.get('g-recaptcha-response')
    if not recaptcha_response:
        raise ValidationError('reCAPTCHA response missing.')
    response = requests.post('https://www.google.com/recaptcha/api/siteverify', data={
        'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
        'response': recaptcha_response
    })
    result = response.json()
    if not result.get('success'):
        raise ValidationError('Invalid reCAPTCHA. Please try again.')
    return True

class RecaptchaFormMixin:
    def clean(self):
        cleaned_data = super().clean()
        validate_recaptcha(self.data)
        return cleaned_data
    
class HeaderSignInForm(forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'id': 'Email',
            'class': 'form-input',
            'placeholder': 'Enter Email',
            'required': True,
            '@focus': 'toggleCaptcha()',
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
        }),
    max_length=50,
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'id': 'Password',
            'class': 'form-input',
            'placeholder': 'Enter Password',
            'required': True,
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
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
     
class SignInForm(RecaptchaFormMixin, forms.Form):
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'id': 'Email',
            'class': 'form-input ltr:rounded-r-none rtl:rounded-l-none',
            'placeholder': 'Enter Email',
            'required': True,
            'x-model': 'userEmail',
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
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
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
        }),
        max_length=50,
    )
    
class SignUpForm(RecaptchaFormMixin, forms.Form):
    first_name = forms.CharField(
        label='First Name', 
        min_length=2, 
        max_length=30, 
        widget=forms.TextInput(attrs={
            'id': 'FirstName', 
            'class': 'form-input ps-10 ltr:rounded-r-none rtl:rounded-l-none', 
            'placeholder': 'First Name', 
            'required': True,
            'x-model': 'userFirstName',
             'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
        }),
    )
    last_name = forms.CharField(
        label='Last Name', 
        min_length=2, 
        max_length=30, 
        widget=forms.TextInput(attrs={
            'id': 'LastName', 
            'class': 'form-input ps-10 ltr:rounded-r-none rtl:rounded-l-none', 
            'placeholder': 'Last Name', 
            'required': True,
            'x-model': 'userLastName',
             'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
        }),
    )
    email = forms.EmailField(
        label='Email', 
        min_length=5, 
        max_length=50, 
        widget=forms.EmailInput(attrs={
            'id': 'Email', 
            'class': 'form-input ps-10 ', 
            'placeholder': 'Email', 
            'required': True,
            'x-model': 'userEmail',
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
        }),
    )
    password = forms.CharField(
        label='Password', 
        widget=forms.PasswordInput(attrs={
            'id': 'Password', 
            'class': 'form-input ps-10', 
            'placeholder': 'Enter Password', 
            'required': True,
            'x-model': 'userPassword',
            '@focus': 'toggleCaptcha()',
            'style': 'padding-inline-start: 2.5rem; ltr:rounded-r-none rtl:rounded-l-none placeholder:text-white-dark',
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


class PasswordResetForm(RecaptchaFormMixin, forms.Form):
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


class PasswordResetNewPasswordForm(forms.Form):
    """Password reset form without captcha validation since user already validated via email token"""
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
        
        # No captcha validation for password reset
        return cleaned_data
    

class EditUserForm(forms.ModelForm):
    first_name = forms.CharField(label='First Name', min_length=2, max_length=30, required=False, widget=forms.TextInput(attrs={'id': 'userFirstName', 'class': 'form-input', 'placeholder': 'Enter First Name', 'required': ''}))
    last_name = forms.CharField(label='Last Name', min_length=2, max_length=30, required=False, widget=forms.TextInput(attrs={'id': 'userLastName', 'class': 'form-input', 'placeholder': 'Enter Last Name', 'required': ''}))
    email = forms.EmailField(label='Email', min_length=5, max_length=50, required=False, widget=forms.EmailInput(attrs={'id': 'userEmail', 'class': 'form-input flex-1', 'placeholder': 'Enter Email', 'required': ''}))
    username = forms.CharField(label='Username', min_length=3, max_length=50, required=False, widget=forms.TextInput(attrs={'id': 'userUsername', 'class': 'form-input', 'placeholder': '(Enter New Username)', 'required': ''}))
    phone_number = forms.CharField(label='Phone Number', validators=[RegexValidator(r'^\+?1?\d{9,15}$', 'Enter a valid phone number.')],
                                required=False, widget=forms.TextInput(attrs={'id': 'UserPhoneNumber', 'class': 'form-input', 'placeholder': '(XXX) XXX-XXXX'}))
    role = forms.ModelMultipleChoiceField(
        queryset=Group.objects.all(),
        required=False,
        widget=forms.SelectMultiple(attrs={'id': 'userRole', 'class': 'selectize'})
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Store original values for comparison
        self.original_values = {}
        if self.instance and self.instance.pk:
            for field_name in self.fields.keys():
                if field_name != 'role':
                    self.original_values[field_name] = getattr(self.instance, field_name, None) or ''
            self.original_roles = set(self.instance.groups.all())
        else:
            self.original_roles = set()
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone_number', 'username', 'role']
    
    def get_changed_fields(self):
        """Return a list of field names that have been changed"""
        changed_fields = []
        
        if not hasattr(self, 'cleaned_data'):
            return changed_fields
            
        for field_name in self.fields.keys():
            if field_name == 'role':
                continue
                
            original_value = self.original_values.get(field_name, '')
            new_value = self.cleaned_data.get(field_name, '') or ''
            
            if str(original_value).strip() != str(new_value).strip():
                changed_fields.append(field_name)
        
        # Check role changes
        if hasattr(self, 'cleaned_data') and 'role' in self.cleaned_data:
            new_roles = set(self.cleaned_data['role'])
            if self.original_roles != new_roles:
                changed_fields.append('role')
        
        return changed_fields
    
    def clean_email(self):
        email = self.cleaned_data.get('email', None)
        if email:
            try:
                validate_email(email)
            except ValidationError:
                raise forms.ValidationError(('Invalid email address'))
            
            # Only check for duplicates if the email has actually changed
            current_email = getattr(self.instance, 'email', None)
            if email != current_email and User.objects.filter(email=email).exists():
                raise forms.ValidationError('Error: This email address is not available, please supply a different email address.')
        return email
      
    def clean_username(self):
        username = self.cleaned_data.get('username', None)
        if username:
            # Only check for duplicates if the username has actually changed
            current_username = getattr(self.instance, 'username', None)
            if username != current_username and User.objects.filter(username=username).exists():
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
        
        # Get the list of changed fields
        changed_fields = []
        for field_name in self.fields.keys():
            if field_name == 'role':  # Handle role separately
                continue
                
            original_value = self.original_values.get(field_name, '')
            new_value = self.cleaned_data.get(field_name, '') or ''
            
            if str(original_value).strip() != str(new_value).strip():
                changed_fields.append(field_name)

        # Always update full_name if first_name or last_name changed
        if 'first_name' in changed_fields or 'last_name' in changed_fields:
            user.full_name = f"{user.first_name} {user.last_name}".strip()
            if 'full_name' not in changed_fields:
                changed_fields.append('full_name')

        # Handle role changes separately (many-to-many field)
        role_changed = False
        if 'role' in self.cleaned_data:
            new_roles = set(self.cleaned_data['role'])
            if self.original_roles != new_roles:
                role_changed = True

        if commit:
            # Only save if there are actual changes
            if changed_fields or role_changed:
                with transaction.atomic():
                    if changed_fields:
                        user.save(update_fields=changed_fields)
                    
                    # Update roles if they changed
                    if role_changed:
                        user.groups.set(self.cleaned_data['role'])
        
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
class Step1Form(forms.ModelForm):
    # Use CharField for project_type to accept slug
    project_type = forms.CharField(max_length=100)

    class Meta:
        model = Project
        fields = ['goal', 'description', 'project_type']

    def __init__(self, *args, **kwargs):
        self.owner = kwargs.pop('owner', None)
        super().__init__(*args, **kwargs)

    def clean_goal(self):
        goal = self.cleaned_data.get('goal')
        if not goal:
            raise forms.ValidationError("Project goal is required.")
        if goal not in dict(PROJECT_GOAL_CHOICES).keys():
            raise forms.ValidationError("Invalid project goal.")
        return goal
    
    def clean_description(self):
        description = self.cleaned_data.get('description')
        if not description:
            raise forms.ValidationError("Project description is required.")
        if len(description) < 10:
            raise forms.ValidationError("Project description must be at least 10 characters long.")
        return description

    def clean_project_type(self):
        project_type_slug = self.cleaned_data.get('project_type')
        if not project_type_slug:
            raise forms.ValidationError("Project type is required.")
        # Validate project type exists and return the actual ProjectType instance
        try:
            project_type = ProjectType.objects.get(slug=project_type_slug)
            return project_type
        except ProjectType.DoesNotExist:
            raise ValidationError(f'Invalid project type slug: {project_type_slug}')

    def generate_project_name(self):
        if not self.owner:
            raise ValueError("User is required to generate project name.")
        project_count = Project.objects.filter(owner=self.owner).count()
        return f"Untitled App {project_count + 1}"
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # The project_type field now contains the actual ProjectType instance
        # from clean_project_type, so we can assign it directly
        
        if commit:
            instance.save()
        return instance
    
class Step2Form(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['organization_name', 'organization_industry', 'project_name']

    def __init__(self, *args, **kwargs):
        self.owner = kwargs.pop('owner', None)  # <-- add this
        super().__init__(*args, **kwargs)
        #self.fields['platform'].choices = WEB_PLATFORM_CHOICES

    def clean_organization_name(self):
        organization_name = self.cleaned_data.get('organization_name')
        if not organization_name:
            raise forms.ValidationError("Organization name is required.")
        if len(organization_name) < 3:
            raise forms.ValidationError("Organization name must be at least 3 characters long.")
        return organization_name
    
    def clean_organization_industry(self):
        organization_industry = self.cleaned_data.get('organization_industry')
        if not organization_industry:
            raise forms.ValidationError("Organization industry is required.")
        if organization_industry not in dict(INDUSTRY_CHOICES).keys():
            raise forms.ValidationError("Invalid organization industry.")
        return organization_industry

    def clean_project_name(self):
        project_name = self.cleaned_data.get('project_name')
        if not project_name:
            raise forms.ValidationError("Project name is required.")
        if len(project_name) < 3:
            raise forms.ValidationError("Project name must be at least 3 characters long.")
        # Automatically generate a project name if it's not provided
        #if not project_name.strip():
        #    project_name = self.generate_project_name()
        return project_name

    def clean_project_budget_slug(self):
        estimated_budget = self.cleaned_data.get('project_budget_slug')
        if not estimated_budget:
            raise forms.ValidationError("Project budget is required.")
        if estimated_budget not in dict(ESTIMATED_BUDGET_CHOICES).keys():
            raise forms.ValidationError("Invalid project budget.")
        return estimated_budget

    def clean_organization_url(self):
        organization_url = self.cleaned_data.get('organization_url')
        if organization_url and not re.match(r'^(https?://)?(www\.)?[a-zA-Z0-9-]+\.[a-zA-Z]{2,6}(/.*)?$', organization_url):
            raise forms.ValidationError('Enter a valid URL (e.g., https://example.com).')
        return organization_url
    
    # Validation for custom domain
    def clean_project_domain(self):
        domain = self.cleaned_data.get('project_domain')
        if domain:
            # Basic domain validation using a regex
            domain_regex = re.compile(
                r'^(?:[a-zA-Z0-9]'  # First character of the domain
                r'(?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+'  # Subdomain + Domain name
                r'[a-zA-Z]{2,6}$'  # Top-level domain (like .com, .net)
            )
            if not domain_regex.match(domain):
                raise forms.ValidationError('Enter a valid domain name (e.g., example.com).')
            if Project.objects.filter(domain=domain).exclude(id=self.instance.id).exists():
                raise forms.ValidationError('This domain is already in use.')
        return domain

    def save(self, commit=True):
        instance = super().save(commit=False)

        if commit:
            instance.save()
        return instance

    
class Step3Form(forms.Form):
    selected_features = forms.JSONField(required=False)

    def clean_selected_features(self):
        features = self.cleaned_data.get('selected_features', [])
        if not isinstance(features, list):
            raise ValidationError('Features must be a list.')
        
        for feature in features:
            if not isinstance(feature, dict):
                raise ValidationError('Each feature must be a dictionary.')
            
            # Validate required fields
            required_fields = ['uuid', 'name', 'price', 'pricing_type']
            for field in required_fields:
                if field not in feature:
                    raise ValidationError(f'Feature missing required field: {field}')
            
            # Validate feature exists
            try:
                ProjectFeature.objects.get(uuid=feature['uuid'])
            except ProjectFeature.DoesNotExist:
                raise ValidationError(f'Invalid feature UUID: {feature["uuid"]}')
            
            # Validate price
            try:
                Decimal(str(feature['price']))
            except (ValueError, TypeError):
                raise ValidationError(f'Invalid price for feature {feature["name"]}: {feature["price"]}')
            
            # Validate pricing_type
            valid_pricing_types = ['included', 'one-time', 'recurring']
            if feature['pricing_type'] not in valid_pricing_types:
                raise ValidationError(f'Invalid pricing_type for feature {feature["name"]}: {feature["pricing_type"]}')
        
        return features

    def save(self, project):
        features = self.cleaned_data['selected_features']
        
        # Clear existing feature selections for this project
        ProjectFeatureSelection.objects.filter(project=project).delete()
        
        # Add new feature selections
        for feature_data in features:
            try:
                feature = ProjectFeature.objects.get(uuid=feature_data['uuid'])
                
                # Only create selections for features that have a cost or are explicitly selected
                if feature_data['pricing_type'] != 'included' or feature_data.get('price', 0) > 0:
                    ProjectFeatureSelection.objects.create(
                        project=project,
                        feature=feature,
                        price_at_selection=Decimal(str(feature_data['price'])),
                        pricing_type=feature_data['pricing_type']
                    )
            except ProjectFeature.DoesNotExist:
                continue  # Skip invalid features
        
        return project


class Step4Form(forms.ModelForm):
    """Form for Step 4: Template Selection"""
    
    class Meta:
        model = Project
        fields = ['template']

    def __init__(self, *args, **kwargs):
        self.owner = kwargs.pop('owner', None)
        super().__init__(*args, **kwargs)

    def clean_template(self):
        template = self.cleaned_data.get('template')
        
        if not template:
            raise ValidationError('Template selection is required.')
        
        # Ensure template is active
        if not template.is_active:
            raise ValidationError('Selected template is not available.')
        
        # Check project type compatibility if project already has a project type
        if hasattr(self, 'instance') and self.instance and self.instance.project_type:
            project_type = self.instance.project_type
            
            # Check if template is compatible with project type
            if template.compatible_project_types.exists():
                if project_type not in template.compatible_project_types.all():
                    raise ValidationError('Selected template is not compatible with your project type.')
            
            # Check if template is compatible with project plan
            if hasattr(project_type, 'default_plan') and template.compatible_plans:
                if project_type.default_plan not in template.compatible_plans:
                    raise ValidationError('Selected template is not compatible with your project plan.')
        
        return template

    def save(self, commit=True):
        project = super().save(commit=False)
        
        if commit:
            project.save()
        return project

class Step5Form(forms.Form):
    """Form for Step 5: Select Web Pages"""
    selected_pages = forms.JSONField(required=False)
    
    def __init__(self, data=None, instance=None, owner=None, *args, **kwargs):
        super().__init__(data, *args, **kwargs)
        self.instance = instance
        self.owner = owner
    
    def clean_selected_pages(self):
        """Validate selected pages data"""
        selected_pages = self.cleaned_data.get('selected_pages', [])
        
        if not selected_pages:
            raise ValidationError("At least one page must be selected.")
        
        if not isinstance(selected_pages, list):
            raise ValidationError("Selected pages must be a list.")
        
        # Validate each page has required fields
        required_fields = ['id', 'name', 'category']
        valid_categories = ['Essential', 'Business', 'Content', 'Social Proof', 'Support', 'Legal']
        
        for i, page in enumerate(selected_pages):
            if not isinstance(page, dict):
                raise ValidationError(f"Page {i+1} must be a valid object.")
            
            for field in required_fields:
                if field not in page or not page[field]:
                    raise ValidationError(f"Page {i+1} is missing required field: {field}")
            
            # Validate category
            if page['category'] not in valid_categories:
                raise ValidationError(f"Page {i+1} has invalid category: {page['category']}")
            
            # Validate ID format (should be alphanumeric with dashes/underscores)
            if not re.match(r'^[a-zA-Z0-9_-]+$', page['id']):
                raise ValidationError(f"Page {i+1} has invalid ID format: {page['id']}")
        
        # Ensure at least one essential page is selected
        essential_pages = [page for page in selected_pages if page.get('is_required', False)]
        if not essential_pages:
            # Check if any essential pages exist in the selection by category
            essential_categories = ['Essential']
            has_essential = any(page.get('category') in essential_categories for page in selected_pages)
            if not has_essential:
                raise ValidationError("At least one essential page (Home, About, or Contact) must be selected.")
        
        # Check for duplicate page IDs
        page_ids = [page['id'] for page in selected_pages]
        if len(page_ids) != len(set(page_ids)):
            raise ValidationError("Duplicate pages are not allowed.")
        
        return selected_pages
    
    def save(self, project):
        """Save selected pages to the project"""
        if not self.is_valid():
            raise ValidationError("Form is not valid")
        
        selected_pages = self.cleaned_data.get('selected_pages', [])
        
        # Save pages to project
        project.pages = selected_pages
        project.save()
        
        print(f"[forms.py] Step5Form - Saved {len(selected_pages)} pages to project {project.uuid}")
        
        return project


class Step6Form(forms.Form):
    """Form for Step 6: Payment Details and Plan Selection"""
    
    # Payment plan selection
    plan = forms.ChoiceField(
        choices=[
            ('Starter', '🚀 Starter Plan - $9/month or $99 one-time'),
            ('Pro', '⭐ Pro Plan - $19/month or $249 one-time'),
            ('E-Commerce', '🛒 E-Commerce Plan - $49/month or $499 one-time'),
        ],
        required=True,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-3 text-base border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition-all duration-200'
        })
    )
    
    # Payment type selection
    payment_type = forms.ChoiceField(
        choices=[
            ('recurring', 'Monthly Subscription'),
            ('one-time', 'One-time Payment'),
        ],
        required=True,
        initial='recurring',
        widget=forms.RadioSelect(attrs={
            'class': 'custom-radio'
        })
    )
    
    # Stripe token (hidden field populated by frontend)
    stripe_token = forms.CharField(
        required=True,
        widget=forms.HiddenInput()
    )
    
    # Cost totals (validated against frontend calculations)
    total_one_time_cost = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=True,
        widget=forms.HiddenInput()
    )
    
    total_recurring_cost = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=True,
        widget=forms.HiddenInput()
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        self.project = kwargs.pop('project', None)
        super().__init__(*args, **kwargs)
        
        # Automatically set the published date and default status
        self.initial['published_date'] = timezone.now()
        self.initial['status'] = 'pending'

    def clean_plan(self):
        plan = self.cleaned_data.get('plan')
        valid_plans = ['Starter', 'Pro', 'E-Commerce']
        if plan not in valid_plans:
            raise ValidationError(f'Invalid plan selected. Must be one of: {valid_plans}')
        return plan

    def clean_stripe_token(self):
        token = self.cleaned_data.get('stripe_token')
        if not token or not token.startswith('tok_'):
            raise ValidationError('Invalid Stripe token provided')
        return token

    def clean_total_one_time_cost(self):
        cost = self.cleaned_data.get('total_one_time_cost')
        if cost < 0:
            raise ValidationError('One-time cost cannot be negative')
        return cost

    def clean_total_recurring_cost(self):
        cost = self.cleaned_data.get('total_recurring_cost')
        if cost < 0:
            raise ValidationError('Recurring cost cannot be negative')
        return cost
    
    #
    def clean_status(self):
        status = self.cleaned_data.get('status')
        if status not in ['pending']:
            raise forms.ValidationError("Status must be 'pending'.")
        return status

    def clean(self):
        cleaned_data = super().clean()
        payment_type = cleaned_data.get('payment_type')
        one_time_cost = cleaned_data.get('total_one_time_cost', Decimal('0'))
        recurring_cost = cleaned_data.get('total_recurring_cost', Decimal('0'))
        
        # Validate that costs match payment type
        if payment_type == 'one-time' and one_time_cost <= 0:
            raise ValidationError('One-time payment selected but no one-time cost provided')
        elif payment_type == 'recurring' and recurring_cost <= 0:
            raise ValidationError('Recurring payment selected but no recurring cost provided')
            
        return cleaned_data

    def save(self, project):
        """Save payment details to project and create subscription if needed"""
        plan = self.cleaned_data['plan']
        payment_type = self.cleaned_data['payment_type']
        stripe_token = self.cleaned_data['stripe_token']
        one_time_cost = self.cleaned_data['total_one_time_cost']
        recurring_cost = self.cleaned_data['total_recurring_cost']
        
        # Update project with payment details
        project.payment_type = payment_type
        project.pricing_summary = {
            'plan': plan,
            'payment_type': payment_type,
            'one_time': float(one_time_cost),
            'recurring': float(recurring_cost),
            'stripe_token': stripe_token
        }
        
        # Create subscription for recurring payments
        if payment_type == 'recurring' and recurring_cost > 0:
            subscription = UserSubscription.objects.create(
                user=self.user,
                subscription_plan=plan.lower(),
                base_price=recurring_cost,
                billing_cycle='monthly',
                subscription_start_date=timezone.now(),
                payment_status='active'
            )
            project.subscription_plan = subscription
        
        project.save()
        return project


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
            return ProjectType.objects.filter(name__icontains=query)
        return ProjectType.objects.all()

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            'project_name', 'project_type', 'description', 'template', 'platform', 'domain',
            'status', 'organization_name', 'organization_type', 'organization_industry',
            'organization_address', 'contact_email', 'contact_phone', 'organization_url',
            'payment_type'
        ]

    def __init__(self, *args, **kwargs):
        # The `owner` should be passed as an additional parameter
        self.owner = kwargs.pop('owner', None)
        super().__init__(*args, **kwargs)

        # Automatically set the published date and default status
        self.initial['published_date'] = timezone.now()
        self.initial['status'] = 'pending'

    # Validation for project_type
    def clean_project_type(self):
        project_type_id = self.cleaned_data.get('project_type')
        try:
            return ProjectType.objects.get(id=project_type_id)
        except ProjectType.DoesNotExist:
            raise forms.ValidationError('Invalid project type selected.')
    
    # Validation for template
    def clean_template(self):
        template = self.cleaned_data.get('template')
        project_type = self.cleaned_data.get('project_type')
        if not Template.objects.filter(id=template.id).exists():
            raise forms.ValidationError('Invalid template selected.')
        if project_type:
            if project_type.default_plan not in (template.compatible_plans or []):
                raise forms.ValidationError('Template incompatible with project type’s plan.')
            if project_type not in template.compatible_project_types.all():
                raise forms.ValidationError('Template incompatible with project type.')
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
                raise forms.ValidationError('Enter a valid domain name (e.g., example.com).')
            if Project.objects.filter(domain=domain).exclude(id=self.instance.id).exists():
                raise forms.ValidationError('This domain is already in use.')
        return domain

    # Validation for platform
    def clean_platform(self):
        platform = self.cleaned_data.get('platform')
        valid_platforms = [choice[0] for choice in WEB_PLATFORM_CHOICES]
        if platform and platform not in valid_platforms:
            raise forms.ValidationError(f"Invalid platform: {platform}. Must be one of {valid_platforms}.")
        return platform
    
    # Allow status='draft' as a valid option and skip payment validation if draft.
    def clean_status(self):
        status = self.cleaned_data.get('status')
        if status not in ['pending', 'draft']:
            raise forms.ValidationError("Status must be 'pending' or 'draft'.")
        return status

    def clean_payment_type(self):
        payment_type = self.cleaned_data.get('payment_type')
        if payment_type not in ['one-time', 'recurring']:
            raise forms.ValidationError("Invalid payment type. Must be 'one-time' or 'recurring'.")
        return payment_type
    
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
        if not instance.published_date and instance.status == 'pending':
            instance.published_date = timezone.now()

        # Automatically assign the owner
        if self.owner:
            instance.owner = self.owner

        # Automatically generate a project name if it's not provided
        if not instance.project_name:
           instance.project_name = instance.owner.generate_project_name()  # Move to User model

        if commit:
            instance.save()
        return instance
    
    def generate_project_name(self):
        project_count = Project.objects.filter(owner=self).count()
        return f"Untitled App {project_count + 1}"

        
##################  Stripe Payment Form ##################
class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = UserSubscription
        fields = ['subscription_plan', 'base_price', 'features_and_upgrades']  # Changed 'price' to 'base_price'

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
    def clean(self):
        cleaned_data = super().clean()
        subscription = UserSubscription(**cleaned_data)
        if subscription.is_renewal_due_soon(days=3):
            self.add_error(None, 'Subscription renewal is due soon. Please review.')
        return cleaned_data
    
    def clean_subscription_plan(self):
        plan = self.cleaned_data.get('subscription_plan')
        if plan not in dict(UserSubscription.SUBSCRIPTION_CHOICES):
            raise forms.ValidationError("Invalid subscription plan.")
        return plan
    
    def clean_base_price(self):  # Changed from clean_price to clean_base_price
        base_price = self.cleaned_data.get('base_price')
        if base_price < 0:  # Adjusted to < 0 to match model validator
            raise forms.ValidationError("Base price cannot be negative.")
        # Ensure base_price is 0 for one-time base packages, handled elsewhere
        return base_price

    def clean_features_and_upgrades(self):
        features_and_upgrades = self.cleaned_data.get('features_and_upgrades')
        try:
            features_dict = features_and_upgrades if isinstance(features_and_upgrades, dict) else json.loads(features_and_upgrades)
            for uuid, price in features_dict.items():
                if not ProjectFeature.objects.filter(uuid=uuid, pricing_type='recurring').exists():
                    raise forms.ValidationError(f"Invalid recurring feature UUID: {uuid}")
                if price < 0:
                    raise forms.ValidationError(f"Price for feature {uuid} cannot be negative.")
            return features_dict
        except json.JSONDecodeError:
            raise forms.ValidationError("Features must be a valid JSON object.")
        
    def save(self, commit=True):
        subscription = super().save(commit=False)
        # User must be set by the view beforehand
        if not subscription.user:
            raise ValidationError("User must be specified.")
        
        # Set subscription user, dates and status
        subscription.user = self.user
        subscription.subscription_start_date = timezone.now()
        subscription.subscription_end_date = timezone.now() + timezone.timedelta(days=30)
        subscription.payment_status = 'active'
        
        # Features are already cleaned and set via form data
        subscription.features = self.cleaned_data['features']
        
        # Base price is set from form data
        subscription.base_price = self.cleaned_data['base_price']
        
        # Total price calculated based on base + recurring features (handled by model save)
        if commit:
            subscription.save()  # Model's save method calculates total_price
        return subscription
    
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
            return ProjectType.objects.filter(name__icontains=query)
        return ProjectType.objects.all()

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = [
            'project_name', 'project_type', 'description', 'template', 'platform', 'domain',
            'status', 'organization_name', 'organization_type', 'organization_industry',
            'organization_address', 'contact_email', 'contact_phone', 'organization_url',
            'payment_type'
        ]

    def __init__(self, *args, **kwargs):
        # The `owner` should be passed as an additional parameter
        self.owner = kwargs.pop('owner', None)
        super().__init__(*args, **kwargs)

        # Automatically set the published date and default status
        self.initial['published_date'] = timezone.now()
        self.initial['status'] = 'pending'

    # Validation for project_type
    def clean_project_type(self):
        project_type_id = self.cleaned_data.get('project_type')
        try:
            return ProjectType.objects.get(id=project_type_id)
        except ProjectType.DoesNotExist:
            raise forms.ValidationError('Invalid project type selected.')
    
    # Validation for template
    def clean_template(self):
        template = self.cleaned_data.get('template')
        project_type = self.cleaned_data.get('project_type')
        if not Template.objects.filter(id=template.id).exists():
            raise forms.ValidationError('Invalid template selected.')
        if project_type:
            if project_type.default_plan not in (template.compatible_plans or []):
                raise forms.ValidationError('Template incompatible with project type’s plan.')
            if project_type not in template.compatible_project_types.all():
                raise forms.ValidationError('Template incompatible with project type.')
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
                raise forms.ValidationError('Enter a valid domain name (e.g., example.com).')
            if Project.objects.filter(domain=domain).exclude(id=self.instance.id).exists():
                raise forms.ValidationError('This domain is already in use.')
        return domain

    # Validation for platform
    def clean_platform(self):
        platform = self.cleaned_data.get('platform')
        valid_platforms = [choice[0] for choice in WEB_PLATFORM_CHOICES]
        if platform and platform not in valid_platforms:
            raise forms.ValidationError(f"Invalid platform: {platform}. Must be one of {valid_platforms}.")
        return platform
    
    # Allow status='draft' as a valid option and skip payment validation if draft.
    def clean_status(self):
        status = self.cleaned_data.get('status')
        if status not in ['pending', 'draft']:
            raise forms.ValidationError("Status must be 'pending' or 'draft'.")
        return status

    def clean_payment_type(self):
        payment_type = self.cleaned_data.get('payment_type')
        if payment_type not in ['one-time', 'recurring']:
            raise forms.ValidationError("Invalid payment type. Must be 'one-time' or 'recurring'.")
        return payment_type
    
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
        if not instance.published_date and instance.status == 'pending':
            instance.published_date = timezone.now()

        # Automatically assign the owner
        if self.owner:
            instance.owner = self.owner

        # Automatically generate a project name if it's not provided
        if not instance.project_name:
           instance.project_name = instance.owner.generate_project_name()  # Move to User model

        if commit:
            instance.save()
        return instance
    
    def generate_project_name(self):
        project_count = Project.objects.filter(owner=self).count()
        return f"Untitled App {project_count + 1}"

        
##################  Stripe Payment Form ##################
class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = UserSubscription
        fields = ['subscription_plan', 'base_price', 'features_and_upgrades']  # Changed 'price' to 'base_price'
        
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
    def clean(self):
        cleaned_data = super().clean()
        subscription = UserSubscription(**cleaned_data)
        if subscription.is_renewal_due_soon(days=3):
            self.add_error(None, 'Subscription renewal is due soon. Please review.')
        return cleaned_data
    
    def clean_subscription_plan(self):
        plan = self.cleaned_data.get('subscription_plan')
        if plan not in dict(UserSubscription.SUBSCRIPTION_CHOICES):
            raise forms.ValidationError("Invalid subscription plan.")
        return plan
    
    def clean_base_price(self):  # Changed from clean_price to clean_base_price
        base_price = self.cleaned_data.get('base_price')
        if base_price < 0:  # Adjusted to < 0 to match model validator
            raise forms.ValidationError("Base price cannot be negative.")
        # Ensure base_price is 0 for one-time base packages, handled elsewhere
        return base_price

    def clean_features_and_upgrades(self):
        features_and_upgrades = self.cleaned_data.get('features_and_upgrades')
        try:
            features_dict = features_and_upgrades if isinstance(features_and_upgrades, dict) else json.loads(features_and_upgrades)
            for uuid, price in features_dict.items():
                if not ProjectFeature.objects.filter(uuid=uuid, pricing_type='recurring').exists():
                    raise forms.ValidationError(f"Invalid recurring feature UUID: {uuid}")
                if price < 0:
                    raise forms.ValidationError(f"Price for feature {uuid} cannot be negative.")
            return features_dict
        except json.JSONDecodeError:
            raise forms.ValidationError("Features must be a valid JSON object.")
        
    def save(self, commit=True):
        subscription = super().save(commit=False)
        # User must be set by the view beforehand
        if not subscription.user:
            raise ValidationError("User must be specified.")
        
        # Set subscription user, dates and status
        subscription.user = self.user
        subscription.subscription_start_date = timezone.now()
        subscription.subscription_end_date = timezone.now() + timezone.timedelta(days=30)
        subscription.payment_status = 'active'
        
        # Features are already cleaned and set via form data
        subscription.features_and_upgrades = self.cleaned_data['features_and_upgrades']
        
        # Base price is set from form data
        subscription.base_price = self.cleaned_data['base_price']
        
        # Total price calculated based on base + recurring features (handled by model save)
        if commit:
            subscription.save()  # Model's save method calculates total_price
        return subscription
""" 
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

        def clean_subscription_plan(self):
            plan = self.cleaned_data.get('subscription_plan')
            if plan not in dict(UserSubscription.SUBSCRIPTION_CHOICES):
                raise forms.ValidationError("Invalid subscription plan.")
            return plan
        
        def clean_price(self):
            price = self.cleaned_data['price']
            if price <= 0:
                raise forms.ValidationError("Price cannot be negative.")
            return price
        
        def clean_features(self):
            features = self.cleaned_data.get('features')
            try:
                features_dict = json.loads(features) if isinstance(features, str) else features
                for uuid, price in features_dict.items():
                    if not ProjectFeature.objects.filter(uuid=uuid, pricing_type='recurring').exists():
                        raise forms.ValidationError(f"Invalid recurring feature UUID: {uuid}")
                    if price < 0:
                        raise forms.ValidationError(f"Price for feature {uuid} cannot be negative.")
                return features_dict
            except json.JSONDecodeError:
                raise forms.ValidationError("Features must be a valid JSON object.")
            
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
"""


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

class PaymentForm(forms.Form):
    """Comprehensive payment form for Stripe integration"""
    
    # Customer information
    billing_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Full Name on Card'
        })
    )
    
    billing_email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'Email Address'
        })
    )
    
    # Payment details
    stripe_payment_method_id = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )
    
    stripe_token = forms.CharField(
        required=False,
        widget=forms.HiddenInput()
    )
    
    # Plan and pricing
    selected_plan = forms.ChoiceField(
        choices=[
            ('Starter', 'Starter Plan'),
            ('Pro', 'Pro Plan'),
            ('E-Commerce', 'E-Commerce Plan'),
        ],
        required=True
    )
    
    payment_type = forms.ChoiceField(
        choices=[
            ('one-time', 'One-time Payment'),
            ('recurring', 'Monthly Subscription'),
        ],
        required=True,
        initial='recurring'
    )
    
    amount = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=True,
        widget=forms.HiddenInput()
    )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            self.fields['billing_name'].initial = self.user.get_full_name()
            self.fields['billing_email'].initial = self.user.email

    def clean_amount(self):
        amount = self.cleaned_data.get('amount')
        if amount <= 0:
            raise ValidationError('Payment amount must be greater than zero')
        return amount

    def clean(self):
        cleaned_data = super().clean()
        
        # Ensure either token or payment method ID is provided
        token = cleaned_data.get('stripe_token')
        payment_method = cleaned_data.get('stripe_payment_method_id')
        
        if not token and not payment_method:
            raise ValidationError('Payment information is required')
            
        return cleaned_data


class SupportTicketForm(forms.Form):
    """Form for creating support tickets"""
    from .models import SUPPORT_TICKET_CATEGORY_CHOICES, SUPPORT_TICKET_PRIORITY_CHOICES
    
    subject = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Enter subject'
        })
    )
    
    category = forms.ChoiceField(
        choices=SUPPORT_TICKET_CATEGORY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    priority = forms.ChoiceField(
        choices=SUPPORT_TICKET_PRIORITY_CHOICES,
        initial='medium',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'rows': 5,
            'placeholder': 'Please describe your issue or request in detail...'
        })
    )
    
    related_project = forms.ModelChoiceField(
        queryset=Project.objects.none(),  # Will be set in __init__
        required=False,
        empty_label='No related project',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )
    
    def __init__(self, user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if user:
            self.fields['related_project'].queryset = Project.objects.filter(owner=user)
    
    def clean_subject(self):
        subject = self.cleaned_data['subject']
        if len(subject.strip()) < 3:
            raise ValidationError('Subject must be at least 3 characters long.')
        return subject.strip()
    
    def clean_description(self):
        description = self.cleaned_data['description']
        if len(description.strip()) < 10:
            raise ValidationError('Description must be at least 10 characters long.')
        return description.strip()