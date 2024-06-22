from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from ...models import User

class Command(BaseCommand):
    help = 'Creates new groups'

    def handle(self, *args, **options):
        group_names = ['admin', 'premium', 'free']  # Specify the names of the groups

        for group_name in group_names:
            # Check if the group already exists
            if not Group.objects.filter(name=group_name).exists():
                group = Group.objects.create(name=group_name)
                self.stdout.write(self.style.SUCCESS(f"Group '{group.name}' created successfully."))
            else:
                self.stdout.write(self.style.WARNING(f"Group '{group_name}' already exists."))
                
        #Assign super_admin to 'admin'
        try:
            super_admin = User.objects.get(email='rshak0007@gmail.com')
            admin = Group.objects.get(name='admin')
            super_admin.groups.clear() 
            super_admin.groups.add(admin)
            self.stdout.write(self.style.WARNING(f"User: '{super_admin}' has been added to 'admin' group."))
        except User.DoesNotExist:
            self.stdout.write(self.style.WARNING(f"User: '{super_admin}' is not found."))
            