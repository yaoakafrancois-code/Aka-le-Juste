"""Mise en file des reçus et des avis de paiement WhatsApp, après l'enregistrement d'une pesée ou d'un paiement."""

import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

journal = logging.getLogger(__name__)


def _sans_risque(fonction, objet):
    # Un souci de messagerie ne doit jamais empêcher d'enregistrer une pesée ou un paiement.
    try:
        fonction(objet)
    except Exception:
        journal.exception("Message WhatsApp non préparé")


@receiver(post_save, sender="achats.Achat")
def achat_enregistre(sender, instance, created, **kwargs):
    if created:
        from .services import file_recu

        transaction.on_commit(lambda: _sans_risque(file_recu, instance))


@receiver(post_save, sender="paiements.Paiement")
def paiement_enregistre(sender, instance, created, **kwargs):
    if created:
        from .services import file_paiement

        transaction.on_commit(lambda: _sans_risque(file_paiement, instance))
