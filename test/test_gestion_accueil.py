"""Tests de libs/gestion_accueil.py (accueil du jour J), de Tableau.rouvrir_inscriptions et des feuilles de match."""
import os
import tempfile
import unittest

from openpyxl import load_workbook

from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.gestion_accueil import GestionAccueil
from libs.gestion_excel import GestionExcel
from libs.match import Match
from libs.tournoi import Tournoi
from test.outils import COMITE, ORGANISATEUR, SETS_J1_GAGNE, creer_joueur, creer_tournoi


def nouveau_joueur(licence, classement="C2", date_naissance="2000-01-01"):
    return creer_joueur(licence, nom="Nouveau", prenom=str(licence), classement=classement,
                        tableau=None, paye=False, date_naissance=date_naissance)


class TestInscrireSurPlace(unittest.TestCase):

    def setUp(self):
        self.tournoi = creer_tournoi([creer_joueur(str(i), classement="C" + str(i)) for i in range(6)],
                                     utilisateur=COMITE)
        self.accueil = GestionAccueil(self.tournoi)

    def test_nouveau_joueur_inscrit_et_ajoute_au_tournoi(self):
        joueur = nouveau_joueur("900")
        inscriptions = self.accueil.inscrire_sur_place(joueur, ["Intermédiaires"])

        self.assertEqual(len(inscriptions), 1)
        self.assertIn(joueur, self.tournoi.recup_joueurs_par_tableau("Intermédiaires"))
        self.assertIs(self.tournoi.recup_joueur_licence("900"), joueur)
        self.assertEqual(joueur.montant_inscription, 8)

    def test_deux_tableaux_montant_16(self):
        jeune = nouveau_joueur("901", classement="D2", date_naissance="2014-03-01")
        self.accueil.inscrire_sur_place(jeune, ["Jeunes", "Intermédiaires"])

        self.assertEqual(jeune.montant_inscription, 16)
        self.assertEqual(self.accueil.tableaux_du_joueur(jeune),
                         [self.tournoi.recup_tableau("Jeunes"), self.tournoi.recup_tableau("Intermédiaires")])

    def test_tout_ou_rien_si_un_tableau_est_refuse(self):
        joueur = nouveau_joueur("902", classement="B4")
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(joueur, ["Confirmés", "Intermédiaires"])

        self.assertNotIn(joueur, self.tournoi.recup_joueurs_par_tableau("Confirmés"))
        self.assertNotIn(joueur, self.tournoi.recup_tous_les_joueurs())

    def test_licence_vide_refusee(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur(""), ["Intermédiaires"])

    def test_licence_deja_utilisee_refusee(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("1"), ["Confirmés"])

    def test_aucun_tableau_choisi(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("903"), [])

    def test_trois_tableaux_refuses(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("904"), ["Jeunes", "Débutants", "Intermédiaires"])

    def test_meme_tableau_deux_fois(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("905"), ["Intermédiaires", "intermediaires"])

    def test_tableau_cloture_refuse(self):
        self.tournoi.recup_tableau("Intermédiaires").cloturer_inscriptions(ORGANISATEUR)
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("906"), ["Intermédiaires"])

    def test_adulte_refuse_en_jeunes(self):
        joueur = nouveau_joueur("908")
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(joueur, ["Jeunes"])
        self.assertNotIn(joueur, self.tournoi.recup_tous_les_joueurs())

    def test_tableau_inconnu_refuse(self):
        with self.assertRaises(ValueError):
            self.accueil.inscrire_sur_place(nouveau_joueur("909"), ["Vétérans"])

    def test_sans_connexion_refuse(self):
        self.tournoi.definir_utilisateur(None)
        with self.assertRaises(PermissionRefuseeError):
            self.accueil.inscrire_sur_place(nouveau_joueur("907"), ["Intermédiaires"])


class TestPresenceEtCloture(unittest.TestCase):

    def setUp(self):
        self.tournoi = creer_tournoi([creer_joueur(str(i), classement="C" + str(i)) for i in range(6)])
        self.accueil = GestionAccueil(self.tournoi)

    def test_absent_puis_present(self):
        self.assertFalse(self.accueil.changer_presence("1").present)
        self.assertTrue(self.accueil.changer_presence("1").present)

    def test_absent_pas_place_dans_les_poules(self):
        tournoi = creer_tournoi([creer_joueur(str(i), classement="C" + str(i % 6)) for i in range(7)])
        GestionAccueil(tournoi).changer_presence("1")
        tournoi.generer_poules(3, nom_tableau="Intermédiaires")

        places = [j.numero_de_licence for p in tournoi.recup_tableau("Intermédiaires").poules for j in p.joueurs]
        self.assertEqual(len(places), 6)
        self.assertNotIn("1", places)

    def test_presence_licence_inconnue(self):
        with self.assertRaises(JoueurIntrouvable):
            self.accueil.changer_presence("999")

    def test_cloturer_puis_rouvrir(self):
        self.assertTrue(self.accueil.changer_cloture("Débutants"))
        self.assertTrue(self.tournoi.recup_tableau("Débutants").inscriptions_closes)
        self.assertFalse(self.accueil.changer_cloture("Débutants"))

    def test_comite_ne_peut_pas_cloturer(self):
        self.tournoi.definir_utilisateur(COMITE)
        with self.assertRaises(PermissionRefuseeError):
            self.accueil.changer_cloture("Débutants")

    def test_rouvrir_reserve_a_l_organisateur(self):
        with self.assertRaises(PermissionRefuseeError):
            Tournoi().recup_tableau("Débutants").rouvrir_inscriptions(COMITE)


class TestReimportEtTables(unittest.TestCase):

    def setUp(self):
        self.anciens = [creer_joueur(str(i), classement="C" + str(i)) for i in range(6)]
        self.tournoi = creer_tournoi(self.anciens)
        self.accueil = GestionAccueil(self.tournoi)
        self.tournoi.generer_poules(3, nom_tableau="Intermédiaires")
        self.match = self.tournoi.recup_tableau("Intermédiaires").poules[0].matchs[0]

    def test_reimport_ajoute_seulement_les_nouveaux(self):
        self.match.definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        excel = {j.numero_de_licence: creer_joueur(j.numero_de_licence, classement=j.classement, paye=False)
                 for j in self.anciens}
        nouveau = creer_joueur("99", classement="B2", tableau="Confirmés")
        excel["99"] = nouveau

        self.assertEqual(self.accueil.ajouter_nouveaux_joueurs(excel), [nouveau])
        self.assertEqual(self.tournoi.recup_joueur_licence("0").statut_financier, "Payé")
        self.assertEqual(len(self.tournoi.recup_tableau("Intermédiaires").poules), 2)
        self.assertTrue(self.match.est_termine)
        self.assertIn(nouveau, self.tournoi.recup_joueurs_par_tableau("Confirmés"))

    def test_reimport_signale_un_tableau_cloture(self):
        self.tournoi.recup_tableau("Confirmés").cloturer_inscriptions(ORGANISATEUR)
        self.accueil.ajouter_nouveaux_joueurs({"99": creer_joueur("99", classement="B2", tableau="Confirmés")})

        self.assertEqual(len(self.tournoi.erreurs_import), 1)
        self.assertIn("clôturées", self.tournoi.erreurs_import[0])

    def test_reimport_reserve_a_l_organisateur(self):
        self.tournoi.definir_utilisateur(COMITE)
        with self.assertRaises(PermissionRefuseeError):
            self.accueil.ajouter_nouveaux_joueurs({})

    def test_recommencer_libere_toutes_les_tables(self):
        self.tournoi.gestion_tables.attribuer_match(3, self.match, ORGANISATEUR)
        self.accueil.recommencer({j.numero_de_licence: j for j in self.anciens})

        self.assertTrue(self.tournoi.gestion_tables.table_est_libre(3))
        self.assertEqual(len(self.tournoi.recup_tableau("Intermédiaires").poules), 0)

    def test_match_termine_libere_sa_table(self):
        self.tournoi.gestion_tables.attribuer_match(2, self.match, ORGANISATEUR)
        self.match.definir_score(SETS_J1_GAGNE, ORGANISATEUR)

        self.assertEqual(self.accueil.liberer_table(self.match), 2)
        self.assertTrue(self.tournoi.gestion_tables.table_est_libre(2))

    def test_match_pas_fini_garde_sa_table(self):
        self.tournoi.gestion_tables.attribuer_match(2, self.match, ORGANISATEUR)

        self.assertIsNone(self.accueil.liberer_table(self.match))
        self.assertFalse(self.tournoi.gestion_tables.table_est_libre(2))

    def test_match_sans_table(self):
        self.assertIsNone(self.accueil.liberer_table(Match(creer_joueur("a"), creer_joueur("b"), "P")))


class TestImportJeuneDeQuinzeAns(unittest.TestCase):

    def test_un_jeune_trop_age_ne_bloque_plus_l_import(self):
        trop_age = creer_joueur("1", classement="D2", tableau="Jeunes", date_naissance="2005-01-01")
        jeune = creer_joueur("2", classement="D2", tableau="Jeunes", date_naissance="2014-01-01")
        tournoi = creer_tournoi([trop_age, jeune])

        self.assertEqual(tournoi.recup_joueurs_par_tableau("Jeunes"), [jeune])
        self.assertEqual(len(tournoi.erreurs_import), 1)


class TestFeuillesDeMatch(unittest.TestCase):

    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier.name, "feuilles.xlsx")

    def tearDown(self):
        self.dossier.cleanup()

    def _lignes(self):
        classeur = load_workbook(self.chemin)
        lignes = [list(ligne) for ligne in classeur.active.iter_rows(values_only=True)]
        classeur.close()
        return lignes

    def test_une_ligne_par_match_avec_les_clubs(self):
        match = Match(creer_joueur("111", "Dupont", "Jean"), creer_joueur("222", "Martin", "Alice"), "Poule 1")
        GestionExcel.generer_feuilles_match([match], self.chemin)

        entete, ligne = self._lignes()
        self.assertEqual(entete[0], "ID Match")
        self.assertEqual(ligne[3], "Jean Dupont (Club 111)")
        self.assertEqual(ligne[4], "Alice Martin (Club 222)")

    def test_liste_vide_donne_seulement_l_entete(self):
        GestionExcel.generer_feuilles_match([], self.chemin)
        self.assertEqual(len(self._lignes()), 1)



class TestFeuillesNumerotees(unittest.TestCase):

    def setUp(self):
        joueurs = [creer_joueur(i, nom=f"Nom{i}", classement=f"C{i}") for i in range(6)]
        self.tournoi = creer_tournoi(joueurs)
        self.tournoi.generer_poules(3, nom_tableau="Intermédiaires")
        self.tableau = self.tournoi.recup_tableau("Intermédiaires")
        self.accueil = GestionAccueil(self.tournoi)
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier.name, "feuilles.xlsx")

    def tearDown(self):
        self.dossier.cleanup()

    def test_poule_numero_et_table_de_chaque_match(self):
        match = self.tableau.poules[1].matchs[2]
        self.tournoi.gestion_tables.attribuer_match(5, match, ORGANISATEUR)

        feuilles = self.accueil.feuilles_de_match(self.tableau)

        self.assertEqual(len(feuilles), 6)
        self.assertEqual((feuilles[0]["groupe"], feuilles[0]["numero"], feuilles[0]["table"]), ("Poule 1", 1, None))
        self.assertEqual((feuilles[5]["groupe"], feuilles[5]["numero"], feuilles[5]["table"]), ("Poule 2", 3, 5))
        self.assertIs(feuilles[5]["match"], match)

    def test_match_joue_pas_imprime_mais_numeros_gardes(self):
        self.tableau.poules[0].matchs[0].definir_score(SETS_J1_GAGNE, ORGANISATEUR)

        feuilles = self.accueil.feuilles_de_match(self.tableau)

        self.assertEqual(len(feuilles), 5)
        self.assertEqual(feuilles[0]["numero"], 2)

    def test_phase_finale_imprimee_a_part(self):
        self.assertEqual(self.accueil.feuilles_de_match(self.tableau, phase_finale=True), [])
        for poule in self.tableau.poules:
            for match in poule.matchs:
                match.definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        self.tournoi.generer_phase_finale("Intermédiaires")

        feuilles = self.accueil.feuilles_de_match(self.tableau, phase_finale=True)

        self.assertEqual(len(feuilles), 2)
        self.assertEqual((feuilles[1]["groupe"], feuilles[1]["numero"]), ("Demi-finale", 2))
        self.assertEqual(self.accueil.feuilles_de_match(self.tableau), [])

    def test_fichier_indique_poule_numero_et_table(self):
        self.tournoi.gestion_tables.attribuer_match(5, self.tableau.poules[0].matchs[0], ORGANISATEUR)
        GestionExcel.generer_feuilles_imprimables(self.accueil.feuilles_de_match(self.tableau), self.chemin)

        classeur = load_workbook(self.chemin)
        textes = [cellule for ligne in classeur.active.iter_rows(values_only=True) for cellule in ligne if cellule]
        classeur.close()
        self.assertEqual(textes.count("FEUILLE DE MATCH"), 6)
        self.assertIn("Poule 1 - Match n°1", textes)
        self.assertIn("Poule 2 - Match n°3", textes)
        self.assertIn("Table : 5", textes)
        self.assertIn("Tableau : Intermédiaires", textes)



class TestTrierParPresence(unittest.TestCase):

    def setUp(self):
        self.alice = creer_joueur("1", nom="Alice")
        self.bruno = creer_joueur("2", nom="Bruno")
        self.chloe = creer_joueur("3", nom="Chloé")
        self.chloe.declarer_absent(ORGANISATEUR)
        self.joueurs = [self.alice, self.bruno, self.chloe]

    def test_tous_garde_la_liste(self):
        self.assertEqual(GestionAccueil.trier_par_presence(self.joueurs, "Tous"), [self.alice, self.bruno, self.chloe])

    def test_trois_choix_de_presence(self):
        self.assertEqual(GestionAccueil.FILTRES_PRESENCE, ("Tous", "Absents seulement", "Présents seulement"))

    def test_absents_seulement(self):
        resultat = GestionAccueil.trier_par_presence(self.joueurs, "Absents seulement")
        self.assertEqual(resultat, [self.chloe])
        self.assertEqual(self.joueurs, [self.alice, self.bruno, self.chloe])

    def test_presents_seulement(self):
        self.assertEqual(GestionAccueil.trier_par_presence(self.joueurs, "Présents seulement"), [self.alice, self.bruno])

    def test_filtre_inconnu_refuse(self):
        with self.assertRaises(ValueError):
            GestionAccueil.trier_par_presence(self.joueurs, "Payés")


if __name__ == "__main__":
    unittest.main()
