from core.filieres import PRODUITS, produits_courants
from core.models import Campagne
from core.vues import FormulaireStyle

from .models import AugmentationQuota, CertificationProducteur, Parcelle, Producteur, Programme


class ProducteurForm(FormulaireStyle):
    class Meta:
        model = Producteur
        fields = [
            "code", "nom", "prenoms", "sexe", "date_naissance", "telephone", "accepte_whatsapp",
            "telephone_whatsapp", "numero_piece",
            "numero_carte_ccc", "section", "village", "date_adhesion", "actif",
        ]


class ParcelleForm(FormulaireStyle):
    class Meta:
        model = Parcelle
        fields = [
            "producteur", "code", "culture", "localite", "superficie_ha", "latitude", "longitude", "polygone_geojson",
            "annee_creation", "nombre_plants", "certifiee", "statut_eudr",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        cultures = produits_courants()
        self.fields["culture"].choices = [(c, PRODUITS[c].nom) for c in cultures]
        if not self.instance.pk:
            self.fields["culture"].initial = cultures[0]


class CertificationForm(FormulaireStyle):
    class Meta:
        model = CertificationProducteur
        fields = [
            "producteur", "programme", "campagne", "statut", "niveau", "numero_membre", "superficie_certifiee_ha",
            "production_estimee_kg", "date_inspection_interne", "date_audit", "observations",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["campagne"].queryset = Campagne.objects.de_la_filiere()
        self.fields["programme"].queryset = Programme.objects.de_la_filiere()
        if not self.instance.pk:
            self.fields["campagne"].initial = Campagne.objects.active()


class AugmentationQuotaForm(FormulaireStyle):
    class Meta:
        model = AugmentationQuota
        fields = ["certification", "quantite_kg", "motif", "justification", "rendement_constate_kg_ha",
                  "date_inspection", "inspecteur", "piece_jointe"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["certification"].queryset = CertificationProducteur.objects.filter(
            statut="certifie", campagne__produit__in=produits_courants(),
        ).select_related("producteur", "programme", "campagne")
        self.fields["certification"].label_from_instance = lambda c: (
            f"{c.producteur.nom_complet} ({c.producteur.code}) – {c.programme.code} {c.campagne}"
        )
