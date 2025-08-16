#!/usr/bin/env python3
"""
Script to create an admin user and assign them to the 'admin' group.
This allows testing of the admin dashboard functionality.
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'conf.settings')
django.setup()

from django.contrib.auth.models import Group
from devdmv.models import User


def create_admin_user():
    """Create an admin user and assign them to the admin group"""
    
    # Create admin group if it doesn't exist
    admin_group, created = Group.objects.get_or_create(name='admin')
    if created:
        print("✅ Created 'admin' group")
    else:
        print("✅ 'admin' group already exists")
    
    # Check if admin user already exists
    admin_email = 'admin@devdmv.com'
    
    try:
        admin_user = User.objects.get(email=admin_email)
        print(f"✅ Admin user {admin_email} already exists")
    except User.DoesNotExist:
        # Create admin user
        admin_user = User(
            username='admin',
            email=admin_email,
            first_name='Admin',
            last_name='User',
            is_staff=True,
            is_superuser=True,
            is_email_verified=True
        )
        admin_user.set_password('admin123')  # Hash the password
        admin_user.save()
        print(f"✅ Created admin user: {admin_email}")
        print(f"🔑 Password: admin123 (CHANGE THIS IN PRODUCTION!)")
    
    # Add user to admin group
    if not admin_user.groups.filter(name='admin').exists():
        admin_user.groups.add(admin_group)
        print(f"✅ Added {admin_email} to admin group")
    else:
        print(f"✅ {admin_email} is already in admin group")
    
    print(f"\n🎉 Admin setup complete!")
    print(f"📧 Email: {admin_email}")
    print(f"🔑 Password: admin123")
    print(f"🌐 Admin Dashboard: http://localhost:8000/admin/dashboard/")
    print(f"⚙️  Django Admin: http://localhost:8000/admin/")
    
    return admin_user


if __name__ == '__main__':
    try:
        admin_user = create_admin_user()
        
        # Display some stats
        total_users = User.objects.count()
        print(f"\n📊 Current Stats:")
        print(f"   Total Users: {total_users}")
        print(f"   Admin Users: {User.objects.filter(groups__name='admin').count()}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
