from django import forms
from django.core.exceptions import ValidationError

from core.filieres import filiere_courante, produits_courants
from core.models import Campagne
from core.vues import FormulaireStyle
from producteurs.models import Programme

from .models import Livraison, Lot


class LotForm(FormulaireStyle):
    class Meta:
        model = Lot
        fields = ["magasin", "campagne", "programme", "date_creation", "observations"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["programme"].queryset = Programme.objects.de_la_filiere().filter(actif=True)
        self.fields["programme"].empty_label = "Conventionnel (non certifié)"
        self.fields["campagne"].queryset = Campagne.objects.de_la_filiere()
        if not self.instance.pk:
            self.fields["campagne"].initial = Campagne.objects.active()
        elif self.instance.lignes.exists():
            # Le contenu du lot dépend du magasin, de la campagne et du programme.
            for nom in ("magasin", "campagne", "programme"):
                self.fields[nom].disabled = True


CHAMPS_ANALYSE = {
    "cacao": ["date_analyse", "humidite", "grainage", "taux_moisi", "taux_ardoise", "taux_defauts", "grade",
              "numeros_scelles"],
    "hevea": ["date_analyse", "drc", "humidite", "taux_impuretes", "numeros_scelles"],
    "palmier": ["date_analyse", "taux_murs", "taux_verts", "taux_pourris"],
    "": ["date_analyse", "humidite", "numeros_scelles"],
}


class AnalyseQualiteForm(FormulaireStyle):
    """Analyse qualité d'un lot : les champs dépendent du produit (cacao, café, caoutchouc, régimes)."""

    class Meta:
        model = Lot
        fields = sorted({c for champs in CHAMPS_ANALYSE.values() for c in champs})

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        analyse = self.instance.campagne.infos_produit.analyse if self.instance.campagne_id else ""
        utiles = CHAMPS_ANALYSE.get(analyse, CHAMPS_ANALYSE[""])
        for nom in list(self.fields):
            if nom not in utiles:
                del self.fields[nom]


class LivraisonForm(FormulaireStyle):
    class Meta:
        model = Livraison
        fields = [
            "date", "exportateur", "acheteur", "lots", "numero_connaissement", "statut_sydore", "destination",
            "adresse_destination", "nombre_sacs", "poids_brut", "poids_livre", "prix_kg", "numeros_scelles",
            "transporteur", "immatriculation", "immatriculation_remorque", "chauffeur", "permis_chauffeur",
            "telephone_chauffeur", "poids_reconnu", "numero_ticket_pesee", "observations",
        ]
        widgets = {"lots": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        lots = Lot.objects.filter(statut="ferme", campagne__produit__in=produits_courants())
        if self.instance.pk:
            lots = lots | self.instance.lots.all()
        self.fields["lots"].queryset = lots.distinct().select_related("magasin", "programme")
        self.fields["lots"].label_from_instance = lambda lot: (
            f"{lot.numero} – {lot.magasin.nom} – {lot.type_produit} – {lot.poids_net:,.0f} kg".replace(",", " ")
        )
        self.fields["lots"].help_text = (
            "Seuls les lots fermés sont proposés. Une expédition ne mélange pas certifié et conventionnel."
        )
        f = filiere_courante()
        self.fields["exportateur"].label = f.acheteur
        self.fields["numero_connaissement"].label = f"N° de {f.document_expedition.lower()}"
        self.fields["numero_connaissement"].help_text = (
            "Numéro du connaissement délivré par le Conseil du Café-Cacao." if f.connaissement_ccc
            else "Numéro du document remis au transporteur."
        )
        if not f.connaissement_ccc:
            del self.fields["acheteur"]
            del self.fields["statut_sydore"]
            if not self.instance.pk:
                self.fields["destination"].initial = "usine"

    def clean_poids_livre(self):
        poids = self.cleaned_data["poids_livre"]
        if poids <= 0:
            raise forms.ValidationError("Le poids livré doit être positif.")
        return poids

    def clean_lots(self):
        lots = self.cleaned_data["lots"]
        try:
            Livraison.verifier_lots(lots)
        except ValidationError as e:
            raise forms.ValidationError(e.messages)
        return lots
