# DevDMV Model Enhancements & Management Commands

This document outlines the comprehensive enhancements made to the DevDMV models and the new management commands for system administration.

## 🚀 Model Enhancements

### Custom Managers Added

#### UserManager
- `active_subscribers()` - Get users with active subscriptions
- `trial_ending_soon(days=3)` - Get users whose trials are ending soon
- `by_signup_date(days)` - Get users who signed up in the last N days

#### NotificationManager
- `unread_for_user(user)` - Get unread notifications for a user
- `high_priority()` - Get high priority notifications
- `cleanup_old_read(days=30)` - Clean up old read notifications

#### ProjectManager
- `active_for_user(user)` - Get active projects for a user
- `completed_for_user(user)` - Get completed projects for a user
- `by_status(status)` - Get projects by status
- `needs_attention()` - Get projects that need attention

#### EmailManager
- `pending_send()` - Get emails pending to be sent
- `failed_retryable(max_retries=3)` - Get failed emails that can be retried
- `by_campaign_type(email_type)` - Get emails by campaign type
- `engagement_stats(days=30)` - Get engagement statistics

### Enhanced Model Methods

#### User Model
- `get_unread_notifications_count()` - Count unread notifications
- `get_subscription_status()` - Get detailed subscription status
- `get_project_stats()` - Get user's project statistics
- `can_create_project()` - Check if user can create new project
- `get_available_features()` - Get features available based on subscription
- `is_online()` - Check if user was active recently
- `display_name` property - Get user's display name with fallbacks
- `initials` property - Get user's initials for avatar display
- `get_engagement_stats(days=30)` classmethod - Get system-wide user engagement stats

#### Notification Model
- `age_display` property - Human-readable age of notification
- `priority_level` property - Get notification priority based on type
- `icon_class` property - Get appropriate icon for notification type
- `archive()` - Archive the notification
- `cleanup_old(days=30)` classmethod - Clean up old notifications
- `get_system_stats()` classmethod - Get notification system statistics

#### Project Model
- `progress_percentage` property - Calculate completion progress
- `next_step` property - Get the next incomplete step
- `estimated_completion_date` property - Estimate completion date
- `status_display` property - Human-readable status with emoji
- `get_total_cost()` - Calculate total project cost
- `get_selected_features_by_category()` - Get features grouped by category
- `can_be_published()` - Check if project is ready for publishing
- `get_activity_timeline()` - Get project activity timeline
- `clone(new_name=None)` - Create a copy of the project

#### Email Model
- `delivery_time` property - Get time taken to deliver email
- `engagement_score` property - Calculate email engagement score (0-100)
- `is_marketing_email` property - Check if this is a marketing email
- `get_open_time_delta()` - Get time between delivery and first open
- `get_campaign_stats(email_type=None, days=30)` classmethod - Get email campaign statistics

## 🛠️ Management Commands

### 1. cleanup_old_notifications.py
Clean up old read notifications to improve database performance.

```bash
# Clean up notifications older than 30 days (default)
python manage.py cleanup_old_notifications

# Clean up notifications older than 60 days
python manage.py cleanup_old_notifications --days=60

# Dry run to see what would be deleted
python manage.py cleanup_old_notifications --dry-run
```

### 2. email_analytics.py
Generate comprehensive email campaign performance reports.

```bash
# Generate report for last 7 days (default)
python manage.py email_analytics

# Generate report for last 30 days
python manage.py email_analytics --days=30

# Filter by email type
python manage.py email_analytics --email-type=newsletter

# Output as CSV
python manage.py email_analytics --format=csv
```

### 3. monitor_subscriptions.py
Monitor user subscriptions and send alerts for expiring trials/subscriptions.

```bash
# Monitor subscriptions (just report)
python manage.py monitor_subscriptions

# Send actual notifications to users
python manage.py monitor_subscriptions --send-notifications

# Custom alert timeframes
python manage.py monitor_subscriptions --trial-days=1 --subscription-days=3
```

### 4. project_health_check.py
Check project health and identify stalled or problematic projects.

```bash
# Basic health check
python manage.py project_health_check

# Detailed information for each project
python manage.py project_health_check --detailed

# Send reminder notifications
python manage.py project_health_check --send-reminders

# Custom stalled timeframe
python manage.py project_health_check --stalled-days=14
```

### 5. system_health_check.py
Comprehensive system health check and maintenance recommendations.

```bash
# Basic health check
python manage.py system_health_check

# Verbose output with detailed information
python manage.py system_health_check --verbose

# Include disk usage analysis
python manage.py system_health_check --check-disk
```

## 🔧 Usage Examples

### Using Custom Managers

```python
# Get users whose trials are ending soon
users_ending_trial = User.objects.trial_ending_soon(days=3)

# Get unread notifications for a user
unread_notifications = Notification.objects.unread_for_user(user)

# Get active projects for a user
active_projects = Project.objects.active_for_user(user)

# Get email engagement statistics
email_stats = Email.objects.engagement_stats(days=30)
```

### Using Enhanced Model Methods

```python
# Check user subscription status
user = User.objects.get(email='user@example.com')
status = user.get_subscription_status()

# Get project progress
project = Project.objects.get(uuid='...')
progress = project.progress_percentage
next_step = project.next_step

# Get notification statistics
stats = Notification.get_system_stats()
```

## 📊 Benefits

1. **Improved Performance**: Custom managers provide optimized queries for common operations
2. **Better User Experience**: Helper methods provide useful calculated fields and properties
3. **System Monitoring**: Management commands help monitor system health and performance
4. **Automated Maintenance**: Commands can be scheduled for automatic system maintenance
5. **Analytics**: Built-in analytics methods for tracking engagement and performance
6. **Proactive Management**: Early detection of issues through health checks and monitoring

## 🔄 Recommended Cron Jobs

Set up these management commands to run automatically:

```bash
# Daily cleanup of old notifications
0 2 * * * /path/to/venv/bin/python /path/to/project/manage.py cleanup_old_notifications

# Weekly email analytics report
0 9 * * 1 /path/to/venv/bin/python /path/to/project/manage.py email_analytics --days=7

# Daily subscription monitoring
0 10 * * * /path/to/venv/bin/python /path/to/project/manage.py monitor_subscriptions --send-notifications

# Daily project health check
0 11 * * * /path/to/venv/bin/python /path/to/project/manage.py project_health_check --send-reminders

# Weekly system health check
0 8 * * 1 /path/to/venv/bin/python /path/to/project/manage.py system_health_check --verbose
```

## 📝 Notes

- All helper methods include proper error handling and fallbacks
- Custom managers use efficient database queries with proper indexing
- Management commands provide both verbose and quiet output options
- Statistics methods include percentage calculations and rate metrics
- All datetime operations use timezone-aware calculations
