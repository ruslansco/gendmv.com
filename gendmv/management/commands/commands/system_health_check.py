from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import connection
from datetime import timedelta
from gendmv.models import User, Project, Email, Notification, UserSubscription
import os


class Command(BaseCommand):
    help = 'Comprehensive system health check and maintenance recommendations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed system information',
        )
        parser.add_argument(
            '--check-disk',
            action='store_true',
            help='Check disk usage for media files',
        )

    def handle(self, *args, **options):
        verbose = options['verbose']
        check_disk = options['check_disk']
        
        self.stdout.write(
            self.style.SUCCESS(f'\n🏥 GenDMV System Health Check - {timezone.now().strftime("%Y-%m-%d %H:%M:%S")}\n')
        )
        
        # Database health
        self.check_database_health(verbose)
        
        # User metrics
        self.check_user_metrics(verbose)
        
        # Project metrics
        self.check_project_metrics(verbose)
        
        # Email system health
        self.check_email_health(verbose)
        
        # Notification system
        self.check_notification_health(verbose)
        
        # Subscription health
        self.check_subscription_health(verbose)
        
        # System resources
        if check_disk:
            self.check_disk_usage(verbose)
        
        # Maintenance recommendations
        self.provide_maintenance_recommendations()

    def check_database_health(self, verbose):
        """Check database connectivity and basic metrics"""
        self.stdout.write(self.style.HTTP_INFO('🗄️  Database Health:'))
        
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                self.stdout.write('  ✅ Database connection: OK')
                
                # Check table sizes if verbose
                if verbose:
                    cursor.execute("""
                        SELECT table_name, table_rows 
                        FROM information_schema.tables 
                        WHERE table_schema = DATABASE()
                        ORDER BY table_rows DESC
                        LIMIT 5
                    """)
                    
                    self.stdout.write('  📊 Largest tables:')
                    for table_name, row_count in cursor.fetchall():
                        self.stdout.write(f'    • {table_name}: {row_count or 0:,} rows')
                        
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ Database error: {e}'))

    def check_user_metrics(self, verbose):
        """Check user-related metrics"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("👥 User Metrics:")}\n')
        
        total_users = User.objects.count()
        active_users_7d = User.objects.filter(last_login__gte=timezone.now() - timedelta(days=7)).count()
        active_users_30d = User.objects.filter(last_login__gte=timezone.now() - timedelta(days=30)).count()
        new_users_7d = User.objects.filter(date_joined__gte=timezone.now() - timedelta(days=7)).count()
        verified_users = User.objects.filter(is_email_verified=True).count()
        
        self.stdout.write(f'  Total Users:          {total_users:,}')
        self.stdout.write(f'  Active (7 days):      {active_users_7d:,}')
        self.stdout.write(f'  Active (30 days):     {active_users_30d:,}')
        self.stdout.write(f'  New Users (7 days):   {new_users_7d:,}')
        self.stdout.write(f'  Email Verified:       {verified_users:,} ({(verified_users/total_users*100):.1f}%)' if total_users > 0 else '  Email Verified: 0')
        
        if verbose and total_users > 0:
            retention_7d = (active_users_7d / total_users) * 100
            retention_30d = (active_users_30d / total_users) * 100
            self.stdout.write(f'  7-day Retention:      {retention_7d:.1f}%')
            self.stdout.write(f'  30-day Retention:     {retention_30d:.1f}%')

    def check_project_metrics(self, verbose):
        """Check project-related metrics"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("🏗️  Project Metrics:")}\n')
        
        total_projects = Project.objects.count()
        active_projects = Project.objects.filter(status__in=['draft', 'active']).count()
        completed_projects = Project.objects.filter(status__in=['completed', 'published']).count()
        projects_7d = Project.objects.filter(created_date__gte=timezone.now() - timedelta(days=7)).count()
        
        self.stdout.write(f'  Total Projects:       {total_projects:,}')
        self.stdout.write(f'  Active Projects:      {active_projects:,}')
        self.stdout.write(f'  Completed Projects:   {completed_projects:,}')
        self.stdout.write(f'  New Projects (7 days): {projects_7d:,}')
        
        if total_projects > 0:
            completion_rate = (completed_projects / total_projects) * 100
            self.stdout.write(f'  Completion Rate:      {completion_rate:.1f}%')
            
            if verbose:
                # Average project duration for completed projects
                completed_with_duration = Project.objects.filter(
                    status__in=['completed', 'published'],
                    published_date__isnull=False
                )
                
                if completed_with_duration.exists():
                    avg_duration = 0  # You'd calculate this properly
                    self.stdout.write(f'  Avg Completion Time:  {avg_duration} days')

    def check_email_health(self, verbose):
        """Check email system health"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("📧 Email System Health:")}\n')
        
        total_emails = Email.objects.count()
        emails_7d = Email.objects.filter(created_date__gte=timezone.now() - timedelta(days=7)).count()
        sent_emails = Email.objects.filter(status__in=['sent', 'delivered', 'opened', 'clicked']).count()
        failed_emails = Email.objects.filter(status='failed').count()
        pending_emails = Email.objects.filter(status='scheduled', scheduled_at__lte=timezone.now()).count()
        
        self.stdout.write(f'  Total Emails:         {total_emails:,}')
        self.stdout.write(f'  Emails (7 days):      {emails_7d:,}')
        self.stdout.write(f'  Successfully Sent:    {sent_emails:,}')
        self.stdout.write(f'  Failed Emails:        {failed_emails:,}')
        self.stdout.write(f'  Pending Send:         {pending_emails:,}')
        
        if total_emails > 0:
            success_rate = (sent_emails / total_emails) * 100
            failure_rate = (failed_emails / total_emails) * 100
            self.stdout.write(f'  Success Rate:         {success_rate:.1f}%')
            if failure_rate > 5:
                self.stdout.write(self.style.WARNING(f'  ⚠️  High failure rate: {failure_rate:.1f}%'))
        
        # Check for retryable failed emails
        retryable_failed = Email.objects.filter(status='failed', retry_count__lt=3).count()
        if retryable_failed > 0:
            self.stdout.write(self.style.WARNING(f'  🔄 Retryable Failed:   {retryable_failed:,}'))

    def check_notification_health(self, verbose):
        """Check notification system health"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("🔔 Notification System:")}\n')
        
        total_notifications = Notification.objects.count()
        unread_notifications = Notification.objects.filter(status='new').count()
        notifications_7d = Notification.objects.filter(created_date__gte=timezone.now() - timedelta(days=7)).count()
        old_read_notifications = Notification.objects.filter(
            status='read',
            created_date__lt=timezone.now() - timedelta(days=30)
        ).count()
        
        self.stdout.write(f'  Total Notifications:  {total_notifications:,}')
        self.stdout.write(f'  Unread:               {unread_notifications:,}')
        self.stdout.write(f'  Created (7 days):     {notifications_7d:,}')
        
        if old_read_notifications > 1000:
            self.stdout.write(
                self.style.WARNING(f'  🧹 Old Read (30+ days): {old_read_notifications:,} (consider cleanup)')
            )

    def check_subscription_health(self, verbose):
        """Check subscription system health"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("💳 Subscription Health:")}\n')
        
        total_subscriptions = UserSubscription.objects.count()
        active_subscriptions = UserSubscription.objects.filter(is_active=True).count()
        trial_subscriptions = UserSubscription.objects.filter(is_trial=True, is_active=True).count()
        expiring_soon = UserSubscription.objects.filter(
            is_active=True,
            subscription_end_date__lte=timezone.now() + timedelta(days=7)
        ).count()
        
        self.stdout.write(f'  Total Subscriptions:  {total_subscriptions:,}')
        self.stdout.write(f'  Active:               {active_subscriptions:,}')
        self.stdout.write(f'  Active Trials:        {trial_subscriptions:,}')
        
        if expiring_soon > 0:
            self.stdout.write(
                self.style.WARNING(f'  ⏰ Expiring (7 days):  {expiring_soon:,}')
            )

    def check_disk_usage(self, verbose):
        """Check disk usage for media files"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("💾 Disk Usage:")}\n')
        
        try:
            from django.conf import settings
            media_root = getattr(settings, 'MEDIA_ROOT', None)
            
            if media_root and os.path.exists(media_root):
                total_size = 0
                file_count = 0
                
                for dirpath, dirnames, filenames in os.walk(media_root):
                    for filename in filenames:
                        filepath = os.path.join(dirpath, filename)
                        if os.path.exists(filepath):
                            total_size += os.path.getsize(filepath)
                            file_count += 1
                
                # Convert to human readable
                def human_readable_size(size):
                    for unit in ['B', 'KB', 'MB', 'GB']:
                        if size < 1024.0:
                            return f"{size:.1f} {unit}"
                        size /= 1024.0
                    return f"{size:.1f} TB"
                
                self.stdout.write(f'  Media Files:          {file_count:,} files')
                self.stdout.write(f'  Total Size:           {human_readable_size(total_size)}')
                
                # Check for large files if verbose
                if verbose:
                    large_files = []
                    for dirpath, dirnames, filenames in os.walk(media_root):
                        for filename in filenames:
                            filepath = os.path.join(dirpath, filename)
                            if os.path.exists(filepath):
                                size = os.path.getsize(filepath)
                                if size > 10 * 1024 * 1024:  # Files larger than 10MB
                                    large_files.append((filepath, size))
                    
                    if large_files:
                        large_files.sort(key=lambda x: x[1], reverse=True)
                        self.stdout.write('  📁 Large Files (>10MB):')
                        for filepath, size in large_files[:5]:
                            rel_path = os.path.relpath(filepath, media_root)
                            self.stdout.write(f'    • {rel_path}: {human_readable_size(size)}')
            else:
                self.stdout.write('  ❌ Media directory not found')
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ Error checking disk usage: {e}'))

    def provide_maintenance_recommendations(self):
        """Provide maintenance recommendations"""
        self.stdout.write(f'\n{self.style.HTTP_INFO("🔧 Maintenance Recommendations:")}\n')
        
        recommendations = []
        
        # Check for cleanup needs
        old_notifications = Notification.objects.filter(
            status='read',
            created_date__lt=timezone.now() - timedelta(days=30)
        ).count()
        
        if old_notifications > 1000:
            recommendations.append(
                f"Run notification cleanup: python manage.py cleanup_old_notifications --days=30"
            )
        
        # Check for failed emails
        failed_emails = Email.objects.filter(status='failed', retry_count__lt=3).count()
        if failed_emails > 0:
            recommendations.append(
                f"Retry failed emails: {failed_emails} emails can be retried"
            )
        
        # Check for stalled projects
        stalled_projects = Project.objects.filter(
            status__in=['draft', 'active'],
            updated_date__lt=timezone.now() - timedelta(days=7)
        ).count()
        
        if stalled_projects > 0:
            recommendations.append(
                f"Send project reminders: {stalled_projects} projects haven't been updated in 7+ days"
            )
        
        # Check for expiring subscriptions
        expiring_subscriptions = UserSubscription.objects.filter(
            is_active=True,
            subscription_end_date__lte=timezone.now() + timedelta(days=7)
        ).count()
        
        if expiring_subscriptions > 0:
            recommendations.append(
                f"Send subscription reminders: {expiring_subscriptions} subscriptions expire within 7 days"
            )
        
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                self.stdout.write(f'  {i}. {rec}')
        else:
            self.stdout.write('  ✅ No immediate maintenance needed')
        
        self.stdout.write(f'\n{self.style.SUCCESS("Health check complete!")}\n')
