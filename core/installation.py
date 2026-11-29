"""Assistant de première installation : remplace la création du compte en ligne de commande.

Tant qu'aucun administrateur n'existe, toutes les pages redirigent vers cet assistant.
"""

from datetime import date, timedelta
from decimal import Decimal

from django import forms
from django.contrib import messages
from django.contrib.auth import login, password_validation
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.db import transaction
from django.shortcuts import redirect, render
from django.urls import reverse

from .filieres import CHOIX_FILIERES, FILIERES, PRODUITS, _courante, definir_filiere_courante, filiere
from .models import Campagne, Cooperative, Magasin


def reinitialiser_filiere(jeton):
    _courante.reset(jeton)

_installe = False


def installation_terminee():
    global _installe
    if not _installe:
        _installe = User.objects.filter(is_superuser=True).exists()
    return _installe


class InstallationMiddleware:
    """Redirige vers l'assistant tant que le logiciel n'est pas configuré."""

    LIBRES = ("/installation/", "/static/", "/sw.js", "/manifest.webmanifest")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.path.startswith(self.LIBRES) and not installation_terminee():
            return redirect("core:installation")
        return self.get_response(request)


def dates_campagne(code_filiere, aujourd_hui):
    """Café-cacao : du 1er octobre au 30 septembre ; hévéa et palmier : année civile."""
    mois = FILIERES[code_filiere].mois_debut_campagne
    annee = aujourd_hui.year if aujourd_hui.month >= mois else aujourd_hui.year - 1
    debut = date(annee, mois, 1)
    fin = date(annee + 1, mois, 1) - timedelta(days=1)
    libelle = f"{annee}-{annee + 1}" if mois != 1 else str(annee)
    return debut, fin, libelle


PRIX_PAR_DEFAUT = {"cacao": Decimal("2800"), "cafe": Decimal("1500"), "caoutchouc": Decimal("400"),
                   "regimes": Decimal("90")}


class InstallationForm(forms.Form):
    # Activité
    filieres = forms.MultipleChoiceField(
        label="Activité de la coopérative", choices=CHOIX_FILIERES, widget=forms.CheckboxSelectMultiple,
        error_messages={"required": "Choisissez au moins une activité."},
        help_text="Cochez une ou plusieurs filières. Le reste du logiciel s'adapte à ce choix.",
    )
    # Coopérative
    nom = forms.CharField(label="Nom de la coopérative", max_length=200)
    sigle = forms.CharField(max_length=30, required=False)
    code_ccc = forms.CharField(label="Code coopérative (CCC, café-cacao)", max_length=60, required=False)
    numero_agrement = forms.CharField(label="N° d'agrément", max_length=60, required=False)
    region = forms.CharField(label="Région", max_length=100, required=False)
    departement = forms.CharField(label="Département", max_length=100, required=False)
    sous_prefecture = forms.CharField(label="Sous-préfecture", max_length=100, required=False)
    telephone = forms.CharField(label="Téléphone", max_length=40, required=False)
    # Administrateur
    identifiant = forms.CharField(label="Identifiant de l'administrateur", max_length=150, initial="admin")
    prenom = forms.CharField(label="Prénom", max_length=150, required=False)
    nom_famille = forms.CharField(label="Nom", max_length=150, required=False)
    mot_de_passe = forms.CharField(label="Mot de passe", widget=forms.PasswordInput,
                                   help_text="Au moins 8 caractères, pas uniquement des chiffres.")
    confirmation = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput)
    # Prix de la campagne (un champ par produit ; seuls ceux des filières cochées sont utilisés)
    prix_cacao = forms.DecimalField(label="Prix du cacao (FCFA/kg)", min_value=0, decimal_places=2, required=False)
    prix_cafe = forms.DecimalField(label="Prix du café (FCFA/kg)", min_value=0, decimal_places=2, required=False,
                                   help_text="Laisser vide si la coopérative n'achète pas de café.")
    prix_caoutchouc = forms.DecimalField(label="Prix du caoutchouc (FCFA/kg)", min_value=0, decimal_places=2,
                                         required=False)
    prix_regimes = forms.DecimalField(label="Prix des régimes de palme (FCFA/kg)", min_value=0, decimal_places=2,
                                      required=False)
    magasin_code = forms.CharField(label="Code du magasin", max_length=20, initial="M01")
    magasin_nom = forms.CharField(label="Nom du magasin / point de collecte", max_length=100,
                                  initial="Magasin central")
    magasin_localite = forms.CharField(label="Localité du magasin", max_length=100, required=False)
    demo = forms.BooleanField(
        label="Ajouter des données d'exemple pour essayer le logiciel", required=False,
        help_text="À ne cocher que pour une démonstration : producteurs fictifs, pesées, lots et expéditions.",
    )

    def clean_identifiant(self):
        identifiant = self.cleaned_data["identifiant"].strip()
        if User.objects.filter(username=identifiant).exists():
            raise forms.ValidationError("Cet identifiant existe déjà.")
        return identifiant

    def clean(self):
        donnees = super().clean()
        mdp, conf = donnees.get("mot_de_passe"), donnees.get("confirmation")
        if mdp and conf and mdp != conf:
            self.add_error("confirmation", "Les deux mots de passe ne sont pas identiques.")
        elif mdp:
            try:
                password_validation.validate_password(mdp, User(username=donnees.get("identifiant", "")))
            except forms.ValidationError as e:
                self.add_error("mot_de_passe", e)
        if not donnees.get("demo"):
            # Un prix est demandé pour le produit principal de chaque filière cochée.
            for code_filiere in donnees.get("filieres", []):
                principal = FILIERES[code_filiere].produits[0]
                if donnees.get(f"prix_{principal}") is None:
                    self.add_error(f"prix_{principal}", "Indiquez le prix de la campagne.")
        return donnees


SECTIONS = [
    ("La coopérative", ["nom", "sigle", "code_ccc", "numero_agrement", "region", "departement", "sous_prefecture",
                        "telephone"]),
    ("Le compte administrateur", ["identifiant", "prenom", "nom_famille", "mot_de_passe", "confirmation"]),
    ("Les prix de la campagne et le premier magasin", ["prix_cacao", "prix_cafe", "prix_caoutchouc", "prix_regimes",
                                                       "magasin_code", "magasin_nom", "magasin_localite"]),
    ("Essai", ["demo"]),
]


def assistant(request):
    if installation_terminee():
        return redirect("core:tableau_de_bord")
    form = InstallationForm(request.POST or None, initial={
        f"prix_{code}": prix for code, prix in PRIX_PAR_DEFAUT.items() if code != "cafe"
    } | {"filieres": ["cafe_cacao"]})
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        with transaction.atomic():
            coop = Cooperative.objects.first() or Cooperative()
            for champ in ("nom", "sigle", "code_ccc", "numero_agrement", "region", "departement", "sous_prefecture",
                          "telephone"):
                setattr(coop, champ, d[champ])
            coop.filieres = ",".join(d["filieres"])
            coop.save()
            call_command("init_coop", verbosity=0)
            if d["demo"]:
                call_command("init_coop", "--demo", verbosity=0)
                Cooperative.objects.filter(pk=coop.pk).update(nom=d["nom"], sigle=d["sigle"])
            else:
                for code_filiere in d["filieres"]:
                    debut, fin, periode = dates_campagne(code_filiere, date.today())
                    for code_produit in FILIERES[code_filiere].produits:
                        prix = d.get(f"prix_{code_produit}")
                        if prix is None:
                            continue
                        Campagne.objects.get_or_create(
                            libelle=f"{PRODUITS[code_produit].nom_court.capitalize()} {periode}",
                            defaults=dict(produit=code_produit, date_debut=debut, date_fin=fin, prix_kg=prix,
                                          active=True),
                        )
                Magasin.objects.get_or_create(code=d["magasin_code"], defaults={
                    "nom": d["magasin_nom"], "localite": d["magasin_localite"]})
            admin = User.objects.create_superuser(d["identifiant"], "", d["mot_de_passe"],
                                                  first_name=d["prenom"], last_name=d["nom_famille"])
            admin.groups.add(Group.objects.get(name="Administrateur"))
        login(request, admin, backend="django.contrib.auth.backends.ModelBackend")
        request.session["filiere"] = d["filieres"][0]
        messages.success(request, "Installation terminée. Bienvenue ! Ajoutez maintenant vos producteurs et leurs "
                                  "parcelles, puis réglez les programmes de certification (menu Certification).")
        return redirect(reverse("core:tableau_de_bord"))
    sections = [(titre, [form[c] for c in champs]) for titre, champs in SECTIONS]
    return render(request, "core/installation.html", {
        "form": form, "sections": sections, "filieres": FILIERES.values(),
        "produits_par_filiere": {f.code: list(f.produits) for f in FILIERES.values()},
    })


class FiliereMiddleware:
    """Fixe la filière courante (café-cacao, hévéa, palmier) pour chaque requête.

    À l'entrée dans le logiciel, l'écran de choix présente les trois cultures (café-cacao, hévéa, palmier à
    huile) : tant que le choix n'est pas fait, le tableau de bord (et, pour une coopérative à plusieurs filières,
    toutes les pages) redirige vers cet écran.
    """

    LIBRES = ("/filiere/", "/static/", "/sw.js", "/manifest.webmanifest", "/installation/", "/connexion/",
              "/deconnexion/", "/achats/terrain/synchroniser/", "/parametres/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        filieres = Cooperative.courante().liste_filieres
        codes = [f.code for f in filieres]
        choisie = request.session.get("filiere")
        code = choisie if choisie in codes else codes[0]
        request.filiere = filiere(code)
        request.filieres_coop = filieres
        jeton = definir_filiere_courante(code)
        try:
            if (choisie not in codes and request.user.is_authenticated and not request.path.startswith(self.LIBRES)
                    and (len(codes) > 1 or request.path == "/")):
                return redirect(f"{reverse('core:choix_filiere')}?suivant={request.get_full_path()}")
            return self.get_response(request)
        finally:
            reinitialiser_filiere(jeton)


def choix_filiere(request):
    """Écran d'entrée : les trois cultures. Celles de la coopérative s'ouvrent, les autres peuvent être activées."""
    if not request.user.is_authenticated:
        return redirect("login")
    coop = Cooperative.courante()
    actives = [f.code for f in coop.liste_filieres]
    code = request.GET.get("f") or request.POST.get("f")
    if code in actives:
        request.session["filiere"] = code
        suivant = request.GET.get("suivant", "")
        if not suivant.startswith("/") or suivant.startswith("//"):
            suivant = reverse("core:tableau_de_bord")
        return redirect(suivant)
    return render(request, "core/choix_filiere.html", {
        "toutes": [(f, f.code in actives) for f in FILIERES.values()],
        "suivant": request.GET.get("suivant", ""),
        "courante": request.session.get("filiere"),
    })


class ActivationFiliereForm(forms.Form):
    """Prix de la première campagne de chaque produit de la filière à activer."""

    def __init__(self, code_filiere, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for code_produit in FILIERES[code_filiere].produits:
            self.fields[f"prix_{code_produit}"] = forms.DecimalField(
                label=f"Prix {PRODUITS[code_produit].nom_court} (FCFA/kg)", min_value=0, decimal_places=2,
                initial=PRIX_PAR_DEFAUT[code_produit],
                required=code_produit == FILIERES[code_filiere].produits[0],
                help_text="Laisser vide si la coopérative n'achète pas ce produit." if code_produit == "cafe" else "",
            )


def activer_filiere(request, code):
    """Ajoute une filière à la coopérative (administrateur) : campagne, programmes de certification."""
    if code not in FILIERES:
        return redirect("core:choix_filiere")
    if not request.user.is_staff:
        messages.error(request, "Seul un administrateur peut activer une nouvelle filière.")
        return redirect("core:choix_filiere")
    f = FILIERES[code]
    form = ActivationFiliereForm(code, request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            coop = Cooperative.objects.first() or Cooperative()
            codes = [x.code for x in coop.liste_filieres] if coop.pk else []
            if code not in codes:
                codes.append(code)
            coop.filieres = ",".join(codes)
            coop.save()
            call_command("init_coop", verbosity=0)  # programmes de certification de la filière
            debut, fin, periode = dates_campagne(code, date.today())
            for code_produit in f.produits:
                prix = form.cleaned_data.get(f"prix_{code_produit}")
                if prix is not None and not Campagne.objects.filter(produit=code_produit, active=True).exists():
                    Campagne.objects.get_or_create(
                        libelle=f"{PRODUITS[code_produit].nom_court.capitalize()} {periode}",
                        defaults=dict(produit=code_produit, date_debut=debut, date_fin=fin, prix_kg=prix,
                                      active=True),
                    )
        request.session["filiere"] = code
        messages.success(request, f"Filière {f.nom} activée. Ajoutez les parcelles de vos producteurs pour cette "
                                  f"culture, puis commencez les pesées.")
        return redirect("core:tableau_de_bord")
    return render(request, "form.html", {"form": form, "titre": f"Activer la filière {f.nom}"})
