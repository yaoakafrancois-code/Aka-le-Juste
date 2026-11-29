"""Assemble le kit d'installation à copier sur une clé USB.

    python outils/kit_cle_usb.py dist

Entrées (dans le dossier donné) : Installer-CacaoCoop.exe, CacaoCoop-portable-windows.zip, CacaoCoop-android.apk.
Sortie : Kit-CacaoCoop-cle-USB.zip, à extraire une fois sur la clé.
"""

import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

LISEZMOI = """KIT D'INSTALLATION CACAOCOOP – version {version}
==============================================

Ce kit se garde sur une clé USB. Il permet d'installer CacaoCoop sur tous les ordinateurs et toutes les tablettes
de la coopérative.

1-Installer-sur-un-ordinateur
    Installer-CacaoCoop.exe : double-cliquez pour installer CacaoCoop sur un ordinateur Windows 10 ou 11.
    Si Windows affiche « Windows a protégé votre ordinateur » : Informations complémentaires, puis Exécuter quand même.
    Au premier démarrage, l'assistant demande la culture de la coopérative (choix définitif) et crée le compte
    administrateur.

2-Utiliser-depuis-la-cle
    CacaoCoop\\CacaoCoop.bat : utiliser le logiciel directement depuis la clé, sans rien installer.
    Les données restent alors sur la clé (dossier CacaoCoop\\data) : faites des sauvegardes.

3-Tablettes-Android
    CacaoCoop-android.apk : copiez ce fichier sur la tablette (câble USB ou adaptateur OTG), puis ouvrez-le.
    Autorisez l'installation d'applications de cette source. Dans l'application, tapez l'adresse affichée sur
    l'ordinateur par « CacaoCoop - réseau (tablettes) ».

GUIDE_INSTALLATION.txt : le guide complet, étape par étape.
"""


def main(dossier):
    dossier = Path(dossier)
    version = (RACINE / "VERSION").read_text(encoding="ascii").strip()
    kit = dossier / "Kit-CacaoCoop-cle-USB.zip"
    racine = "Kit-CacaoCoop"
    with zipfile.ZipFile(kit, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(dossier / "Installer-CacaoCoop.exe", f"{racine}/1-Installer-sur-un-ordinateur/Installer-CacaoCoop.exe")
        with zipfile.ZipFile(dossier / "CacaoCoop-portable-windows.zip") as portable:
            for info in portable.infolist():
                if not info.is_dir():
                    z.writestr(f"{racine}/2-Utiliser-depuis-la-cle/{info.filename}", portable.read(info),
                               zipfile.ZIP_DEFLATED)
        z.write(dossier / "CacaoCoop-android.apk", f"{racine}/3-Tablettes-Android/CacaoCoop-android.apk")
        texte = LISEZMOI.format(version=version).replace("\n", "\r\n")
        z.writestr(f"{racine}/LISEZ-MOI.txt", texte.encode("utf-8-sig"))
        guide = (RACINE / "GUIDE_INSTALLATION.md").read_text(encoding="utf-8").replace("\n", "\r\n")
        z.writestr(f"{racine}/GUIDE_INSTALLATION.txt", guide.encode("utf-8-sig"))
    print(f"Kit : {kit} ({kit.stat().st_size / 1024 / 1024:.0f} Mo)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else RACINE / "dist")
