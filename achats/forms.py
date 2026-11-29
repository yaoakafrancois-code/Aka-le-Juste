from django import forms

from core.filieres import filiere_courante, qualites_courantes
from core.models import Campagne, Cooperative
from core.vues import FormulaireStyle
from producteurs.models import Parcelle, Producteur, Programme

from .models import Achat


class AchatForm(FormulaireStyle):
    class Meta:
        model = Achat
        fields = [
            "date", "campagne", "magasin", "producteur", "parcelle", "nombre_sacs", "poids_brut", "tare",
            "humidite", "refaction", "qualite", "drc", "prix_kg", "programme", "vendre_non_certifie",
            "numero_transaction_tpe", "observations",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["prix_kg"].required = False
        self.fields["programme"].queryset = Programme.objects.de_la_filiere().filter(actif=True)
        self.fields["programme"].empty_label = "Automatique (selon la certification du producteur)"
        self.fields["producteur"].queryset = Producteur.objects.filter(actif=True)
        self.fields["producteur"].label_from_instance = lambda p: (
            f"{p.nom_complet} – {p.code}" + (f" – carte {p.numero_carte_ccc}" if p.numero_carte_ccc else "")
        )
        self.fields["campagne"].queryset = Campagne.objects.de_la_filiere()
        self.fields["qualite"].choices = qualites_courantes()
        f = filiere_courante()
        if f.code != "hevea":
            del self.fields["drc"]
        if not f.connaissement_ccc:
            del self.fields["numero_transaction_tpe"]
        if not self.instance.pk:
            self.fields["campagne"].initial = Campagne.objects.active()
            self.fields["qualite"].initial = self.fields["qualite"].choices[0][0]
        # Limiter les parcelles à celles du producteur choisi.
        producteur_id = self.data.get("producteur") or self.initial.get("producteur") or self.instance.producteur_id
        if producteur_id:
            self.fields["parcelle"].queryset = Parcelle.objects.filter(producteur_id=producteur_id)
        else:
            self.fields["parcelle"].queryset = Parcelle.objects.none()

    def clean(self):
        donnees = super().clean()
        campagne, producteur = donnees.get("campagne"), donnees.get("producteur")
        if (campagne and producteur and campagne.filiere.carte_producteur_obligatoire
                and Cooperative.courante().carte_producteur_obligatoire and not producteur.numero_carte_ccc):
            self.add_error("producteur", "La carte du producteur est obligatoire pour les achats de café-cacao "
                                         "(Conseil du Café-Cacao) : renseignez son n° de carte sur sa fiche.")
        if self.instance.pk and self.instance.lignes_lot.exists():
            raise forms.ValidationError(
                "Cet achat est déjà placé dans un lot : retirez-le du lot avant de le modifier."
            )
        return donnees
