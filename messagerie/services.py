"""Envoi des messages WhatsApp par l'API officielle de Meta (WhatsApp Cloud API).

Les messages adressés en premier par une entreprise doivent utiliser un **modèle** approuvé par Meta. Le logiciel
remplit les variables {{1}}, {{2}}… des modèles décrits dans le README (section WhatsApp).
"""

import json
import re
import urllib.error
import urllib.request

from django.db import close_old_connections
from django.utils import timezone

from .models import ConfigurationWhatsApp, MessageWhatsApp


def nombre(valeur):
    return f"{valeur:,.0f}".replace(",", " ")


def numero_international(telephone, indicatif="225"):
    """« 07 12 34 56 78 » → « 2250712345678 » ; « +225 07… » ou « 00225… » sont gardés tels quels."""
    chiffres = re.sub(r"\D", "", telephone or "")
    if (telephone or "").strip().startswith("+"):
        return chiffres or None
    if chiffres.startswith("00"):
        return chiffres[2:] or None
    if indicatif and chiffres.startswith(indicatif) and len(chiffres) > len(indicatif) + 7:
        return chiffres
    return (indicatif + chiffres) if len(chiffres) >= 8 else None


def mettre_en_file(type_message, producteur, modele, parametres, apercu, **liens):
    """Prépare un message pour un producteur qui a accepté WhatsApp. Renvoie le message, ou None."""
    config = ConfigurationWhatsApp.courante()
    if not config.actif or producteur is None or not producteur.accepte_whatsapp:
        return None
    numero = numero_international(producteur.telephone_whatsapp or producteur.telephone, config.indicatif_pays)
    if not numero:
        return None
    message = MessageWhatsApp(type_message=type_message, producteur=producteur, numero=numero, modele=modele,
                              apercu=apercu, **liens)
    message.parametres = parametres
    message.save()
    return message


def file_recu(achat):
    config = ConfigurationWhatsApp.courante()
    if not config.envoyer_recus:
        return None
    from core.models import Cooperative

    produit = achat.campagne.infos_produit.nom_court
    parametres = [achat.producteur.nom_complet, achat.numero, f"{achat.date:%d/%m/%Y}",
                  f"{achat.poids_net:.2f}".replace(".", ","), produit, nombre(achat.montant_total),
                  Cooperative.courante().nom]
    apercu = (f"Bonjour {parametres[0]}, reçu {parametres[1]} du {parametres[2]} : {parametres[3]} kg de {produit}, "
              f"montant {parametres[5]} FCFA. {parametres[6]}")
    return mettre_en_file("recu", achat.producteur, config.modele_recu, parametres, apercu, achat=achat)


def file_paiement(paiement):
    config = ConfigurationWhatsApp.courante()
    if not config.envoyer_paiements:
        return None
    from core.models import Cooperative
    from paiements.models import situation_producteur

    solde = situation_producteur(paiement.producteur)["solde"]
    parametres = [paiement.producteur.nom_complet, nombre(paiement.montant), paiement.get_mode_display(),
                  nombre(solde), Cooperative.courante().nom]
    apercu = (f"Bonjour {parametres[0]}, paiement de {parametres[1]} FCFA ({parametres[2]}). "
              f"Reste dû : {parametres[3]} FCFA. {parametres[4]}")
    return mettre_en_file("paiement", paiement.producteur, config.modele_paiement, parametres, apercu,
                          paiement=paiement)


def file_annonce(texte, producteurs):
    from core.models import Cooperative

    config = ConfigurationWhatsApp.courante()
    coop = Cooperative.courante().nom
    messages = [mettre_en_file("annonce", p, config.modele_annonce, [coop, texte], f"{coop} : {texte}")
                for p in producteurs]
    return [m for m in messages if m]


def envoyer(message, config=None, ouvrir=urllib.request.urlopen):
    """Envoie un message. Sans connexion, il reste en attente ; une erreur de Meta le met en échec."""
    config = config or ConfigurationWhatsApp.courante()
    if not config.prete:
        return message
    corps = {
        "messaging_product": "whatsapp",
        "to": message.numero,
        "type": "template",
        "template": {
            "name": message.modele,
            "language": {"code": config.langue},
            "components": [{"type": "body", "parameters": [{"type": "text", "text": t} for t in message.parametres]}],
        },
    }
    requete = urllib.request.Request(
        f"https://graph.facebook.com/{config.version_api}/{config.identifiant_numero}/messages",
        data=json.dumps(corps).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {config.jeton_acces}", "Content-Type": "application/json"},
    )
    message.tentatives += 1
    try:
        with ouvrir(requete, timeout=20) as reponse:
            donnees = json.loads(reponse.read().decode("utf-8") or "{}")
        message.statut = "envoye"
        message.envoye_le = timezone.now()
        message.identifiant_meta = (donnees.get("messages") or [{}])[0].get("id", "")
        message.erreur = ""
    except urllib.error.HTTPError as e:  # Meta a répondu : numéro invalide, modèle inconnu, jeton expiré…
        try:
            detail = json.loads(e.read().decode("utf-8")).get("error", {}).get("message", "")
        except ValueError:
            detail = ""
        message.statut = "echec"
        message.erreur = f"Erreur {e.code} : {detail or e.reason}"
    except (urllib.error.URLError, TimeoutError, OSError) as e:  # pas d'internet : on réessaiera
        message.erreur = f"Connexion impossible ({e}) : nouvel essai automatique."
        if message.tentatives >= MessageWhatsApp.TENTATIVES_MAX:
            message.statut = "echec"
    message.save()
    return message


def envoyer_en_attente(limite=50, ouvrir=urllib.request.urlopen):
    config = ConfigurationWhatsApp.courante()
    if not config.prete:
        return 0
    envoyes = 0
    for message in MessageWhatsApp.objects.filter(statut="en_attente").order_by("cree_le")[:limite]:
        if envoyer(message, config, ouvrir).statut == "envoye":
            envoyes += 1
        elif message.statut == "en_attente":
            break  # toujours pas de connexion : inutile d'insister pour les suivants
    return envoyes


def boucle_envoi(intervalle=60):
    """Tâche de fond du mode bureau : envoie la file d'attente toutes les minutes."""
    import time

    while True:
        try:
            envoyer_en_attente()
        except Exception:  # la boucle ne doit jamais s'arrêter
            pass
        finally:
            close_old_connections()
        time.sleep(intervalle)
