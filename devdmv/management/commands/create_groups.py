from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options):
        support_users = [
            {
                "first_name": "David",
                "last_name": "Roberts",
                "username": "david_roberts",
                "email": "david.roberts@devdmv.com",
                "full_name": "David Roberts",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/profile-3.jpeg",
                "date_of_birth": "1985-05-15",
                "city": "Takoma Park",
                "state": "MD",
                "country": "US",
                "zipcode": "120901",
                "website": "https://devdmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Software Developers, Application",
                "job_occupation": "Architecture and Engineering",
                "work_place": "DevDMV",
                "bio": "Software engineer with 10 years of experience.",
                "telegram_url": '-4556976181'
            },
            {
                "first_name": "Emma",
                "last_name": "Davis",
                "username": "emma_davis",
                "email": "emma.davis@devdmv.com",
                "full_name": "Emma Davis",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-4.jpeg",
                "date_of_birth": "1996-08-25",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://devdmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Computer and Information Systems Managers",
                "job_occupation": "Management",
                "work_place": "DevDMV",
                "bio": "Project manager with 5 years of experience.",
                "telegram_url": ""
            },
            {
                "first_name": "Olivia",
                "last_name": "Brown",
                "username": "olivia_brown",
                "email": "olivia.brown@devdmv.com",
                "full_name": "Olivia Brown",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-9.jpeg",
                "date_of_birth": "1998-08-25",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://devdmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "DevDMV",
                "bio": "",
                "telegram_url": ""
            },
            {
                "first_name": "Aliya",
                "last_name": "Williams",
                "username": "aliya_williams",
                "email": "aliya.williams@devdmv.com",
                "full_name": "Aliya Williams",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/female-16.jpeg",
                "date_of_birth": "1994-02-23",
                "city": "Silver Spring",
                "state": "MD",
                "country": "US",
                "zipcode": "20912",
                "website": "https://devdmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "DevDMV",
                "bio": "",
                "telegram_url": ""
            },
            {
                "first_name": "Chris",
                "last_name": "Knight",
                "username": "chris_knight",
                "email": "chris.knight@devdmv.com",
                "full_name": "Chris Knight",
                "phone_number": "2028886634",
                "profile_picture": "default_images/face_images/profile-21.jpeg",
                "date_of_birth": "2004-02-12",
                "city": "Washington",
                "state": "DC",
                "country": "US",
                "zipcode": "20011",
                "website": "https://devdmv.com",
                "preferred_contact_method": "email",
                "is_email_verified": True,
                "is_phone_verified": True,
                "job": "Business Operations Specialists, All Other",
                "job_occupation": "Office and Administrative Support",
                "work_place": "DevDMV",
                "bio": "",
                "telegram_url": ""
            }
        ]
        group_names = ['admin', 'support', 'enterprise', 'pro', 'basic', 'free']  # Specify the names of the groups
        
        for group_name in group_names:
            # Check if the group already exists
            if not Group.objects.filter(name=group_name).exists():
                group = Group.objects.create(name=group_name)
                self.stdout.write(self.style.SUCCESS(f"Group '{group.name}' created successfully."))
            else:
                self.stdout.write(self.style.WARNING(f"Group '{group_name}' already exists."))
                
        #Assign super_admin to 'admin'
        try:
            super_admin, created = User.objects.get_or_create(
                email='rshak0007@gmail.com',
                defaults= {
                    'first_name': 'Russ',
                    'last_name': 'Admin',
                    'username': 'rshak0001',
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'User "{super_admin}" created successfully.'))
            else:
                self.stdout.write(self.style.SUCCESS(f'Feature "{super_admin}" already exists.'))

            admin_group = Group.objects.get(name='admin')
            super_admin.groups.clear() 
            super_admin.groups.add(admin_group)
            super_admin.is_superuser = True
            super_admin.is_staff = True
            super_admin.save()
            self.stdout.write(self.style.WARNING(f"User: '{super_admin}' has been added to 'admin' group."))
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING(f"User Super Admin is not found."))
        

        support_group = Group.objects.get(name='support')
        for user_data in support_users:
            username = user_data['username']
            email = user_data['email']
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    first_name = user_data['first_name'],
                    last_name = user_data['last_name'],
                    username=user_data['username'],
                    email=user_data['email'],
                    full_name=user_data.get('full_name', ''),
                    phone_number=user_data.get('phone_number', ''),
                    profile_picture=user_data.get('profile_picture', 'ai-avatar.jpeg'),
                    date_of_birth=user_data.get('date_of_birth', None),
                    city=user_data.get('city', ''),
                    state=user_data.get('state', ''),
                    country=user_data.get('country', 'US'),
                    zipcode=user_data.get('zipcode', ''),
                    website=user_data.get('website', ''),
                    preferred_contact_method=user_data.get('preferred_contact_method', 'email'),
                    is_email_verified=user_data.get('is_email_verified', False),
                    is_phone_verified=user_data.get('is_phone_verified', False),
                    job=user_data.get('job', ''),
                    job_occupation=user_data.get('job_occupation', ''),
                    work_place=user_data.get('work_place', ''),
                    bio=user_data.get('bio', ''),
                    telegram_url=user_data.get('telegram_url', ''),
                )
                user.groups.add(support_group)
                self.stdout.write(self.style.SUCCESS(f"Support user '{username}' created successfully."))
            else:
                self.stdout.write(self.style.WARNING(f"Support user '{username}' already exists."))