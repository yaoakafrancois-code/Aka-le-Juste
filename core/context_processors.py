from django.utils import timezone

from .filieres import filiere_courante
from .models import Campagne, Cooperative


def cooperative(request):
    campagne = Campagne.objects.active()
    coop = Cooperative.courante()
    return {
        "cooperative": coop,
        "filiere": filiere_courante(),
        "filieres_coop": coop.liste_filieres,
        "campagne_active": campagne,
        "campagnes_actives": Campagne.objects.de_la_filiere().filter(active=True),
        "prix_du_jour": campagne.prix_applicable(timezone.localdate()) if campagne else None,
    }
