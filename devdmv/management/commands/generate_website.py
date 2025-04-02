from django.core.management.base import BaseCommand
from django.template.loader import render_to_string
from django.conf import settings
import os
import shutil
from models import Project, Template

class Command(BaseCommand):
    help = 'Generates a static website for a given project UUID'

    def add_arguments(self, parser):
        parser.add_argument('project_uuid', type=str, help='UUID of the project to generate')

    def handle(self, *args, **options):
        project_uuid = options['project_uuid']
        try:
            project = Project.objects.get(uuid=project_uuid, status='pending')
        except Project.DoesNotExist:
            self.stderr.write(f"Project with UUID {project_uuid} not found or not in pending status.")
            return

        project.generation_status = 'building'
        project.completion_progress = 10.0
        project.save()

        try:
            # Prepare output directory
            output_dir = os.path.join(settings.MEDIA_ROOT, 'projects', str(project.uuid))
            os.makedirs(output_dir, exist_ok=True)

            # Copy template files
            template = project.template
            template_dir = os.path.join(settings.TEMPLATES[0]['DIRS'][0], 'tailwind/dist', template)
            if os.path.exists(template_dir):
                shutil.copytree(template_dir, output_dir, dirs_exist_ok=True)
            else:
                # Fallback to template_file if directory not found
                shutil.copy(template.template_file.path, os.path.join(output_dir, 'index.html'))

            # Generate dynamic content
            context = {
                'project': project,
                'pages': project.pages,
                'features': [fs.feature for fs in project.feature_selections.all()],
                'organization': {
                    'name': project.organization_name,
                    'email': project.organization_email,
                    'phone': project.organization_phone,
                    'url': project.organization_url,
                },
            }
            html_content = render_to_string(f'tailwind/{template.slug}/index.html', context)

            # Write main index.html
            with open(os.path.join(output_dir, 'index.html'), 'w') as f:
                f.write(html_content)

            # Update project
            project.generated_files = {
                'index': f'/media/projects/{project.uuid}/index.html',
                'styles': f'/media/projects/{project.uuid}/styles.css' if os.path.exists(os.path.join(output_dir, 'styles.css')) else None,
            }
            project.generation_status = 'completed'
            project.completion_progress = 100.0
            project.output = f'https://{project.subdomain}.{settings.BASE_DOMAIN}'
            project.save()

            self.stdout.write(self.style.SUCCESS(f"Successfully generated website for project {project.project_name} at {project.output}"))

        except Exception as e:
            project.generation_status = 'failed'
            project.save()
            self.stderr.write(self.style.ERROR(f"Failed to generate website: {str(e)}"))
            raise