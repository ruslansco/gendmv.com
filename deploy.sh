#!/bin/bash

# Script to pull changes from Git and redeploy Django application
# Move to the project directory
cd /home/gendmv/htdocs/gendmv.com
#Since the --global flag only applies to the current user, I would suggest trying to use the --system flag with the '*' wildcard that will disable ownership verification for all the users and all the repositories : 
git config --system --add safe.directory '*' 
# Clear all changes
#git checkout -- deploy.sh
git reset --hard HEAD
# Pull changes from Git repository (assuming origin is set to your remote)
git pull origin main
chmod +x deploy.sh
# Create the logs directory before trying to change its ownership
mkdir -p /home/gendmv/htdocs/gendmv.com/logs
sudo chown -R gendmv /home/gendmv/htdocs/gendmv.com/logs
sudo chown -R gendmv /home/gendmv/htdocs/gendmv.com

# Activate your virtual environment (modify the path as needed)
source /home/gendmv/htdocs/gendmv.com/gendmv_env/bin/activate

# Install/update dependencies (if needed)
pip3 install -r requirements.txt

# Apply database migrations (if needed)
python manage.py migrate
#Run management command to create groups
python manage.py run_command create_groups create_features create_project_types  create_template_categories create_templates assign_recommended_templates update_domain_pricing
#python manage.py create_categories
# Collect static files (if needed)
#python manage.py collectstatic --noinput

# Restart the uWSGI server (modify the command as needed)
#sudo systemctl restart uwsgi
sudo systemctl restart gendmv.com-uwsgi.service
sudo systemctl restart nginx
sudo systemctl restart celery-beat
