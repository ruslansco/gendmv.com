from django.apps import AppConfig


class DevdmvConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'devdmv'
    
    def ready(self):
        import devdmv.signals  # Ensure signals are imported