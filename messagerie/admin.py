from django import forms
from django.contrib import admin

from .models import ConfigurationWhatsApp, MessageWhatsApp


class ConfigurationForm(forms.ModelForm):
    class Meta:
        model = ConfigurationWhatsApp
        fields = "__all__"
        widgets = {"jeton_acces": forms.PasswordInput(render_value=True, attrs={"size": 60})}


@admin.register(ConfigurationWhatsApp)
class ConfigurationWhatsAppAdmin(admin.ModelAdmin):
    form = ConfigurationForm
    list_display = ("__str__", "identifiant_numero", "envoyer_recus", "envoyer_paiements")
    fieldsets = (
        (None, {"fields": ("actif", "envoyer_recus", "envoyer_paiements")}),
        ("Compte WhatsApp Business (Meta)", {"fields": ("identifiant_numero", "jeton_acces", "indicatif_pays",
                                                         "version_api")}),
        ("Modèles de messages approuvés par Meta", {"fields": ("langue", "modele_recu", "modele_paiement",
                                                               "modele_annonce")}),
    )

    def has_add_permission(self, request):
        return not ConfigurationWhatsApp.objects.exists()


@admin.register(MessageWhatsApp)
class MessageWhatsAppAdmin(admin.ModelAdmin):
    list_display = ("cree_le", "type_message", "producteur", "numero", "statut", "tentatives")
    list_filter = ("statut", "type_message")
    search_fields = ("numero", "producteur__nom", "producteur__code")
    readonly_fields = [f.name for f in MessageWhatsApp._meta.fields]
