import json

from django.db import models


class ConfigurationWhatsApp(models.Model):
    """Réglages de l'API WhatsApp officielle de Meta (WhatsApp Cloud API). Une seule fiche par installation."""

    actif = models.BooleanField(
        "envois WhatsApp activés", default=False,
        help_text="Tant que cette case n'est pas cochée, aucun message n'est envoyé.",
    )
    identifiant_numero = models.CharField(
        "identifiant du numéro (Phone number ID)", max_length=40, blank=True,
        help_text="Meta for Developers → votre application → WhatsApp → Configuration de l'API.",
    )
    jeton_acces = models.TextField(
        "jeton d'accès permanent", blank=True,
        help_text="Jeton d'un « utilisateur système » Meta Business. Il reste enregistré sur cet ordinateur.",
    )
    indicatif_pays = models.CharField("indicatif du pays", max_length=4, default="225",
                                      help_text="Ajouté devant les numéros locaux (225 pour la Côte d'Ivoire).")
    langue = models.CharField("langue des modèles", max_length=10, default="fr")
    version_api = models.CharField("version de l'API Graph", max_length=10, default="v21.0")
    envoyer_recus = models.BooleanField("envoyer le reçu après chaque pesée", default=True)
    envoyer_paiements = models.BooleanField("envoyer un avis après chaque paiement", default=True)
    modele_recu = models.CharField("modèle « reçu de pesée »", max_length=100, default="recu_achat")
    modele_paiement = models.CharField("modèle « paiement »", max_length=100, default="paiement_producteur")
    modele_annonce = models.CharField("modèle « annonce »", max_length=100, default="annonce_cooperative")

    class Meta:
        verbose_name = "configuration WhatsApp"
        verbose_name_plural = "configuration WhatsApp"

    def __str__(self):
        return "WhatsApp " + ("activé" if self.actif else "désactivé")

    @classmethod
    def courante(cls):
        return cls.objects.first() or cls()

    @property
    def prete(self):
        return self.actif and bool(self.identifiant_numero and self.jeton_acces)


class MessageWhatsApp(models.Model):
    """Message en file d'attente ou envoyé. Sans internet, il attend et repart automatiquement."""

    TYPE_CHOICES = [("recu", "Reçu de pesée"), ("paiement", "Paiement"), ("annonce", "Annonce")]
    STATUT_CHOICES = [
        ("en_attente", "En attente"),
        ("envoye", "Envoyé"),
        ("echec", "Échec"),
    ]
    TENTATIVES_MAX = 20

    type_message = models.CharField("type", max_length=10, choices=TYPE_CHOICES)
    producteur = models.ForeignKey("producteurs.Producteur", on_delete=models.SET_NULL, null=True, blank=True,
                                   related_name="messages_whatsapp")
    numero = models.CharField("numéro WhatsApp", max_length=20)
    modele = models.CharField("modèle", max_length=100)
    parametres_json = models.TextField("paramètres du modèle", default="[]")
    apercu = models.TextField("aperçu du message", blank=True)
    statut = models.CharField(max_length=12, choices=STATUT_CHOICES, default="en_attente")
    identifiant_meta = models.CharField("identifiant Meta", max_length=100, blank=True)
    erreur = models.TextField(blank=True)
    tentatives = models.PositiveIntegerField(default=0)
    achat = models.ForeignKey("achats.Achat", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    paiement = models.ForeignKey("paiements.Paiement", on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="+")
    cree_le = models.DateTimeField(auto_now_add=True)
    envoye_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-cree_le"]
        verbose_name = "message WhatsApp"
        verbose_name_plural = "messages WhatsApp"

    def __str__(self):
        return f"{self.get_type_message_display()} → {self.numero} ({self.get_statut_display()})"

    @property
    def parametres(self):
        return json.loads(self.parametres_json or "[]")

    @parametres.setter
    def parametres(self, valeurs):
        self.parametres_json = json.dumps([str(v) for v in valeurs], ensure_ascii=False)
