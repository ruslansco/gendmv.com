python manage.py runserver
python manage.py tailwind start
devdmv.com % celery -A devdmv worker -l info
python manage.py run_command create_features create_project_types create_groups create_template_categories create_templates assign_recommended_templates update_domain_pricing