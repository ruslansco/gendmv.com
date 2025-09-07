from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone
from ...models import User

import logging
logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Creates default groups and assigns initial users'

    def add_arguments(self, parser):
        parser.add_argument(
            '--groups',
            nargs='+',
            default=['admin', 'support', 'enterprise', 'pro', 'basic', 'free'],
            help='List of group names to create (default: admin support enterprise pro basic free)'
        )
        
    def handle(self, *args, **options):
        group_names = options['groups']
        support_users = [
            {
                "first_name": "David",
                "last_name": "Roberts",
                "username": "david_roberts",
                "email": "david.roberts@gendmv.com",
                "full_name": "David Roberts",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/profile-3.jpeg",
                "date_of_birth": "1985-05-15",
                "city": "Takoma Park",
                "state": "MD",
                "country": "US",
                "zipcode": "120901",
                "website": "https://gendmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Software Developers, Application",
                "job_occupation": "Architecture and Engineering",
                "work_place": "GenDMV",
                "bio": "Software engineer with 10 years of experience.",
                "telegram_url": '-4556976181'
            },
            {
                "first_name": "Emma",
                "last_name": "Davis",
                "username": "emma_davis",
                "email": "emma.davis@gendmv.com",
                "full_name": "Emma Davis",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-4.jpeg",
                "date_of_birth": "1996-08-25",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://gendmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Computer and Information Systems Managers",
                "job_occupation": "Management",
                "work_place": "GenDMV",
                "bio": "Project manager with 5 years of experience.",
                "telegram_url": ""
            },
            {
                "first_name": "Olivia",
                "last_name": "Brown",
                "username": "olivia_brown",
                "email": "olivia.brown@gendmv.com",
                "full_name": "Olivia Brown",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-9.jpeg",
                "date_of_birth": "1998-08-25",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://gendmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "GenDMV",
                "bio": "",
                "telegram_url": ""
            },
            {
                "first_name": "Aliya",
                "last_name": "Williams",
                "username": "aliya_williams",
                "email": "aliya.williams@gendmv.com",
                "full_name": "Aliya Williams",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-16.jpeg",
                "date_of_birth": "1994-02-23",
                "city": "Silver Spring",
                "state": "MD",
                "country": "US",
                "zipcode": "20912",
                "website": "https://gendmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "GenDMV",
                "bio": "",
                "telegram_url": ""
            },
            {
                "first_name": "Chris",
                "last_name": "Knight",
                "username": "chris_knight",
                "email": "chris.knight@gendmv.com",
                "full_name": "Chris Knight",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/profile-21.jpeg",
                "date_of_birth": "2004-02-12",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://gendmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "GenDMV",
                "bio": "",
                "telegram_url": ""
            }
        ]
        # Create groups
        for group_name in group_names:
            try:
                group, created = Group.objects.get_or_create(name=group_name)
                if created:
                    self.stdout.write(self.style.SUCCESS(f"Created group '{group_name}'"))
                else:
                    self.stdout.write(self.style.WARNING(f"Group '{group_name}' already exists"))
            except Exception as e:
                logger.error(f"Error creating group '{group_name}': {str(e)}")
                self.stdout.write(self.style.ERROR(f"Failed to create group '{group_name}': {str(e)}"))
                
        # Create and assign super admin
        with transaction.atomic():
            try:
                super_admin, created = User.objects.get_or_create(
                    email='rshak0007@gmail.com',
                    defaults={
                        'first_name': 'Russ',
                        'last_name': 'Admin',
                        'username': 'rshak0001',
                        'profile_picture': 'default_images/face_images/default-user-image.png',
                        'is_email_verified': True,
                        'is_phone_verified': True,
                        'date_joined': timezone.now(),
                    }
                )
                if created:
                    super_admin.set_password('default_password123')  # Set a default password
                    self.stdout.write(self.style.SUCCESS(f"Created super admin '{super_admin.username}'"))
                else:
                    self.stdout.write(self.style.WARNING(f"Super admin '{super_admin.username}' already exists"))

                admin_group = Group.objects.get(name='admin')
                super_admin.groups.clear()
                super_admin.groups.add(admin_group)
                super_admin.is_superuser = True
                super_admin.is_staff = True
                super_admin.save()
                self.stdout.write(self.style.SUCCESS(f"Assigned '{super_admin.username}' to 'admin' group"))
            except Exception as e:
                logger.error(f"Error processing super admin: {str(e)}", exc_info=True)
                self.stdout.write(self.style.ERROR(f"Failed to process super admin: {str(e)}"))

        # Create and assign support users
        try:
            support_group = Group.objects.get(name='support')
            for user_data in support_users:
                with transaction.atomic():
                    username = user_data['username']
                    user, created = User.objects.get_or_create(
                        username=username,
                        email=user_data['email'],
                        defaults={
                            'first_name': user_data['first_name'],
                            'last_name': user_data['last_name'],
                            'full_name': user_data.get('full_name', ''),
                            'phone_number': user_data.get('phone_number', ''),
                            'profile_picture': user_data.get('profile_picture', 'default_images/face_images/default-user-image.png'),
                            'date_of_birth': user_data.get('date_of_birth'),
                            'city': user_data.get('city', ''),
                            'state': user_data.get('state', ''),
                            'country': user_data.get('country', 'US'),
                            'zipcode': user_data.get('zipcode', ''),
                            'website': user_data.get('website', ''),
                            'preferred_contact_method': user_data.get('preferred_contact_method', 'email'),
                            'is_email_verified': user_data.get('is_email_verified', False),
                            'is_phone_verified': user_data.get('is_phone_verified', False),
                            'job': user_data.get('job', ''),
                            'job_occupation': user_data.get('job_occupation', ''),
                            'work_place': user_data.get('work_place', ''),
                            'bio': user_data.get('bio', ''),
                            'telegram_url': user_data.get('telegram_url', ''),
                            'date_joined': timezone.now(),
                        }
                    )
                    if created:
                        user.set_password('default_password123')  # Set a default password
                        user.groups.add(support_group)
                        user.save()
                        self.stdout.write(self.style.SUCCESS(f"Created support user '{username}' and added to 'support' group"))
                    else:
                        if support_group not in user.groups.all():
                            user.groups.add(support_group)
                            user.save()
                            self.stdout.write(self.style.SUCCESS(f"Added existing user '{username}' to 'support' group"))
                        else:
                            self.stdout.write(self.style.WARNING(f"Support user '{username}' already exists and is in 'support' group"))
        except Exception as e:
            logger.error(f"Error processing support users: {str(e)}", exc_info=True)
            self.stdout.write(self.style.ERROR(f"Failed to process support users: {str(e)}"))