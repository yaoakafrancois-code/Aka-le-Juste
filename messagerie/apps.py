from django.apps import AppConfig


class MessagerieConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "messagerie"
    verbose_name = "Messages WhatsApp"

    def ready(self):
        from . import signaux  # noqa: F401
