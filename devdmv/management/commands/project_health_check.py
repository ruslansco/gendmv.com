from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from devdmv.models import Project, User


class Command(BaseCommand):
    help = 'Check project health and identify stalled or problematic projects'

    def add_arguments(self, parser):
        parser.add_argument(
            '--stalled-days',
            type=int,
            default=7,
            help='Days without activity to consider a project stalled (default: 7)',
        )
        parser.add_argument(
            '--detailed',
            action='store_true',
            help='Show detailed information for each project',
        )
        parser.add_argument(
            '--send-reminders',
            action='store_true',
            help='Send reminder notifications to project owners',
        )

    def handle(self, *args, **options):
        stalled_days = options['stalled_days']
        detailed = options['detailed']
        send_reminders = options['send_reminders']
        
        stalled_cutoff = timezone.now() - timedelta(days=stalled_days)
        
        # Get project statistics
        projects = Project.objects.all()
        total_projects = projects.count()
        
        # Categorize projects
        draft_projects = projects.filter(status='draft')
        active_projects = projects.filter(status='active')
        completed_projects = projects.filter(status__in=['completed', 'published'])
        stalled_projects = projects.filter(
            status__in=['draft', 'active'],
            updated_date__lt=stalled_cutoff
        )
        
        # Projects needing attention
        revision_needed = projects.filter(status='revision_needed')
        under_review = projects.filter(status='under_review')
        
        # Report header
        self.stdout.write(
            self.style.SUCCESS(f'\n🏗️  Project Health Check Report\n')
        )
        
        # Overall statistics
        self.stdout.write(self.style.HTTP_INFO('📊 Project Overview:'))
        self.stdout.write(f'  Total Projects:       {total_projects}')
        self.stdout.write(f'  Draft Projects:       {draft_projects.count()}')
        self.stdout.write(f'  Active Projects:      {active_projects.count()}')
        self.stdout.write(f'  Completed Projects:   {completed_projects.count()}')
        self.stdout.write(f'  Stalled Projects:     {stalled_projects.count()} (>{stalled_days} days)')
        self.stdout.write(f'  Needs Revision:       {revision_needed.count()}')
        self.stdout.write(f'  Under Review:         {under_review.count()}')
        
        # Completion rate
        if total_projects > 0:
            completion_rate = (completed_projects.count() / total_projects) * 100
            self.stdout.write(f'  Completion Rate:      {completion_rate:.1f}%')
        
        # Stalled projects
        if stalled_projects.exists():
            self.stdout.write(f'\n{self.style.WARNING("⚠️  Stalled Projects:")}\n')
            
            for project in stalled_projects.select_related('owner'):
                days_stalled = (timezone.now() - project.updated_date).days
                progress = project.progress_percentage
                
                self.stdout.write(
                    f'  • {project.project_name or "Unnamed Project"} '
                    f'({project.owner.display_name}) - {days_stalled} days, {progress:.0f}% complete'
                )
                
                if detailed:
                    self.stdout.write(f'    Status: {project.status_display}')
                    self.stdout.write(f'    Current Step: {project.current_step}/{project.total_steps}')
                    self.stdout.write(f'    Last Updated: {project.updated_date.strftime("%Y-%m-%d %H:%M")}')
                    if project.organization_name:
                        self.stdout.write(f'    Organization: {project.organization_name}')
                    self.stdout.write('')
                
                if send_reminders:
                    self.send_stalled_project_reminder(project, days_stalled)
        
        # Projects needing attention
        attention_projects = revision_needed.count() + under_review.count()
        if attention_projects > 0:
            self.stdout.write(f'\n{self.style.WARNING("🔍 Projects Needing Attention:")}\n')
            
            if revision_needed.exists():
                self.stdout.write('  Revision Needed:')
                for project in revision_needed.select_related('owner'):
                    self.stdout.write(f'    • {project.project_name} ({project.owner.display_name})')
            
            if under_review.exists():
                self.stdout.write('  Under Review:')
                for project in under_review.select_related('owner'):
                    self.stdout.write(f'    • {project.project_name} ({project.owner.display_name})')
        
        # User engagement analysis
        self.stdout.write(f'\n{self.style.HTTP_INFO("👥 User Engagement:")}\n')
        
        # Users with multiple projects
        active_users = User.objects.filter(user_projects__isnull=False).distinct()
        multi_project_users = []
        
        for user in active_users:
            project_count = user.user_projects.count()
            if project_count > 1:
                multi_project_users.append((user, project_count))
        
        multi_project_users.sort(key=lambda x: x[1], reverse=True)
        
        if multi_project_users:
            self.stdout.write('  Top Users by Project Count:')
            for user, count in multi_project_users[:5]:
                completed_count = user.user_projects.filter(status__in=['completed', 'published']).count()
                self.stdout.write(f'    • {user.display_name}: {count} projects ({completed_count} completed)')
        
        # Success metrics
        self.stdout.write(f'\n{self.style.SUCCESS("✅ Success Metrics:")}\n')
        
        if total_projects > 0:
            avg_progress = projects.aggregate(
                avg_progress=timezone.now().replace(microsecond=0)  # Placeholder for actual calculation
            )
            
            # Calculate average steps completed
            total_steps_completed = sum(len(p.completed_steps or []) for p in projects)
            total_possible_steps = projects.count() * 6  # Assuming 6 total steps
            
            if total_possible_steps > 0:
                avg_step_completion = (total_steps_completed / total_possible_steps) * 100
                self.stdout.write(f'  Average Step Completion: {avg_step_completion:.1f}%')
            
            # Projects completed this month
            this_month = timezone.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            completed_this_month = completed_projects.filter(updated_date__gte=this_month).count()
            self.stdout.write(f'  Completed This Month: {completed_this_month}')

    def send_stalled_project_reminder(self, project, days_stalled):
        """Send reminder notification for stalled project"""
        title = f"🔄 Your project needs attention"
        message = (
            f"Your project '{project.project_name or 'Unnamed Project'}' hasn't been "
            f"updated for {days_stalled} days. Continue where you left off to keep "
            f"your project moving forward."
        )
        
        project.create_notification(
            notification_type='project',
            title=title,
            message=message,
            link=f'/projects/{project.uuid}/continue/',
            sender='DevDMV Project Manager'
        )
        
        self.stdout.write(
            self.style.SUCCESS(f'    ✓ Sent reminder to {project.owner.email}')
        )
