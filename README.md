python manage.py runserver
python manage.py tailwind start
gendmv.com % celery -A gendmv worker -l info
python manage.py run_command create_features create_project_types create_groups create_template_categories create_templates assign_recommended_templates update_domain_pricing