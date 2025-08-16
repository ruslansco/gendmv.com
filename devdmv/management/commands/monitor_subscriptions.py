from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from devdmv.models import User, UserSubscription


class Command(BaseCommand):
    help = 'Monitor user subscriptions and send alerts for expiring trials/subscriptions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--trial-days',
            type=int,
            default=3,
            help='Days before trial expiration to alert (default: 3)',
        )
        parser.add_argument(
            '--subscription-days',
            type=int,
            default=7,
            help='Days before subscription expiration to alert (default: 7)',
        )
        parser.add_argument(
            '--send-notifications',
            action='store_true',
            help='Actually send notifications to users (default: just report)',
        )

    def handle(self, *args, **options):
        trial_days = options['trial_days']
        subscription_days = options['subscription_days']
        send_notifications = options['send_notifications']
        
        # Find trials ending soon
        trial_cutoff = timezone.now() + timedelta(days=trial_days)
        trials_ending = User.objects.trial_ending_soon(days=trial_days)
        
        # Find subscriptions ending soon
        subscription_cutoff = timezone.now() + timedelta(days=subscription_days)
        subscriptions_ending = UserSubscription.objects.filter(
            is_active=True,
            is_trial=False,
            subscription_end_date__lte=subscription_cutoff,
            subscription_end_date__gt=timezone.now()
        ).select_related('user')
        
        # Report findings
        self.stdout.write(
            self.style.SUCCESS(f'\n🔔 Subscription Monitoring Report\n')
        )
        
        # Trials ending soon
        self.stdout.write(self.style.WARNING(f'⏰ Trials Ending in {trial_days} Days:'))
        if trials_ending.exists():
            for user in trials_ending:
                subscription = user.subscriptions.filter(is_trial=True, is_active=True).first()
                if subscription:
                    days_left = (subscription.subscription_end_date - timezone.now()).days
                    self.stdout.write(
                        f'  • {user.display_name} ({user.email}) - {days_left} days left'
                    )
                    
                    if send_notifications:
                        self.send_trial_expiry_notification(user, days_left)
        else:
            self.stdout.write('  No trials ending soon')
        
        self.stdout.write('')
        
        # Subscriptions ending soon
        self.stdout.write(self.style.WARNING(f'⏰ Subscriptions Ending in {subscription_days} Days:'))
        if subscriptions_ending.exists():
            for subscription in subscriptions_ending:
                user = subscription.user
                days_left = (subscription.subscription_end_date - timezone.now()).days
                self.stdout.write(
                    f'  • {user.display_name} ({user.email}) - '
                    f'{subscription.subscription_plan} - {days_left} days left'
                )
                
                if send_notifications:
                    self.send_subscription_expiry_notification(user, subscription, days_left)
        else:
            self.stdout.write('  No subscriptions ending soon')
        
        # Overall statistics
        self.stdout.write(f'\n{self.style.HTTP_INFO("📊 Subscription Statistics:")}\n')
        
        total_users = User.objects.count()
        active_subscribers = User.objects.active_subscribers().count()
        trial_users = User.objects.filter(
            subscriptions__is_trial=True,
            subscriptions__is_active=True
        ).distinct().count()
        
        self.stdout.write(f'  Total Users:        {total_users}')
        self.stdout.write(f'  Active Subscribers: {active_subscribers}')
        self.stdout.write(f'  Trial Users:        {trial_users}')
        self.stdout.write(f'  Free Users:         {total_users - active_subscribers - trial_users}')
        
        if active_subscribers > 0:
            conversion_rate = (active_subscribers / total_users) * 100
            self.stdout.write(f'  Conversion Rate:    {conversion_rate:.1f}%')

    def send_trial_expiry_notification(self, user, days_left):
        """Send trial expiry notification"""
        if days_left <= 1:
            title = "⚠️ Your trial expires today!"
            message = "Your free trial expires today. Upgrade now to continue using all features."
        else:
            title = f"⏰ Your trial expires in {days_left} days"
            message = f"Your free trial expires in {days_left} days. Upgrade now to continue enjoying premium features."
        
        user.create_notification(
            notification_type='subscription',
            title=title,
            message=message,
            link='/subscription/upgrade/',
            sender='DevDMV Billing'
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'    ✓ Sent trial expiry notification to {user.email}')
        )

    def send_subscription_expiry_notification(self, user, subscription, days_left):
        """Send subscription expiry notification"""
        if days_left <= 1:
            title = "⚠️ Your subscription expires today!"
            message = f"Your {subscription.subscription_plan} subscription expires today. Renew now to avoid service interruption."
        else:
            title = f"⏰ Your subscription expires in {days_left} days"
            message = f"Your {subscription.subscription_plan} subscription expires in {days_left} days. Renew now to continue your service."
        
        user.create_notification(
            notification_type='subscription',
            title=title,
            message=message,
            link='/subscription/renew/',
            sender='DevDMV Billing'
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'    ✓ Sent subscription expiry notification to {user.email}')
        )
