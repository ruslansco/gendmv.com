from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from ...models import TemplateCategory, Template, Notification


class Command(BaseCommand):
    help = 'Clean up old read notifications to improve database performance'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=30,
            help='Number of days to keep read notifications (default: 30)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )

    def handle(self, *args, **options):
        days = options['days']
        dry_run = options['dry_run']
        
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Find notifications to delete
        notifications_to_delete = Notification.objects.filter(
            status='read',
            created_date__lt=cutoff_date
        )
        
        count = notifications_to_delete.count()
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f'DRY RUN: Would delete {count} read notifications older than {days} days'
                )
            )
            if count > 0:
                self.stdout.write('Sample notifications that would be deleted:')
                for notification in notifications_to_delete[:5]:
                    self.stdout.write(f'  - {notification.title}: {notification.created_date}')
        else:
            if count > 0:
                deleted_count, _ = notifications_to_delete.delete()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Successfully deleted {deleted_count} old read notifications'
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING(
                        f'No read notifications older than {days} days found'
                    )
                )
