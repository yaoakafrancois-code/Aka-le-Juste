"""Filières gérées par le logiciel : café-cacao, hévéa, palmier à huile.

Une coopérative choisit une ou plusieurs filières. Chaque campagne porte sur un produit, et chaque produit
appartient à une filière : le vocabulaire, les qualités, les programmes de certification, les normes de
rendement et le document d'expédition en découlent. La filière choisie à l'entrée dans le logiciel est la
« filière courante » : les listes, tableaux de bord et formulaires n'affichent qu'elle.
"""

from contextvars import ContextVar
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass(frozen=True)
class Produit:
    code: str
    nom: str
    nom_court: str
    filiere: str
    rendement_max_kg_ha: Decimal
    qualites: tuple
    analyse: str = ""  # « cacao », « hevea », « palmier » : champs d'analyse des lots


@dataclass(frozen=True)
class Filiere:
    code: str
    nom: str
    marque: str
    produits: tuple
    organe: str
    reference_prix: str
    acheteur: str
    document_expedition: str
    souches: tuple
    programmes: tuple = field(default_factory=tuple)
    mois_debut_campagne: int = 1
    couleur: str = "#3e2619"
    connaissement_ccc: bool = False
    carte_producteur_obligatoire: bool = False


QUALITES_CACAO = (("grade1", "Grade I"), ("grade2", "Grade II"), ("hors_standard", "Hors standard"))

PRODUITS = {
    "cacao": Produit("cacao", "Cacao (fèves)", "cacao", "cafe_cacao", Decimal("1000"), QUALITES_CACAO, "cacao"),
    "cafe": Produit("cafe", "Café", "café", "cafe_cacao", Decimal("1000"), (
        ("cafe_cerise", "Café cerise (coque)"),
        ("cafe_vert_g1", "Café vert – grade 1"),
        ("cafe_vert_g2", "Café vert – grade 2"),
        ("cafe_vert_g3", "Café vert – grade 3"),
        ("hors_standard", "Hors standard"),
    )),
    "caoutchouc": Produit("caoutchouc", "Caoutchouc naturel (fonds de tasse)", "caoutchouc", "hevea",
                          Decimal("2500"), (
        ("fonds_tasse", "Fonds de tasse (coagulum)"),
        ("latex", "Latex"),
        ("feuilles", "Feuilles / crêpes"),
        ("second_choix", "Second choix (déchets, écorces)"),
    ), "hevea"),
    "regimes": Produit("regimes", "Régimes de graines de palme (RGP)", "régimes", "palmier", Decimal("15000"), (
        ("mur", "Régimes mûrs"),
        ("sous_mur", "Régimes sous-mûrs"),
        ("vert", "Régimes verts"),
        ("pourri", "Régimes pourris / vides"),
    ), "palmier"),
}

FILIERES = {
    "cafe_cacao": Filiere(
        code="cafe_cacao", nom="Café-Cacao", marque="CacaoCoop", produits=("cacao", "cafe"),
        organe="Conseil du Café-Cacao (CCC)", reference_prix="prix bord champ garanti fixé par le CCC",
        acheteur="Exportateur", document_expedition="Connaissement",
        souches=("Fournisseur (coopérative)", "Conseil du Café-Cacao", "Récepteur (acheteur / exportateur)"),
        programmes=(("RA", "Rainforest Alliance", "cacao"), ("ARS1000", "ARS 1000 – Cacao durable", "cacao")),
        mois_debut_campagne=10, couleur="#3e2619", connaissement_ccc=True, carte_producteur_obligatoire=True,
    ),
    "hevea": Filiere(
        code="hevea", nom="Hévéa", marque="HévéaCoop", produits=("caoutchouc",),
        organe="APROMAC / Conseil Hévéa", reference_prix="prix bord champ fixé chaque mois pour le caoutchouc",
        acheteur="Usine de transformation", document_expedition="Bordereau de livraison usine",
        souches=("Coopérative", "Transporteur", "Usine"),
        programmes=(("FSC", "FSC – caoutchouc naturel", "caoutchouc"),),
        mois_debut_campagne=1, couleur="#1f4d3a",
    ),
    "palmier": Filiere(
        code="palmier", nom="Palmier à huile", marque="PalmCoop", produits=("regimes",),
        organe="AIPH – Interprofession palmier à huile", reference_prix="prix des régimes fixé par l'interprofession",
        acheteur="Huilerie", document_expedition="Bon de livraison huilerie",
        souches=("Coopérative", "Transporteur", "Huilerie"),
        programmes=(("RSPO", "RSPO – huile de palme durable", "regimes"),),
        mois_debut_campagne=1, couleur="#7a4a05",
    ),
}

CHOIX_FILIERES = [(f.code, f.nom) for f in FILIERES.values()]
CHOIX_PRODUITS = [(p.code, p.nom) for p in PRODUITS.values()]
# Toutes les qualités, tous produits confondus (les formulaires n'affichent que celles de la filière).
CHOIX_QUALITES = list({code: libelle for p in PRODUITS.values() for code, libelle in p.qualites}.items())

_courante = ContextVar("filiere_courante", default="cafe_cacao")


def filiere(code=None):
    return FILIERES.get(code or _courante.get(), FILIERES["cafe_cacao"])


def filiere_courante():
    return filiere()


def definir_filiere_courante(code):
    return _courante.set(code if code in FILIERES else "cafe_cacao")


def produits_courants():
    return filiere().produits


def produit(code):
    return PRODUITS.get(code, PRODUITS["cacao"])


def qualites_courantes():
    vues, choix = set(), []
    for code_produit in produits_courants():
        for code, libelle in PRODUITS[code_produit].qualites:
            if code not in vues:
                vues.add(code)
                choix.append((code, libelle))
    return choix
