from django.core.management.base import BaseCommand

from messagerie.services import envoyer_en_attente


class Command(BaseCommand):
    help = "Envoie les messages WhatsApp en attente (le mode bureau le fait déjà toutes les minutes)."

    def handle(self, *args, **options):
        self.stdout.write(f"{envoyer_en_attente(limite=500)} message(s) envoyé(s).")
