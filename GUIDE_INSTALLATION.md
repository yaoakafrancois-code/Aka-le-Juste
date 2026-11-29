# Guide d'installation de CacaoCoop

CacaoCoop s'installe sur **un ordinateur Windows** de la coopérative (le « poste principal »), qui garde toutes
les données. Les **tablettes et smartphones Android** se connectent à ce poste par le Wi-Fi de la coopérative.

Les fichiers se téléchargent sur la page **Releases** du dépôt GitHub (dernière version) :

| Fichier | Pour quoi faire |
|---|---|
| `Installer-CacaoCoop.exe` | Installer le logiciel sur un ordinateur Windows 10 ou 11 (64 bits) |
| `CacaoCoop-portable-windows.zip` | Utiliser le logiciel depuis une clé USB ou un disque dur, sans installation |
| `CacaoCoop-android.apk` | Installer l'application sur une tablette ou un smartphone Android (version 7 ou plus récente) |

## 0. Préparer une clé USB d'installation (conseillé)

Téléchargez `Kit-CacaoCoop-cle-USB.zip`, faites un clic droit dessus, choisissez **Extraire tout…**, puis comme
destination votre clé USB. La clé contient alors le dossier **Kit-CacaoCoop**, avec :

- `1-Installer-sur-un-ordinateur` : l'installateur Windows ;
- `2-Utiliser-depuis-la-cle` : le logiciel prêt à fonctionner depuis la clé, sans installation ;
- `3-Tablettes-Android` : l'application pour les tablettes et téléphones ;
- `LISEZ-MOI.txt` et ce guide.

Avec cette clé, vous installez CacaoCoop sur chaque ordinateur et chaque tablette de la coopérative, sans internet.

## 1. Installer sur l'ordinateur principal

1. Double-cliquez sur `Installer-CacaoCoop.exe`.
   Si Windows affiche « Windows a protégé votre ordinateur », cliquez sur **Informations complémentaires**,
   puis sur **Exécuter quand même**. Le logiciel n'est pas signé numériquement, d'où cet avertissement.
2. Suivez l'assistant (Suivant → Installer → Terminer). Aucun droit administrateur n'est nécessaire.
3. CacaoCoop démarre et le navigateur s'ouvre sur l'**assistant de première installation** :
   - la **culture** de la coopérative : café-cacao, hévéa **ou** palmier à huile. **Choix définitif** : le logiciel
     ne présentera plus que cette culture ;
   - le nom de la coopérative, son code CCC (café-cacao), sa région ;
   - l'identifiant et le mot de passe de l'administrateur : **notez-les** ;
   - le prix de la campagne pour chaque produit (cacao, café, caoutchouc, régimes) ;
   - le premier magasin.
4. Cliquez sur **Terminer l'installation**. Le tableau de bord s'affiche : le logiciel est prêt.

**Mise à jour depuis une version antérieure** : au premier démarrage, l'administrateur voit une dernière fois les
trois cultures (Café-Cacao, Hévéa, Palmier à huile), choisit celle de la coopérative et confirme le prix de la
campagne. Ensuite, le logiciel ne présente plus que cette culture.

Ensuite, CacaoCoop se lance avec l'icône **CacaoCoop** du bureau. Une fenêtre noire s'ouvre en même temps que le
navigateur : **ne la fermez pas** pendant le travail. La fermer arrête le logiciel.

## 2. Premiers réglages

Dans le menu **Paramètres** (réservé à l'administrateur) :

1. **Programmes de certification** : selon votre culture, RA et ARS 1000 (café-cacao), FSC (hévéa) ou RSPO
   (palmier) sont déjà créés. Renseignez pour chacun le n° de certificat de la
   coopérative, la prime producteur (FCFA/kg) et le rendement maximum de la norme (1 000 kg/ha par défaut).
2. **Utilisateurs** : créez un compte par personne (peseurs, comptable, magasinier) et donnez-leur un **groupe** :
   Agent d'achat, Comptable, Magasinier ou Administrateur.
3. **Sections**, **magasins** et **exportateurs**.
4. **Prix du jour**, si le prix change en cours de campagne.

Puis, dans le logiciel : enregistrez les **producteurs**, avec leur n° de carte et leurs parcelles, et
**certifiez-les** (bouton « + Certification » sur la fiche du producteur).

## 3. Tablettes et smartphones Android

Sur l'ordinateur principal, lancez **CacaoCoop - réseau (tablettes)** (menu Démarrer → CacaoCoop).
La fenêtre affiche l'adresse à utiliser, par exemple `http://192.168.1.10:8000`.
La première fois, Windows demande d'autoriser l'accès au réseau : cochez **Réseaux privés** et validez.

Sur chaque tablette :

1. Copiez `CacaoCoop-android.apk` sur la tablette (câble USB, WhatsApp, e-mail…) et ouvrez-le.
   Android demande d'**autoriser l'installation d'applications inconnues** : acceptez pour cette source.
2. Ouvrez l'application **CacaoCoop**, tapez l'adresse affichée sur l'ordinateur, puis **Se connecter**.
3. Connectez-vous avec le compte du peseur.

Au champ, sans réseau, utilisez **Achats → Collecte terrain**. Avant de partir, ouvrez cette page avec le réseau
pour copier les producteurs sur la tablette. Les pesées sont gardées sur la tablette, puis envoyées toutes seules
au retour du Wi-Fi. Laissez l'application ouverte, ou en arrière-plan, pendant la collecte.

Sans l'application, la tablette peut aussi ouvrir l'adresse dans Chrome.

## 4. Messages WhatsApp aux producteurs (facultatif)

CacaoCoop peut envoyer au producteur, sur WhatsApp, son **reçu après chaque pesée**, un **avis après chaque
paiement** et des **annonces** (prix du jour, informations). Les envois utilisent l'API officielle de Meta
(WhatsApp Business). Il faut un accès internet sur l'ordinateur principal. Sans connexion, les messages attendent
et partent automatiquement au retour du réseau.

**Ce qu'il vous faut** : un compte Meta Business, un numéro de téléphone réservé à la coopérative (il ne doit pas
déjà servir à l'application WhatsApp), et un moyen de paiement chez Meta. Meta facture les messages envoyés par
l'entreprise selon le pays.

1. Sur **business.facebook.com**, créez le compte de la coopérative. Puis, sur **developers.facebook.com**, créez une
   application de type « Entreprise » et ajoutez-lui le produit **WhatsApp**. Ajoutez et vérifiez votre numéro.
2. Notez l'**identifiant du numéro** (« Phone number ID »). Créez un **utilisateur système** avec un **jeton d'accès
   permanent** (autorisations `whatsapp_business_messaging` et `whatsapp_business_management`).
3. Dans le **WhatsApp Manager**, créez ces trois **modèles de message**, en langue **Français**, catégorie **Utilité**
   (« Utility »), puis attendez leur approbation par Meta :

   - `recu_achat` :
     > Bonjour {{1}}, voici votre reçu n° {{2}} du {{3}} : {{4}} kg de {{5}}. Montant : {{6}} FCFA. Merci pour votre livraison. {{7}}
   - `paiement_producteur` :
     > Bonjour {{1}}, un paiement de {{2}} FCFA vous a été fait ({{3}}). Reste dû par la coopérative : {{4}} FCFA. {{5}}
   - `annonce_cooperative` (catégorie Marketing) :
     > Message de {{1}} : {{2}}

4. Dans CacaoCoop : **Paramètres → Configuration WhatsApp**. Collez l'identifiant du numéro et le jeton, cochez
   **envois WhatsApp activés**, puis enregistrez.
5. Sur la fiche de chaque producteur qui est d'accord, cochez **« accepte de recevoir ses reçus par WhatsApp »**.
   **Ne cochez jamais cette case sans son accord** : Meta l'exige, et un producteur peut bloquer votre numéro.

Le suivi des envois se trouve dans **Paiements → Messages WhatsApp** : messages envoyés, en attente ou en échec (avec
la raison), bouton « Envoyer maintenant » et bouton « Envoyer une annonce ».

## 5. Sauvegardes (très important)

Toutes les données sont sur l'ordinateur principal, dans le dossier `data` de l'installation. Faites une sauvegarde
**au moins chaque semaine**, sur une clé USB :

- menu Démarrer → CacaoCoop → **Sauvegarder les données**. La copie va dans le dossier `sauvegardes` ;
- copiez ensuite ce dossier sur une clé USB, que vous rangez ailleurs que l'ordinateur.

## 6. Mise à jour et désinstallation

- **Mettre à jour** : lancez le nouveau `Installer-CacaoCoop.exe`. Les données sont conservées. Faites quand même
  une sauvegarde avant.
- **Désinstaller** : Paramètres Windows → Applications → CacaoCoop → Désinstaller. Les dossiers `data` et
  `sauvegardes` sont conservés. Supprimez-les vous-même seulement si vous êtes sûr de ne plus en avoir besoin.

## Problèmes fréquents

| Problème | Solution |
|---|---|
| Le navigateur ne s'ouvre pas | Ouvrez-le vous-même à l'adresse `http://127.0.0.1:8000` |
| « Le port est déjà utilisé » | CacaoCoop est déjà ouvert : cherchez sa fenêtre noire dans la barre des tâches |
| La tablette n'arrive pas à se connecter | Même Wi-Fi que l'ordinateur ? Lancé avec « réseau (tablettes) » ? Accès réseau autorisé par Windows ? |
| Mot de passe administrateur oublié | Dans le dossier d'installation : `python\python.exe manage.py changepassword <identifiant>` |
