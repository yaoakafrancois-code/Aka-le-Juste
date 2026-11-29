# CacaoCoop – Gestion des coopératives café-cacao, hévéa et palmier à huile

Logiciel de gestion pour les coopératives cacaoyères : producteurs et parcelles, pesées et achats bord champ,
paiements et avances, stocks, lots et livraisons aux exportateurs, avec traçabilité jusqu'à la parcelle (EUDR).

Il fonctionne de deux façons, avec le même code :

- **Mode bureau** : sur un seul ordinateur de la coopérative, sans internet (base SQLite locale). Les autres postes
  du même réseau local peuvent s'y connecter avec leur navigateur.
- **Mode web** : sur un serveur, accessible depuis n'importe où (ordinateur, tablette, téléphone).
- **Version portable Windows** : un dossier à copier sur une clé USB, un disque dur ou un CD, qui contient
  son propre Python. Rien à installer.
- **Tablette et smartphone Android** : l'interface s'adapte aux petits écrans et s'installe sur l'écran
  d'accueil. La tablette se connecte à l'ordinateur de la coopérative par le Wi-Fi, ou au serveur web.

## Trois filières

À l'installation, la coopérative choisit **sa culture** : **café-cacao**, **hévéa** ou **palmier à huile**. Ce choix
est **définitif** : ensuite le logiciel ne présente plus que cette culture (nom, menus, page de connexion, documents),
et les autres n'apparaissent plus nulle part. Pour une installation mise à jour depuis une version antérieure,
l'administrateur fait ce choix une seule fois, au premier démarrage. Tout le reste s'adapte à la filière choisie :

| | Café-cacao | Hévéa | Palmier à huile |
|---|---|---|---|
| Produits | cacao (fèves), café | caoutchouc (fonds de tasse, latex…) | régimes de graines de palme |
| Campagne | 1er octobre → 30 septembre | année civile | année civile |
| Prix | prix bord champ garanti (CCC) | prix mensuel ; option « payé au caoutchouc sec » (poids × DRC) | prix des régimes (interprofession) |
| Certifications créées | Rainforest Alliance, ARS 1000 | FSC | RSPO |
| Norme de rendement par défaut | 1 000 kg/ha | 2 500 kg/ha | 15 000 kg/ha |
| Qualité des lots | grades I / II (moisies, ardoisées, défauts, humidité, grainage) | DRC, humidité, impuretés | % de régimes mûrs, verts, pourris |
| Document d'expédition | connaissement CCC (3 souches, statut SYDORE, scellés) | bordereau de livraison usine | bon de livraison huilerie |
| Carte du producteur | obligatoire (CCC) | – | – |

Les parcelles portent leur culture : seules celles de la culture de la coopérative comptent dans le quota
certifiable. (La culture se lit dans Paramètres → Coopérative, mais n'y est pas modifiable.)

### Alignement sur le système du Conseil du Café-Cacao

Ce qui est repris du système national de traçabilité :

- La **carte du producteur** est obligatoire pour chaque achat de café-cacao (on peut désactiver ce contrôle dans
  Paramètres → Coopérative). Le **n° de transaction TPE** se saisit sur la pesée, et le mode de paiement
  « Paiement électronique (TPE / carte producteur) » existe.
- Les **scellés** des sacs se notent sur les lots et sur l'expédition.
- Le **connaissement** est imprimé en **3 souches** (fournisseur, Conseil du Café-Cacao, récepteur). Il indique le
  propriétaire, l'origine, la quantité, la qualité, la destination, le véhicule, le transporteur et le chauffeur, et
  l'acheteur intermédiaire s'il y en a un. Le **statut de validation dans SYDORE** (coopérative, acheteur,
  exportateur) se suit sur l'expédition.

La saisie officielle reste à faire dans les plateformes du CCC (SYDORE, SIGEC), accessibles par carte à puce : le
logiciel prépare les données et le document papier, sans s'y connecter.

## Installer CacaoCoop

**Suivez le [guide d'installation](GUIDE_INSTALLATION.md).** En résumé :

1. Sur la page **Releases** du dépôt, téléchargez `Installer-CacaoCoop.exe` (Windows),
   `CacaoCoop-android.apk` (tablettes et smartphones) ou `CacaoCoop-portable-windows.zip` (clé USB).
2. Sur l'ordinateur principal, double-cliquez sur `Installer-CacaoCoop.exe`. Au premier démarrage, un assistant
   vous demande la coopérative, le compte administrateur, la campagne et le premier magasin.
3. Sur les tablettes, installez l'APK et tapez l'adresse affichée par « CacaoCoop - réseau (tablettes) ».

## Fonctionnalités

| Module | Ce qu'il fait |
|---|---|
| **Producteurs et parcelles** | Fiche producteur (identité, section, village, carte producteur), parcelles avec superficie, GPS, polygone GeoJSON, certification et statut EUDR. Export CSV de traçabilité. |
| **Certification (RA, ARS 1000)** | Programmes de certification avec rendement de référence et prime par kg. Statut de chaque producteur par campagne (certifié, en conversion, suspendu, exclu), n° de membre, niveau ARS 1000, dates d'inspection interne et d'audit. Suivi du volume certifiable (production estimée), acheté et restant. Liste des membres pour les audits (CSV). |
| **Achats et pesées** | Saisie de la pesée : sacs, poids brut, tare, humidité, réfaction, qualité. Le logiciel applique le **prix du jour** s'il existe, sinon le **prix fixé** de la campagne. Il répartit automatiquement le poids entre **certifié** et **non certifié** et calcule la prime de certification. Reçu d'achat imprimable. |
| **Paiements et avances** | Paiements (espèces, Mobile Money, chèque, virement), avances (pré-financement), primes (certification, qualité, ristourne). Situation de tous les producteurs (qui payer, qui doit encore une avance), relevé de compte imprimable. Un paiement ne peut pas dépasser le solde dû. |
| **Stocks, lots et connaissements** | Stock par magasin (certifié / non certifié). Lots séparés : certifié RA, certifié ARS 1000 ou conventionnel, sans mélange. Analyse qualité (humidité, grainage, moisies, ardoisées, défauts) avec grade calculé. Expédition à l'exportateur avec **connaissement / fiche de suivi** imprimable (4 exemplaires), annexe de traçabilité des producteurs, export CSV pour la saisie dans le système du Conseil du Café-Cacao, poids reconnu à l'arrivée et écart. |
| **Messages WhatsApp** | Reçu de pesée et avis de paiement envoyés au producteur (s'il a donné son accord), annonces groupées. API officielle de Meta, file d'attente hors connexion. Désactivé par défaut (voir le guide d'installation). |
| **Tableau de bord et rapports** | Tonnage acheté, montants, reste à payer, stock, achats par mois, par section, par magasin, par qualité, meilleurs producteurs. |
| **Utilisateurs et rôles** | Administrateur, Agent d'achat, Comptable, Magasinier, chacun avec ses droits. |

Calculs utilisés :

- Poids net = (poids brut − tare) × (1 − réfaction %)
- Prix = prix du jour du magasin, sinon prix du jour général, sinon prix fixé de la campagne (ou prix saisi)
- Montant = poids net × prix au kg (arrondi au franc)
- Quota certifiable d'un producteur = superficie certifiée × rendement de la norme (1 000 kg/ha par défaut),
  ou estimation saisie si elle est plus basse, + augmentations justifiées et approuvées
- Poids certifié = min(poids net, volume certifiable restant) ; le reste est non certifié
- Prime de certification = poids certifié × prime du programme (FCFA/kg)
- Solde producteur = achats + primes − paiements − avances (positif : la coopérative doit payer ; négatif : avance à récupérer)

Exemple : le producteur X (carte CI-778899) a 1 ha certifié RA. La norme limite la production à 1 t/ha : son quota
est de 1 000 kg. On tape son nom ou son n° de carte dans la pesée : sa carte, sa superficie et son quota s'affichent.
Il livre 500 kg à 2 800 F/kg : le reçu indique la carte, la superficie, « certifié RA », 1 400 000 F, la prime et
« reste du quota : 500 kg ». Il livre encore 500 kg : reste 0, **quota de certification épuisé**. Ce qu'il livre
ensuite est acheté en non certifié, sauf si une **augmentation de quota** est demandée avec une justification
(superficie mesurée, rendement constaté à l'inspection, pièce jointe), puis approuvée par un responsable
habilité, qui doit être une autre personne que le demandeur. Les demandes sont dans
Certification → Augmentations de quota.

### Normes et documents officiels

- **Rainforest Alliance et ARS 1000** : le logiciel tient la liste des membres, leur statut, la superficie et
  la production estimée, et empêche de vendre plus de cacao certifié que le volume estimé. La ségrégation des
  lots et la traçabilité vont jusqu'à la parcelle (GPS, polygone). Les exigences propres à chaque norme
  (formations, travail des enfants, environnement…) restent gérées par le Système de Gestion Interne.
- **Connaissement (Conseil du Café-Cacao)** : le document imprimé reprend les informations de la fiche de
  suivi : coopérative (code CCC, agrément, région / département / sous-préfecture), exportateur, destination,
  produit, type, grade, sacs, poids, transport, chauffeur et réception. Le n° de connaissement est celui délivré
  par le CCC. L'export « Export pour le CCC (CSV) » facilite la saisie dans la plateforme du CCC.
  **Le modèle officiel peut évoluer** : envoyez-nous un exemplaire vierge pour aligner exactement la mise en page.
- **Grades** : seuils ISO 2451 (Grade I : moisies ≤ 3 %, ardoisées ≤ 3 %, défauts ≤ 3 % ; Grade II : ≤ 4 %,
  ≤ 8 %, ≤ 6 % ; humidité ≤ 8 %), à confirmer avec la réglementation en vigueur.

## Version portable (clé USB, disque dur)

1. Récupérez `CacaoCoop-portable-windows.zip`, soit dans l'onglet **Actions** du dépôt GitHub (artefact
   « CacaoCoop-portable-windows » produit à chaque modification), soit en le fabriquant vous-même avec
   `python outils/construire_portable.py`.
2. Décompressez-le sur la clé USB ou le disque : vous obtenez un dossier `CacaoCoop`.
3. Double-cliquez sur `CacaoCoop.bat`. Pour l'installer sur un ordinateur, utilisez
   `Installer sur cet ordinateur.bat` : il copie le dossier et crée un raccourci sur le bureau.

Le fichier `LISEZMOI.txt` du dossier explique chaque lanceur.

## Tablettes et smartphones Android

1. Sur l'ordinateur de la coopérative, lancez `CacaoCoop - reseau (tablettes).bat` (ou `lancer.py --reseau`).
   L'adresse à utiliser s'affiche, par exemple `http://192.168.1.10:8000`.
2. Sur la tablette, connectée au **même Wi-Fi**, installez l'application `CacaoCoop-android.apk`, ouvrez-la et tapez
   cette adresse. Sans l'application, ouvrez l'adresse dans Chrome, puis menu ⋮ → **Ajouter à l'écran d'accueil**.

**Pesées sans réseau, au champ : menu Achats → Collecte terrain.**

- À l'ouverture, avec le réseau, la page copie sur la tablette les producteurs (carte, superficie, parcelles,
  quota restant), les magasins et le prix du jour.
- Ensuite, même sans réseau : on recherche le producteur par nom, code ou n° de carte, on saisit la pesée et un
  **bon de pesée provisoire** s'affiche, imprimable.
- Les pesées restent sur la tablette et sont envoyées automatiquement au retour du réseau (ou avec le bouton
  « Synchroniser »). Le serveur établit alors le reçu définitif, avec le montant, la part certifiée et la prime.
- Chaque pesée porte un identifiant unique : un envoi répété ne crée jamais de doublon.
- Laissez la page ouverte pendant la collecte. Avec le mode web en HTTPS, la page se rouvre aussi sans réseau.

## Mode bureau depuis les sources (développeurs)

Prérequis : [Python 3.11 ou plus récent](https://www.python.org/downloads/) (sous Windows, cochez « Add Python to PATH »).
La première installation télécharge trois petits paquets ; ensuite, plus besoin d'internet.

- **Windows** : double-cliquez sur `lancer.bat`.
- **Linux / macOS** : `./lancer.sh`

Au premier lancement, le logiciel crée la base de données et vous demande un identifiant et un mot de passe
administrateur. Le navigateur s'ouvre ensuite sur <http://127.0.0.1:8000>.

Pour que d'autres postes du réseau local (Wi-Fi de la coopérative) accèdent au logiciel :
`lancer.bat --reseau` (ou `./lancer.sh --reseau`), puis ouvrez l'adresse affichée sur les autres postes.

Les données se trouvent dans le dossier `data/`. **Faites des sauvegardes régulières** :

```sh
.venv/bin/python manage.py sauvegarde                 # dans le dossier sauvegardes/
.venv/bin/python manage.py sauvegarde --dossier E:\   # sur une clé USB (Windows : .venv\Scripts\python)
```

Pour essayer le logiciel avec des données fictives (20 producteurs, 80 pesées, lots et livraison) :

```sh
.venv/bin/python manage.py init_coop --demo
```

## Premiers pas

1. Menu **Paramètres** : renseignez la coopérative (dont le code CCC), créez la **campagne** (dates et prix fixé)
   et cochez « active », puis les **sections**, les **magasins** et les **exportateurs**.
   Le cas échéant, saisissez les **prix du jour** (menu Achats → Prix du jour).
2. Dans **Certification → Programmes et primes**, complétez RA et ARS 1000 (créés automatiquement) : n° de certificat,
   rendement de référence (kg/ha) et prime producteur (FCFA/kg). Certifiez ensuite les producteurs pour la campagne
   (bouton « + Certification » sur leur fiche).
3. Créez les comptes utilisateurs dans **Paramètres → Utilisateurs** et attribuez-leur un groupe (rôle).
   Cochez « statut équipe » pour les administrateurs qui doivent accéder aux paramètres.
4. Enregistrez les **producteurs** et leurs **parcelles**.
5. Saisissez les **pesées** (menu Achats → Nouvelle pesée), imprimez le reçu.
6. Payez les producteurs depuis **Paiements → Situation des producteurs**.
7. Créez des **lots** par type (certifié RA, ARS 1000 ou conventionnel), ajoutez-y les achats, saisissez
   l'analyse qualité, puis fermez le lot.
8. Enregistrez l'**expédition** (n° de connaissement, camion, chauffeur) et imprimez le **connaissement**.

## Mode web (serveur)

Avec Docker :

```sh
docker build -t cacaocoop .
docker run -d -p 8000:8000 -v cacaocoop-data:/data \
  -e CACAO_SECRET_KEY="une-longue-cle-secrete" \
  -e CACAO_ALLOWED_HOSTS="coop.example.com" \
  -e CACAO_CSRF_ORIGINS="https://coop.example.com" \
  -e CACAO_HTTPS=1 \
  cacaocoop
docker exec -it <conteneur> python manage.py createsuperuser
```

Sans Docker : `pip install -r requirements-serveur.txt`, définissez les mêmes variables, puis
`python manage.py migrate && python manage.py init_coop && python manage.py collectstatic`
et lancez `gunicorn config.wsgi` derrière un serveur HTTPS (Nginx, Caddy…).

Pour utiliser PostgreSQL plutôt que SQLite : `CACAO_DB_ENGINE=postgresql` et `CACAO_DB_NAME`, `CACAO_DB_USER`,
`CACAO_DB_PASSWORD`, `CACAO_DB_HOST`, `CACAO_DB_PORT`. La liste complète des variables est en tête de
`config/settings.py`.

## Développement

Fabriquer les paquets d'installation (ils sont aussi produits automatiquement par GitHub Actions) :

```sh
python outils/construire_portable.py --installateur   # zip portable + Installer-CacaoCoop.exe (NSIS requis)
gradle -p android assembleRelease                       # application Android (SDK Android requis)
git tag v1.0.1 && git push origin v1.0.1                # publie une nouvelle version sur la page Releases
```

La version affichée vient du fichier `VERSION`. L'APK est signé avec `android/app/cacaocoop.keystore`, une clé
publique du dépôt, pour que les mises à jour s'installent sans désinstaller l'application. Pour une clé privée,
définissez dans les secrets du dépôt `CACAO_KEYSTORE_BASE64`, `CACAO_KEYSTORE_PASSWORD`, `CACAO_KEY_ALIAS` et
`CACAO_KEY_PASSWORD`. Attention : changer de clé oblige à réinstaller l'application sur chaque tablette.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py init_coop --demo
.venv/bin/python manage.py createsuperuser
CACAO_DEBUG=1 .venv/bin/python manage.py runserver
.venv/bin/python manage.py test tests
```

Structure : `core` (coopérative, campagnes, prix du jour, sections, magasins, tableau de bord, application
installable), `producteurs` (dont programmes et certifications), `achats`,
`paiements`, `stocks` ; gabarits HTML dans `templates/`, style dans `static/css/app.css` (aucune ressource
externe, pour fonctionner hors ligne).
