### ⚙️ **Django App Deployment Guide**

This guide provides a step-by-step process for deploying a Django application on an Ubuntu server, specifically tailored for a setup using uWSGI and Nginx.

---

### **1. Initial Setup**

These commands are for the one-time setup of a new Django project.

1.  **Navigate to your web root directory.**
    ```bash
    cd /home/<app_user>/htdocs/
    ```

2.  **Clone your project from the Git repository.** The command history shows examples of cloning from a GitHub URL.
    ```bash
    git clone [https://github.com/your_username/](https://github.com/your_username/)<app_name>.git
    ```

3.  **Create and activate a Python virtual environment** to manage project dependencies. Your history shows using `python3 -m venv` for this.
    ```bash
    python3 -m venv <app_name>_env
    source <app_name>_env/bin/activate
    ```

4.  **Install the required Python packages** from your `requirements.txt` file. The command `pip3 install -r requirements.txt` appears multiple times in your history.
    ```bash
    pip3 install -r requirements.txt
    ```

5.  **Create and configure your `.env` file.** This file contains sensitive information like database credentials and secret keys. The command `nano .env` is used to edit this file.
    ```bash
    nano .env
    ```

6.  **Run database migrations.** Your history shows that you ran `python3 manage.py makemigrations` and `python3 manage.py migrate` to apply database schema changes.
    ```bash
    python3 manage.py makemigrations
    python3 manage.py migrate
    ```

---

### **2. Service Configuration**

This section covers the configuration of Nginx and uWSGI to serve your Django application.

1.  **Create a uWSGI configuration file** for your app. The CloudPanel documentation states that these files should be in `/etc/uwsgi/apps-enabled/` and provides a template for configuration.
    ```bash
    sudo nano /etc/uwsgi/apps-enabled/<app_name>.uwsgi.ini
    ```

    *Example content for `<app_name>.uwsgi.ini`:*

    ```ini
    [uwsgi]
    plugins       = python3
    master        = true
    protocol      = uwsgi
    socket        = 127.0.0.1:<your_app_port>
    wsgi-file     = /home/<app_user>/htdocs/<app_name>/wsgi.py
    home          = /home/<app_user>/htdocs/<app_name>_env/
    uid           = <app_user>
    gid           = www-data
    vacuum        = true
    die-on-term   = true
    enable-threads = true
    ```

2.  **Create an Nginx configuration file** to act as a reverse proxy for your app. The CloudPanel instructions note that you may need to adjust your existing vhost file to point to the uWSGI service.

    ```bash
    sudo nano /etc/nginx/sites-available/<app_name>.conf
    ```

    *Example content for `<app_name>.conf` from CloudPanel documentation:*

    ```nginx
    server {
        listen 80;
        listen [::]:80;
        listen 443 ssl http2;
        listen [::]:443 ssl http2;
        server_name yourdomain.com [www.yourdomain.com](https://www.yourdomain.com);
        
        # Other CloudPanel specific settings may be here
        # ...

        location / {
            include uwsgi_params;
            uwsgi_pass 127.0.0.1:<your_app_port>;
        }

        location /static/ {
            alias /home/<app_user>/htdocs/<app_name>/static/;
        }
    }
    ```

3.  **Test the Nginx configuration for syntax errors** and then **reload the service.** Your history shows using `sudo nginx -t` to test the configuration and `sudo systemctl reload nginx` to apply the changes.
    ```bash
    sudo nginx -t
    sudo systemctl reload nginx
    ```

---

### **3. Deployment & Maintenance**

Use these commands for updating your application and managing services.

1.  **Navigate to your project directory.**
    ```bash
    cd /home/<app_user>/htdocs/<app_name>/
    ```

2.  **Pull the latest changes from your Git repository.** The command `git pull origin main` is used for this purpose.
    ```bash
    git pull origin main
    ```

3.  **Apply any new database migrations.**
    ```bash
    python3 manage.py makemigrations
    python3 manage.py migrate
    ```

4.  **Reload uWSGI to apply code changes.** The CloudPanel guide specifies to restart the uWSGI service with `systemctl restart uwsgi`.
    ```bash
    sudo systemctl restart uwsgi
    ```

5.  **Restart Nginx.** The command history shows `sudo systemctl restart nginx` being used often to restart the service.
    ```bash
    sudo systemctl restart nginx
    ```

6.  **Check the status of your services and view logs for debugging.** The CloudPanel documentation suggests using `netstat` to check if uWSGI is listening on the correct port and `systemctl status` to check the service status.
    * Check uWSGI service: `sudo systemctl status uwsgi`
    * Check uWSGI port: `netstat -tulpn | grep uwsgi`
    * To view uWSGI logs: `cat /var/log/uwsgi/app/<app_name>.uwsgi.log`

---

### **4. Permissions**

Correct permissions are essential for the application and web server to function correctly.

* **Change ownership of project files** to your app user.
    ```bash
    sudo chown -R <app_user>:<app_user> /home/<app_user>/htdocs/<app_name>
    ```

* **Change ownership of the media directory** to the Nginx user (`www-data`) so it can serve user-uploaded files.
    ```bash
    sudo chown -R www-data:www-data /home/<app_user>/htdocs/<app_name>/media
    ```