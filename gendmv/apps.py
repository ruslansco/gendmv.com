from django.apps import AppConfig


class GendmvConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'gendmv'
    
    def ready(self):
        import gendmv.signals  # Ensure signals are imported