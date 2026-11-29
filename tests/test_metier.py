from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase, override_settings

from achats.models import Achat
from core.models import Campagne, Magasin, PrixDuJour, Section
from paiements.models import Avance, Paiement, Prime, situation_producteur
from producteurs.models import AugmentationQuota, CertificationProducteur, Parcelle, Producteur, Programme
from stocks.models import Exportateur, LigneLot, Livraison, Lot, stock_par_magasin


class Donnees(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.campagne = Campagne.objects.create(
            libelle="2026-2027", date_debut=date(2026, 10, 1), date_fin=date(2027, 3, 31),
            prix_kg=Decimal("2800"), active=True,
        )
        cls.section = Section.objects.create(nom="Gnamagui")
        cls.magasin = Magasin.objects.create(code="M01", nom="Central", capacite_kg=10000)
        cls.autre_magasin = Magasin.objects.create(code="M02", nom="Annexe")
        cls.producteur = Producteur.objects.create(nom="Kouassi", prenoms="Jean", section=cls.section,
                                                   numero_carte_ccc="CI-000001")
        cls.parcelle = Parcelle.objects.create(producteur=cls.producteur, superficie_ha=Decimal("2.5"))
        from core.models import Cooperative
        Cooperative.objects.create(nom="Coop test", filieres="cafe_cacao", culture_choisie=True)
        # Un administrateur existe : l'assistant de première installation est terminé.
        User.objects.create_superuser("proprietaire", "proprietaire@example.com", "motdepasse-proprio")

    def achat(self, **kw):
        valeurs = dict(campagne=self.campagne, producteur=self.producteur, magasin=self.magasin,
                       poids_brut=Decimal("103"), tare=Decimal("3"), date=date(2026, 10, 15))
        valeurs.update(kw)
        return Achat.objects.create(**valeurs)


@override_settings(ALLOWED_HOSTS=["testserver"])
class CalculsTests(Donnees):
    def test_codes_generes(self):
        self.assertEqual(self.producteur.code, f"P{self.producteur.pk:05d}")
        self.assertTrue(self.parcelle.code.startswith(self.producteur.code))
        a = self.achat()
        self.assertEqual(a.numero, f"ACH-2026-{a.pk:06d}")

    def test_poids_net_et_montant(self):
        a = self.achat(refaction=Decimal("2"))
        # (103 - 3) * (1 - 2 %) = 98 kg ; 98 * 2800 = 274 400
        self.assertEqual(a.poids_net, Decimal("98.00"))
        self.assertEqual(a.prix_kg, Decimal("2800"))
        self.assertEqual(a.montant, Decimal("274400"))

    def test_prix_specifique(self):
        a = self.achat(prix_kg=Decimal("2900"))
        self.assertEqual(a.montant, Decimal("290000"))

    def test_une_seule_campagne_active(self):
        nouvelle = Campagne.objects.create(libelle="2027-2028", date_debut=date(2027, 10, 1),
                                           date_fin=date(2028, 3, 31), active=True)
        self.campagne.refresh_from_db()
        self.assertFalse(self.campagne.active)
        self.assertEqual(Campagne.objects.active(), nouvelle)

    def test_situation_producteur(self):
        self.achat()  # 280 000
        Prime.objects.create(campagne=self.campagne, producteur=self.producteur, montant=Decimal("10000"))
        Avance.objects.create(campagne=self.campagne, producteur=self.producteur, montant=Decimal("50000"))
        Paiement.objects.create(campagne=self.campagne, producteur=self.producteur, montant=Decimal("200000"))
        s = situation_producteur(self.producteur)
        self.assertEqual(s["achats"], Decimal("280000"))
        self.assertEqual(s["solde"], Decimal("40000"))

    def test_stock_exclut_lots_livres(self):
        a1, a2 = self.achat(), self.achat()
        lot = Lot.objects.create(magasin=self.magasin, campagne=self.campagne)
        LigneLot.placer(lot, a1)
        Lot.objects.filter(pk=lot.pk).update(statut="livre")
        ligne = next(l for l in stock_par_magasin() if l["magasin"] == self.magasin)
        self.assertEqual(ligne["poids"], a2.poids_net)
        self.assertEqual(ligne["non_certifie"], a2.poids_net)
        self.assertEqual(ligne["taux_remplissage"], Decimal("1"))

    def test_prix_du_jour(self):
        PrixDuJour.objects.create(campagne=self.campagne, date=date(2026, 10, 15), prix_kg=Decimal("2900"))
        PrixDuJour.objects.create(campagne=self.campagne, date=date(2026, 10, 15), magasin=self.autre_magasin,
                                  prix_kg=Decimal("2950"))
        a = self.achat()
        self.assertEqual((a.prix_kg, a.source_prix), (Decimal("2900"), "jour"))
        self.assertEqual(self.achat(magasin=self.autre_magasin).prix_kg, Decimal("2950"))
        self.assertEqual(self.achat(date=date(2026, 10, 16)).source_prix, "campagne")
        self.assertEqual(self.achat(prix_kg=Decimal("3000")).source_prix, "manuel")


class CertificationTests(Donnees):
    """Exemple : producteur de 3 ha certifié RA, rendement de référence 500 kg/ha → 1 500 kg certifiables."""

    def setUp(self):
        self.ra = Programme.objects.create(code="RA", nom="Rainforest Alliance", prime_kg=Decimal("50"),
                                           rendement_reference_kg_ha=Decimal("500"))
        Parcelle.objects.filter(pk=self.parcelle.pk).update(superficie_ha=Decimal("3"))
        self.certif = CertificationProducteur.objects.create(
            producteur=self.producteur, programme=self.ra, campagne=self.campagne)

    def test_quota_depuis_superficie(self):
        self.assertEqual(self.certif.quota_kg, Decimal("1500.00"))

    def test_recu_500_kg_certifie(self):
        a = self.achat(poids_brut=Decimal("505"), tare=Decimal("5"))
        self.assertEqual((a.poids_certifie, a.poids_non_certifie), (Decimal("500.00"), Decimal("0.00")))
        self.assertEqual(a.programme, self.ra)
        self.assertEqual(a.montant, Decimal("1400000"))
        self.assertEqual(a.montant_prime, Decimal("25000"))
        self.assertEqual(situation_producteur(self.producteur)["solde"], Decimal("1425000"))

    def test_depassement_du_volume_estime(self):
        self.achat(poids_brut=Decimal("1203"))  # 1 200 kg certifiés
        a = self.achat(poids_brut=Decimal("503"))  # 300 restants
        self.assertEqual((a.poids_certifie, a.poids_non_certifie), (Decimal("300.00"), Decimal("200.00")))
        a3 = self.achat()
        self.assertEqual(a3.poids_certifie, 0)
        self.assertIsNone(a3.programme)

    def test_producteur_en_conversion_ou_force_non_certifie(self):
        self.assertEqual(self.achat(vendre_non_certifie=True).poids_certifie, 0)
        CertificationProducteur.objects.filter(pk=self.certif.pk).update(statut="conversion")
        self.assertEqual(self.achat().poids_certifie, 0)

    def test_segregation_des_lots(self):
        a = self.achat(poids_brut=Decimal("1703"))  # 1 500 certifiés + 200 non certifiés
        lot_ra = Lot.objects.create(magasin=self.magasin, campagne=self.campagne, programme=self.ra)
        lot_conv = Lot.objects.create(magasin=self.magasin, campagne=self.campagne)
        LigneLot.placer(lot_ra, a)
        LigneLot.placer(lot_conv, a)
        self.assertEqual(lot_ra.poids_net, Decimal("1500.00"))
        self.assertEqual(lot_conv.poids_net, Decimal("200.00"))
        self.assertIsNone(LigneLot.placer(lot_ra, a))  # plus rien à placer
        self.assertTrue(lot_ra.numero.startswith("LOT-M01-RA-"))
        with self.assertRaises(Exception):
            Livraison.verifier_lots([lot_ra, lot_conv])

    def test_grade_calcule(self):
        lot = Lot.objects.create(magasin=self.magasin, campagne=self.campagne, taux_moisi=Decimal("2"),
                                 taux_ardoise=Decimal("3"), taux_defauts=Decimal("1"), humidite=Decimal("7"))
        self.assertEqual(lot.grade, "grade1")
        lot.taux_ardoise = Decimal("7")
        lot.save()
        self.assertEqual(lot.grade, "grade2")
        lot.humidite = Decimal("9")
        lot.save()
        self.assertEqual(lot.grade, "hors_standard")


@override_settings(ALLOWED_HOSTS=["testserver"])
class VuesTests(Donnees):
    def setUp(self):
        self.user = User.objects.create_superuser("admin", "admin@example.com", "motdepasse123")
        self.client.force_login(self.user)
        session = self.client.session
        session["filiere"] = "cafe_cacao"  # choix de la culture fait à l'entrée
        session.save()

    def test_une_seule_culture_visible(self):
        self.assertRedirects(self.client.get("/filiere/"), "/")  # choix déjà fait : écran fermé
        page = self.client.get("/").content.decode()
        self.assertIn("CacaoCoop", page)
        for autre in ("HévéaCoop", "PalmCoop", "Hévéa", "Palmier à huile", "⇄"):
            self.assertNotIn(autre, page)

    def test_connexion_obligatoire(self):
        self.client.logout()
        r = self.client.get("/achats/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/connexion/", r["Location"])

    def test_saisie_achat(self):
        r = self.client.post("/achats/nouveau/", {
            "date": "2026-10-20", "campagne": self.campagne.pk, "magasin": self.magasin.pk,
            "producteur": self.producteur.pk, "parcelle": self.parcelle.pk, "nombre_sacs": 2,
            "poids_brut": "130", "tare": "2", "refaction": "0", "qualite": "grade1", "prix_kg": "",
        })
        achat = Achat.objects.get()
        self.assertRedirects(r, f"/achats/{achat.pk}/")
        self.assertEqual(achat.montant, Decimal("358400"))
        self.assertEqual(achat.agent, self.user)

    def test_achat_tare_invalide(self):
        r = self.client.post("/achats/nouveau/", {
            "date": "2026-10-20", "campagne": self.campagne.pk, "magasin": self.magasin.pk,
            "producteur": self.producteur.pk, "nombre_sacs": 1, "poids_brut": "10", "tare": "12",
            "refaction": "0", "qualite": "grade1",
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Achat.objects.exists())

    def test_parcelle_d_un_autre_producteur_refusee(self):
        autre = Producteur.objects.create(nom="Yao", prenoms="Aya")
        parcelle_autre = Parcelle.objects.create(producteur=autre, superficie_ha=1)
        r = self.client.post("/achats/nouveau/", {
            "date": "2026-10-20", "campagne": self.campagne.pk, "magasin": self.magasin.pk,
            "producteur": self.producteur.pk, "parcelle": parcelle_autre.pk, "nombre_sacs": 1,
            "poids_brut": "60", "tare": "1", "refaction": "0", "qualite": "grade1",
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Achat.objects.exists())

    def test_paiement_limite_au_solde(self):
        self.achat()  # 280 000 dus
        donnees = {"date": "2026-10-21", "campagne": self.campagne.pk, "producteur": self.producteur.pk,
                   "mode": "especes"}
        r = self.client.post("/paiements/nouveau/", {**donnees, "montant": "300000"})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Paiement.objects.exists())
        r = self.client.post("/paiements/nouveau/", {**donnees, "montant": "280000"})
        paiement = Paiement.objects.get()
        self.assertRedirects(r, f"/paiements/{paiement.pk}/recu/")

    def test_cycle_lot_livraison(self):
        a1 = self.achat()
        a_autre_magasin = self.achat(magasin=self.autre_magasin)
        lot = Lot.objects.create(magasin=self.magasin, campagne=self.campagne)
        self.client.post(f"/stocks/lots/{lot.pk}/achats/", {"achats": [a1.pk, a_autre_magasin.pk]})
        self.assertEqual([l.achat for l in lot.lignes.all()], [a1])  # l'achat d'un autre magasin est ignoré
        self.client.post(f"/stocks/lots/{lot.pk}/statut/", {"statut": "ferme"})
        lot.refresh_from_db()
        self.assertEqual(lot.statut, "ferme")

        exportateur = Exportateur.objects.create(nom="Export SA")
        self.client.post("/stocks/livraisons/nouvelle/", {
            "date": "2026-11-01", "exportateur": exportateur.pk, "lots": [lot.pk],
            "poids_livre": "99.5", "prix_kg": "2950", "destination": "abidjan", "numero_connaissement": "CN-1",
        })
        livraison = Livraison.objects.get()
        lot.refresh_from_db()
        self.assertEqual(lot.statut, "livre")
        self.assertEqual(livraison.ecart_poids, Decimal("-0.50"))
        self.assertEqual(livraison.nombre_sacs, 1)
        r = self.client.get(f"/stocks/livraisons/{livraison.pk}/connaissement/")
        self.assertContains(r, "CN-1")
        self.assertContains(r, self.producteur.code)

        # Un achat placé dans un lot ne peut plus être modifié.
        r = self.client.post(f"/achats/{a1.pk}/modifier/", {
            "date": "2026-10-15", "campagne": self.campagne.pk, "magasin": self.magasin.pk,
            "producteur": self.producteur.pk, "nombre_sacs": 1, "poids_brut": "200", "tare": "3",
            "refaction": "0", "qualite": "grade1",
        })
        self.assertEqual(r.status_code, 200)
        a1.refresh_from_db()
        self.assertEqual(a1.poids_brut, Decimal("103"))

        # Supprimer la livraison remet le lot en stock.
        self.client.post(f"/stocks/livraisons/{livraison.pk}/supprimer/")
        lot.refresh_from_db()
        self.assertEqual(lot.statut, "ferme")

    def test_pages_principales(self):
        a = self.achat()
        for url in ["/", "/rapports/", "/producteurs/", f"/producteurs/{self.producteur.pk}/",
                    "/producteurs/parcelles/", "/achats/", f"/achats/{a.pk}/recu/", "/paiements/situation/",
                    f"/paiements/releve/{self.producteur.pk}/", "/stocks/", "/stocks/lots/", "/stocks/livraisons/",
                    "/achats/export.csv", "/producteurs/parcelles/export.csv", "/producteurs/certifications/",
                    "/producteurs/certifications/export.csv", "/stocks/livraisons/export-ccc.csv",
                    f"/producteurs/{self.producteur.pk}/infos.json", "/manifest.webmanifest", "/sw.js"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


@override_settings(ALLOWED_HOSTS=["testserver"])
class RolesTests(Donnees):
    def test_agent_ne_peut_pas_payer(self):
        call_command("init_coop", stdout=open("/dev/null", "w"))
        agent = User.objects.create_user("agent", password="motdepasse123")
        agent.groups.add(Group.objects.get(name="Agent d'achat"))
        self.client.force_login(agent)
        self.assertEqual(self.client.get("/achats/nouveau/").status_code, 200)
        self.assertEqual(self.client.get("/paiements/nouveau/").status_code, 403)

    def test_donnees_demo(self):
        Producteur.objects.all().delete()
        call_command("init_coop", "--demo", stdout=open("/dev/null", "w"))
        self.assertEqual(Producteur.objects.count(), 20)
        self.assertTrue(Livraison.objects.exists())


@override_settings(ALLOWED_HOSTS=["testserver"])
class QuotaNormeTests(Donnees):
    """Exemple de la coopérative : 1 ha, norme de 1 tonne par hectare."""

    def setUp(self):
        self.ra = Programme.objects.create(code="RA", nom="Rainforest Alliance")  # 1 000 kg/ha par défaut
        Producteur.objects.filter(pk=self.producteur.pk).update(numero_carte_ccc="CI-123456")
        Parcelle.objects.filter(pk=self.parcelle.pk).update(superficie_ha=Decimal("1"))
        self.certif = CertificationProducteur.objects.create(
            producteur=self.producteur, programme=self.ra, campagne=self.campagne)

    def test_1_ha_puis_500_kg_puis_500_kg(self):
        self.assertEqual(self.certif.quota_kg, Decimal("1000.00"))
        self.achat(poids_brut=Decimal("500"), tare=Decimal("0"))
        self.assertEqual(self.certif.volume_restant(), Decimal("500.00"))
        self.assertFalse(self.certif.quota_epuise)
        self.achat(poids_brut=Decimal("500"), tare=Decimal("0"))
        self.assertEqual(self.certif.volume_restant(), Decimal("0"))
        self.assertTrue(self.certif.quota_epuise)
        troisieme = self.achat(poids_brut=Decimal("200"), tare=Decimal("0"))
        self.assertEqual((troisieme.poids_certifie, troisieme.poids_non_certifie), (0, Decimal("200.00")))

    def test_estimation_au_dela_de_la_norme_refusee(self):
        from django.core.exceptions import ValidationError

        self.certif.production_estimee_kg = Decimal("1500")
        with self.assertRaises(ValidationError):
            self.certif.full_clean()
        self.certif.production_estimee_kg = Decimal("800")
        self.certif.full_clean()

    def test_augmentation_justifiee_et_approuvee(self):
        from django.core.exceptions import ValidationError

        self.achat(poids_brut=Decimal("1000"), tare=Decimal("0"))
        agent = User.objects.create_user("agent", password="motdepasse123")
        responsable = User.objects.create_user("responsable", password="motdepasse123")
        demande = AugmentationQuota.objects.create(
            certification=self.certif, quantite_kg=Decimal("300"), motif="nouvelle_parcelle",
            justification="Nouvelle parcelle de 0,3 ha mesurée au GPS le 12/10.", demande_par=agent)
        self.assertEqual(self.certif.quota_kg, Decimal("1000.00"))  # pas encore approuvée
        with self.assertRaises(ValidationError):
            demande.decider(agent, True)  # pas d'auto-approbation
        demande.decider(responsable, True)
        self.assertEqual(self.certif.quota_kg, Decimal("1300.00"))
        a = self.achat(poids_brut=Decimal("400"), tare=Decimal("0"))
        self.assertEqual((a.poids_certifie, a.poids_non_certifie), (Decimal("300.00"), Decimal("100.00")))

    def test_ecrans(self):
        admin = User.objects.create_superuser("admin", "admin@example.com", "motdepasse123")
        self.client.force_login(admin)
        infos = self.client.get(f"/producteurs/{self.producteur.pk}/infos.json").json()
        self.assertEqual(infos["carte"], "CI-123456")
        self.assertEqual(infos["certifications"][0]["restant"], 1000.0)
        a = self.achat(poids_brut=Decimal("500"), tare=Decimal("0"))
        recu = self.client.get(f"/achats/{a.pk}/recu/")
        self.assertContains(recu, "CI-123456")
        self.assertContains(recu, "Reste du quota")
        self.assertContains(recu, "1 ha × 1 000 kg/ha (norme)")
        r = self.client.post("/producteurs/quotas/demande/", {
            "certification": self.certif.pk, "quantite_kg": "200", "motif": "rendement_constate",
            "justification": "Comptage des cabosses lors de l'inspection interne du 05/10.",
        })
        self.assertRedirects(r, "/producteurs/quotas/")
        demande = AugmentationQuota.objects.get()
        self.assertEqual(demande.demande_par, admin)
        self.client.post(f"/producteurs/quotas/{demande.pk}/decision/", {"decision": "approuver"})
        demande.refresh_from_db()
        self.assertEqual(demande.statut, "approuvee")  # un super-utilisateur peut approuver seul
        self.assertEqual(self.client.get("/producteurs/quotas/").status_code, 200)

    def test_agent_ne_peut_pas_approuver(self):
        call_command("init_coop", stdout=open("/dev/null", "w"))
        agent = User.objects.create_user("agent", password="motdepasse123")
        agent.groups.add(Group.objects.get(name="Agent d'achat"))
        chef = User.objects.create_user("chef", password="motdepasse123")
        chef.groups.add(Group.objects.get(name="Administrateur"))
        demande = AugmentationQuota.objects.create(
            certification=self.certif, quantite_kg=Decimal("100"), motif="autre",
            justification="Justification suffisamment détaillée pour le test.", demande_par=agent)
        self.client.force_login(agent)
        self.assertEqual(self.client.post(f"/producteurs/quotas/{demande.pk}/decision/",
                                          {"decision": "approuver"}).status_code, 403)
        self.client.force_login(chef)
        self.client.post(f"/producteurs/quotas/{demande.pk}/decision/", {"decision": "approuver"})
        demande.refresh_from_db()
        self.assertEqual(demande.statut, "approuvee")


@override_settings(ALLOWED_HOSTS=["testserver"])
class CollecteTerrainTests(Donnees):
    def setUp(self):
        self.user = User.objects.create_superuser("peseur", "peseur@example.com", "motdepasse123")
        self.client.force_login(self.user)
        self.ra = Programme.objects.create(code="RA", nom="Rainforest Alliance")
        Parcelle.objects.filter(pk=self.parcelle.pk).update(superficie_ha=Decimal("1"))
        CertificationProducteur.objects.create(producteur=self.producteur, programme=self.ra, campagne=self.campagne)

    def saisie(self, **kw):
        donnees = {"reference": "abc-123", "date": "2026-10-20", "campagne": self.campagne.pk,
                   "magasin": self.magasin.pk, "producteur": self.producteur.pk, "nombre_sacs": 8,
                   "poids_brut": 505, "tare": 5, "refaction": 0, "qualite": "grade1", "humidite": None}
        donnees.update(kw)
        return self.client.post("/achats/terrain/synchroniser/", donnees, content_type="application/json")

    def test_donnees_pour_la_tablette(self):
        d = self.client.get("/achats/terrain/donnees.json").json()
        p = next(x for x in d["producteurs"] if x["id"] == self.producteur.pk)
        self.assertEqual(p["certifications"][0]["restant"], 1000.0)
        self.assertEqual(d["magasins"][0]["prix_kg"], 2800.0)
        self.assertEqual(self.client.get("/achats/terrain/").status_code, 200)

    def test_synchronisation_sans_doublon(self):
        r = self.saisie().json()
        self.assertEqual(r["statut"], "ok")
        self.assertEqual(r["poids_certifie"], 500.0)
        achat = Achat.objects.get()
        self.assertEqual((achat.reference_terrain, achat.agent), ("abc-123", self.user))
        self.assertEqual(self.saisie().json()["statut"], "deja")  # renvoi après coupure réseau
        self.assertEqual(Achat.objects.count(), 1)

    def test_saisie_invalide(self):
        r = self.saisie(reference="x-1", tare=600)
        self.assertEqual(r.status_code, 422)
        self.assertFalse(Achat.objects.exists())
        self.assertEqual(self.client.post("/achats/terrain/synchroniser/", "pas du json",
                                          content_type="application/json").status_code, 400)


@override_settings(ALLOWED_HOSTS=["testserver"])
class InstallationTests(TestCase):
    def setUp(self):
        from core import installation
        installation._installe = False
        self.addCleanup(setattr, installation, "_installe", False)

    def test_assistant(self):
        r = self.client.get("/achats/")
        self.assertRedirects(r, "/installation/")
        page = self.client.get("/installation/")
        self.assertContains(page, 'name="filiere" value="hevea"')  # choix de la culture
        r = self.client.post("/installation/", {
            "filiere": "cafe_cacao", "nom": "SCOOPS Espoir de Soubré", "code_ccc": "CCC-0042",
            "identifiant": "chef", "mot_de_passe": "Cacao-2026!", "confirmation": "Cacao-2026!",
            "prix_cacao": "2800", "magasin_code": "M01", "magasin_nom": "Magasin central",
        })
        self.assertRedirects(r, "/")
        chef = User.objects.get(username="chef")
        self.assertTrue(chef.is_superuser)
        self.assertTrue(chef.groups.filter(name="Administrateur").exists())
        campagne = Campagne.objects.get()
        self.assertEqual((campagne.produit, campagne.prix_kg, campagne.date_debut.month), ("cacao", 2800, 10))
        self.assertEqual(Programme.objects.count(), 2)  # RA et ARS 1000 créés
        self.assertRedirects(self.client.get("/installation/"), "/")  # assistant fermé

    def test_mot_de_passe_trop_simple(self):
        r = self.client.post("/installation/", {
            "filiere": "cafe_cacao", "nom": "Coop", "identifiant": "chef", "mot_de_passe": "1234",
            "confirmation": "1234", "prix_cacao": "2800", "magasin_code": "M01", "magasin_nom": "Central",
        })
        self.assertEqual(r.status_code, 200)
        self.assertFalse(User.objects.exists())


@override_settings(ALLOWED_HOSTS=["testserver"])
class FilieresTests(TestCase):
    """Une culture par installation : choisie une fois, puis seule présentée."""

    def setUp(self):
        from core import installation

        installation._installe = False
        self.addCleanup(setattr, installation, "_installe", False)

    def installer(self, culture, **prix):
        from core.models import Cooperative

        r = self.client.post("/installation/", {
            "filiere": culture, "nom": "Coop Sud", "identifiant": "chef", "mot_de_passe": "Cacao-2026!",
            "confirmation": "Cacao-2026!", "magasin_code": "M01", "magasin_nom": "Central", **prix,
        })
        self.assertEqual(r.status_code, 302)
        self.coop = Cooperative.objects.get()
        self.magasin = Magasin.objects.get()

    def test_hevea_seulement(self):
        self.installer("hevea", prix_caoutchouc="400")
        self.assertEqual((self.coop.filieres, self.coop.culture_choisie), ("hevea", True))
        campagne = Campagne.objects.get()
        self.assertEqual((campagne.produit, campagne.date_debut.month), ("caoutchouc", 1))
        self.assertEqual(list(Programme.objects.values_list("code", flat=True)), ["FSC"])
        page = self.client.get("/").content.decode()
        self.assertIn("HévéaCoop", page)
        for autre in ("CacaoCoop", "PalmCoop", "Palmier à huile", "Café-Cacao"):
            self.assertNotIn(autre, page)
        self.assertRedirects(self.client.get("/filiere/?f=palmier"), "/")  # plus de changement possible

    def test_palmier_seulement(self):
        self.installer("palmier", prix_regimes="90")
        self.assertEqual(Programme.objects.get().code, "RSPO")
        self.assertEqual(Programme.objects.get().rendement_max_kg_ha, Decimal("15000"))
        self.assertContains(self.client.get("/"), "PalmCoop")

    def test_hevea_paye_au_caoutchouc_sec(self):
        self.installer("hevea", prix_caoutchouc="400")
        hevea = Campagne.objects.get()
        producteur = Producteur.objects.create(nom="Assi", prenoms="Rose")
        a = Achat.objects.create(campagne=hevea, producteur=producteur, magasin=self.magasin, poids_brut=201,
                                 tare=1, qualite="fonds_tasse", drc=Decimal("55"))
        self.assertEqual(a.montant, Decimal("80000"))  # payé au poids humide : 200 kg × 400
        Campagne.objects.filter(pk=hevea.pk).update(prix_sur_sec=True)
        a.refresh_from_db()
        a.save()
        self.assertEqual(a.montant, Decimal("44000"))  # 200 kg × 55 % = 110 kg secs × 400
        self.assertEqual(self.client.get("/achats/").context["totaux"]["nombre"], 1)

    def test_carte_producteur_obligatoire_cafe_cacao_seulement(self):
        donnees = {"date": "2026-10-20", "nombre_sacs": 1, "poids_brut": "60", "tare": "1", "refaction": "0"}
        self.installer("cafe_cacao", prix_cacao="2800")
        sans_carte = Producteur.objects.create(nom="Yao", prenoms="Aya")
        cacao = Campagne.objects.get(produit="cacao")
        r = self.client.post("/achats/nouveau/", {**donnees, "campagne": cacao.pk, "magasin": self.magasin.pk,
                                                  "producteur": sans_carte.pk, "qualite": "grade1"})
        self.assertContains(r, "carte du producteur est obligatoire")
        self.assertFalse(Achat.objects.exists())

    def test_hevea_sans_carte_ccc(self):
        self.installer("hevea", prix_caoutchouc="400")
        sans_carte = Producteur.objects.create(nom="Yao", prenoms="Aya")
        r = self.client.post("/achats/nouveau/", {
            "date": "2026-10-20", "campagne": Campagne.objects.get().pk, "magasin": self.magasin.pk,
            "producteur": sans_carte.pk, "nombre_sacs": 1, "poids_brut": "60", "tare": "1", "refaction": "0",
            "qualite": "fonds_tasse"})
        self.assertEqual(r.status_code, 302)

    def test_bordereau_usine_pour_l_hevea(self):
        from stocks.models import Exportateur, LigneLot, Livraison, Lot

        self.installer("hevea", prix_caoutchouc="400")
        hevea = Campagne.objects.get()
        producteur = Producteur.objects.create(nom="Brou", prenoms="Eric")
        a = Achat.objects.create(campagne=hevea, producteur=producteur, magasin=self.magasin, poids_brut=501,
                                 tare=1, qualite="fonds_tasse")
        lot = Lot.objects.create(magasin=self.magasin, campagne=hevea, drc=Decimal("54"))
        LigneLot.placer(lot, a)
        liv = Livraison.objects.create(exportateur=Exportateur.objects.create(nom="Usine SAPH"), poids_livre=500,
                                       prix_kg=450)
        liv.lots.add(lot)
        page = self.client.get(f"/stocks/livraisons/{liv.pk}/connaissement/?exemplaires=1")
        self.assertContains(page, "BORDEREAU DE LIVRAISON USINE")
        self.assertContains(page, "Souche : Usine")
        self.assertNotContains(page, "SYDORE")


@override_settings(ALLOWED_HOSTS=["testserver"])
class MiseAJourChoixCultureTests(TestCase):
    """Installation mise à jour (culture pas encore choisie) : l'administrateur choisit une fois, puis c'est fini."""

    def setUp(self):
        from core.models import Cooperative

        Cooperative.objects.create(nom="Coop ancienne")  # café-cacao par défaut, culture non choisie
        Campagne.objects.create(libelle="2026-2027", produit="cacao", date_debut=date(2026, 10, 1),
                                date_fin=date(2027, 9, 30), prix_kg=2800, active=True)
        self.admin = User.objects.create_superuser("chef", "chef@example.com", "motdepasse123")
        self.client.force_login(self.admin)

    def test_choix_unique(self):
        self.assertRedirects(self.client.get("/achats/"), "/filiere/")
        page = self.client.get("/filiere/")
        for culture in ("Café-Cacao", "Hévéa", "Palmier à huile"):
            self.assertContains(page, culture)
        confirmation = self.client.get("/filiere/?f=cafe_cacao")
        self.assertContains(confirmation, "définitif")
        self.assertContains(confirmation, 'value="2800')  # prix de la campagne en cours repris
        r = self.client.post("/filiere/", {"f": "cafe_cacao", "confirmer": "1", "prix_cacao": "2800"})
        self.assertRedirects(r, "/")
        self.assertRedirects(self.client.get("/filiere/"), "/")  # écran fermé pour toujours
        self.assertEqual(self.client.get("/achats/").status_code, 200)

    def test_seul_l_administrateur_choisit(self):
        agent = User.objects.create_user("agent", password="motdepasse123")
        self.client.force_login(agent)
        self.client.post("/filiere/", {"f": "hevea", "confirmer": "1", "prix_caoutchouc": "400"})
        from core.models import Cooperative
        self.assertFalse(Cooperative.objects.get().culture_choisie)


class FausseReponse:
    def __init__(self, corps):
        self.corps = corps

    def read(self):
        return self.corps

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@override_settings(ALLOWED_HOSTS=["testserver"])
class WhatsAppTests(Donnees):
    def setUp(self):
        from messagerie.models import ConfigurationWhatsApp

        self.config = ConfigurationWhatsApp.objects.create(actif=True, identifiant_numero="123456",
                                                           jeton_acces="JETON-TEST")
        Producteur.objects.filter(pk=self.producteur.pk).update(telephone="07 12 34 56 78", accepte_whatsapp=True)
        self.producteur.refresh_from_db()

    def test_numeros(self):
        from messagerie.services import numero_international

        self.assertEqual(numero_international("07 12 34 56 78"), "2250712345678")
        self.assertEqual(numero_international("+225 07 12 34 56 78"), "2250712345678")
        self.assertEqual(numero_international("00225 0712345678"), "2250712345678")
        self.assertIsNone(numero_international("12"))

    def test_recu_mis_en_file_apres_la_pesee(self):
        from messagerie.models import MessageWhatsApp

        with self.captureOnCommitCallbacks(execute=True):
            achat = self.achat()
        message = MessageWhatsApp.objects.get()
        self.assertEqual((message.type_message, message.numero, message.achat), ("recu", "2250712345678", achat))
        self.assertEqual(message.parametres[1], achat.numero)
        self.assertIn("280 000", message.apercu)

    def test_pas_de_message_sans_accord_ou_si_desactive(self):
        from messagerie.models import MessageWhatsApp

        Producteur.objects.filter(pk=self.producteur.pk).update(accepte_whatsapp=False)
        self.producteur.refresh_from_db()
        with self.captureOnCommitCallbacks(execute=True):
            self.achat()
        Producteur.objects.filter(pk=self.producteur.pk).update(accepte_whatsapp=True)
        self.producteur.refresh_from_db()
        self.config.actif = False
        self.config.save()
        with self.captureOnCommitCallbacks(execute=True):
            self.achat()
        self.assertFalse(MessageWhatsApp.objects.exists())

    def test_envoi_reussi_echec_et_hors_ligne(self):
        import json
        import urllib.error

        from messagerie.models import MessageWhatsApp
        from messagerie.services import envoyer_en_attente

        with self.captureOnCommitCallbacks(execute=True):
            Paiement.objects.create(campagne=self.campagne, producteur=self.producteur, montant=Decimal("10000"))
        message = MessageWhatsApp.objects.get(type_message="paiement")
        requetes = []

        def hors_ligne(requete, timeout):
            raise urllib.error.URLError("pas de réseau")

        self.assertEqual(envoyer_en_attente(ouvrir=hors_ligne), 0)
        message.refresh_from_db()
        self.assertEqual((message.statut, message.tentatives), ("en_attente", 1))

        def meta(requete, timeout):
            requetes.append(requete)
            return FausseReponse(b'{"messages": [{"id": "wamid.ABC"}]}')

        self.assertEqual(envoyer_en_attente(ouvrir=meta), 1)
        message.refresh_from_db()
        self.assertEqual((message.statut, message.identifiant_meta), ("envoye", "wamid.ABC"))
        corps = json.loads(requetes[0].data)
        self.assertEqual(requetes[0].full_url, "https://graph.facebook.com/v21.0/123456/messages")
        self.assertEqual(requetes[0].get_header("Authorization"), "Bearer JETON-TEST")
        self.assertEqual((corps["to"], corps["template"]["name"]), ("2250712345678", "paiement_producteur"))

        autre = MessageWhatsApp.objects.create(type_message="annonce", numero="2250700000000", modele="x")

        def refus(requete, timeout):
            import io
            raise urllib.error.HTTPError(requete.full_url, 400, "Bad Request", {},
                                         io.BytesIO(b'{"error": {"message": "Template does not exist"}}'))

        envoyer_en_attente(ouvrir=refus)
        autre.refresh_from_db()
        self.assertEqual(autre.statut, "echec")
        self.assertIn("Template does not exist", autre.erreur)

    def test_pages(self):
        from unittest import mock

        admin = User.objects.create_superuser("admin", "admin@example.com", "motdepasse123")
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/messages/").status_code, 200)
        with mock.patch("messagerie.views.envoyer_en_attente", return_value=0):
            r = self.client.post("/messages/annonce/", {"texte": "Prix du jour : 2 900 F/kg"})
        self.assertRedirects(r, "/messages/")
        from messagerie.models import MessageWhatsApp
        self.assertEqual(MessageWhatsApp.objects.get().type_message, "annonce")
