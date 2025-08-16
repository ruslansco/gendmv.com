from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from devdmv.models import Notification
from django.utils import timezone
from datetime import timedelta
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Create sample notifications for testing the notifications UI'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-email',
            type=str,
            help='Email of the user to create notifications for',
            default='admin@devdmv.com'
        )
        parser.add_argument(
            '--count',
            type=int,
            help='Number of notifications to create',
            default=20
        )

    def handle(self, *args, **options):
        user_email = options['user_email']
        count = options['count']
        
        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User with email {user_email} not found')
            )
            return

        # Sample notification data
        notification_types = ['system', 'project', 'message', 'security', 'payment', 'chat']
        statuses = ['new', 'read']
        
        sample_notifications = [
            {
                'type': 'security',
                'title': 'Security Alert',
                'sender': 'Security Team',
                'message': 'We detected a new login from an unknown device. If this was you, you can ignore this message. Otherwise, please secure your account immediately.',
                'status': 'new'
            },
            {
                'type': 'project',
                'title': 'Project Update',
                'sender': 'Project Manager',
                'message': 'Your project "E-commerce Website" has been approved and development will begin shortly. We\'ll keep you updated on the progress.',
                'status': 'new'
            },
            {
                'type': 'payment',
                'title': 'Payment Processed',
                'sender': 'Billing System',
                'message': 'Your payment of $299.99 for the Premium Development Package has been successfully processed. Receipt #INV-2024-001234',
                'status': 'read'
            },
            {
                'type': 'system',
                'title': 'System Maintenance',
                'sender': 'DevDMV Team',
                'message': 'Scheduled maintenance will occur tonight from 2:00 AM to 4:00 AM EST. Some services may be temporarily unavailable.',
                'status': 'new'
            },
            {
                'type': 'message',
                'title': 'New Message',
                'sender': 'Sarah Johnson',
                'message': 'Hi! I reviewed your project requirements and have some questions about the database structure. Can we schedule a call this week?',
                'status': 'new'
            },
            {
                'type': 'chat',
                'title': 'Chat Message',
                'sender': 'Mike Chen',
                'message': 'The wireframes look great! I\'ve made some minor adjustments to the user flow. Please check the updated version.',
                'status': 'read'
            },
            {
                'type': 'project',
                'title': 'Milestone Completed',
                'sender': 'Development Team',
                'message': 'Great news! The frontend development phase of your project has been completed. You can now preview the initial version.',
                'status': 'read'
            },
            {
                'type': 'system',
                'title': 'Welcome to DevDMV',
                'sender': 'DevDMV Team',
                'message': 'Welcome to DevDMV! We\'re excited to help you build amazing digital products. Get started by creating your first project.',
                'status': 'read'
            },
            {
                'type': 'security',
                'title': 'Password Changed',
                'sender': 'Security System',
                'message': 'Your account password was successfully changed. If you did not make this change, please contact support immediately.',
                'status': 'read'
            },
            {
                'type': 'payment',
                'title': 'Invoice Generated',
                'sender': 'Billing System',
                'message': 'Your invoice for this month has been generated. Amount due: $149.99. Payment is due within 30 days.',
                'status': 'new'
            }
        ]
        
        created_count = 0
        
        for i in range(count):
            # Pick a random sample or create variation
            if i < len(sample_notifications):
                sample = sample_notifications[i]
            else:
                # Create variations of existing samples
                base_sample = random.choice(sample_notifications)
                sample = base_sample.copy()
                sample['message'] = f"{base_sample['message']} (Notification #{i+1})"
            
            # Create notification with some time variation
            created_date = timezone.now() - timedelta(
                days=random.randint(0, 30),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            notification = Notification.objects.create(
                user=user,
                notification_type=sample['type'],
                title=sample['title'],
                sender=sample['sender'],
                message=sample['message'],
                status=sample['status'],
                created_date=created_date
            )
            
            created_count += 1
            
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully created {created_count} sample notifications for {user.email}'
            )
        )
        
        # Show statistics
        total_notifications = Notification.objects.filter(user=user).count()
        unread_count = Notification.objects.filter(user=user, status='new').count()
        
        self.stdout.write(
            self.style.SUCCESS(
                f'User now has {total_notifications} total notifications ({unread_count} unread)'
            )
        )
