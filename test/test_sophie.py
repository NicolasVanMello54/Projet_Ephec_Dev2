
import unittest

from libs.match import Set, Match
from libs.gestion_tables import GestionTables
from libs.poule import Poule
from libs.joueur import Joueur
from libs.security.utilisateur import Utilisateur
from libs.exceptions import PermissionRefuseeError
from libs.gestion_appels import GestionAppels
from datetime import datetime, timedelta


organisateur = Utilisateur("test_organisateur", "organisateur")
comite = Utilisateur("test_comite", "comite")


def creer_joueur(nom, prenom, licence, statut="Payé"):
    return Joueur(
        nom,
        prenom,
        licence,
        "Club test",
        "D0",
        "2000-05-10",
        "Adulte",
        statut_financier=statut
    )


def creer_faux_joueur(nom):
    return type("Joueur", (), {"nom_complet": nom})()


class TestSet(unittest.TestCase):

    def test_set_valide_11_8(self):
        set_test = Set(11, 8)
        self.assertEqual(set_test.point1, 11)
        self.assertEqual(set_test.point2, 8)

    def test_set_valide_11_9(self):
        set_test = Set(11, 9)
        self.assertEqual(set_test.gagnant_set(), 1)

    def test_set_valide_12_10(self):
        set_test = Set(12, 10)
        self.assertEqual(set_test.gagnant_set(), 1)

    def test_set_valide_10_12(self):
        set_test = Set(10, 12)
        self.assertEqual(set_test.gagnant_set(), 2)

    def test_set_invalide_11_10(self):
        with self.assertRaises(ValueError):
            Set(11, 10)

    def test_set_invalide_10_8(self):
        with self.assertRaises(ValueError):
            Set(10, 8)

    def test_set_invalide_score_negatif(self):
        with self.assertRaises(ValueError):
            Set(-1, 11)

    def test_set_invalide_egalite(self):
        with self.assertRaises(ValueError):
            Set(11, 11)


class TestMatch(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_faux_joueur("Amina")
        self.joueur2 = creer_faux_joueur("Sarah")
        self.match = Match(self.joueur1, self.joueur2, "Poule A")

    def test_match_commence_sans_set(self):
        self.assertEqual(len(self.match.sets), 0)
        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 0)
        self.assertFalse(self.match.est_termine)

    def test_match_termine_apres_trois_sets_gagnes(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        self.assertTrue(self.match.est_termine)
        self.assertEqual(self.match.score1, 3)
        self.assertEqual(self.match.score2, 0)
        self.assertEqual(self.match.get_vainqueur(), self.joueur1)

    def test_impossible_ajouter_set_apres_fin_match(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        with self.assertRaises(ValueError):
            self.match.ajouter_set(11, 7, comite)

    def test_forfait_joueur1(self):
        self.match.enregistrer_forfait(self.joueur1, organisateur)

        self.assertTrue(self.match.est_termine)
        self.assertTrue(self.match.est_forfait)
        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 3)
        self.assertEqual(self.match.get_vainqueur(), self.joueur2)
        self.assertEqual(len(self.match.sets), 3)
        self.assertEqual(
            self.match.scores_sets,
            [(0, 11), (0, 11), (0, 11)]
        )

    def test_forfait_joueur2(self):
        self.match.enregistrer_forfait(self.joueur2, organisateur)

        self.assertTrue(self.match.est_termine)
        self.assertTrue(self.match.est_forfait)
        self.assertEqual(self.match.score1, 3)
        self.assertEqual(self.match.score2, 0)
        self.assertEqual(self.match.get_vainqueur(), self.joueur1)
        self.assertEqual(len(self.match.sets), 3)
        self.assertEqual(
            self.match.scores_sets,
            [(11, 0), (11, 0), (11, 0)]
        )

    def test_forfait_joueur_absent_du_match(self):
        joueur3 = creer_faux_joueur("Nadia")

        with self.assertRaises(ValueError):
            self.match.enregistrer_forfait(joueur3, organisateur)

    def test_forfait_impossible_si_match_termine(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        with self.assertRaises(ValueError):
            self.match.enregistrer_forfait(self.joueur2, organisateur)

    def test_organisateur_peut_modifier_match_termine(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        self.match.definir_score(
            [(8, 11), (8, 11), (8, 11)],
            organisateur
        )

        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 3)

    def test_comite_ne_peut_pas_modifier_match_termine(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        with self.assertRaises(PermissionRefuseeError):
            self.match.definir_score(
                [(8, 11), (8, 11), (8, 11)],
                comite
            )


class TestGestionTables(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_joueur("Martin", "Amina", "111")
        self.joueur2 = creer_joueur("Dupont", "Sarah", "222")
        self.match = Match(self.joueur1, self.joueur2, "Poule A")
        self.gestion = GestionTables([1, 2])

    def test_table_libre_au_depart(self):
        self.assertTrue(self.gestion.table_est_libre(1))

    def test_attribuer_match_a_une_table(self):
        self.gestion.attribuer_match(1, self.match, comite)
        self.assertFalse(self.gestion.table_est_libre(1))

    def test_impossible_attribuer_deux_matchs_meme_table(self):
        joueur3 = creer_joueur("Diallo", "Mariam", "333")
        joueur4 = creer_joueur("Petit", "Fatou", "444")
        match2 = Match(joueur3, joueur4, "Poule B")

        self.gestion.attribuer_match(1, self.match, comite)

        with self.assertRaises(ValueError):
            self.gestion.attribuer_match(1, match2, comite)

    def test_impossible_liberer_table_avant_fin_match(self):
        self.gestion.attribuer_match(1, self.match, comite)

        with self.assertRaises(ValueError):
            self.gestion.liberer_table(1, comite)

    def test_liberer_table_apres_match_termine(self):
        self.gestion.attribuer_match(1, self.match, comite)

        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        self.gestion.liberer_table(1, comite)

        self.assertTrue(self.gestion.table_est_libre(1))


class TestPoule(unittest.TestCase):

    def setUp(self):
        self.alice = creer_joueur("Martin", "Alice", "111")
        self.bob = creer_joueur("Dupont", "Bob", "222")
        self.clara = creer_joueur("Durand", "Clara", "333")
        self.david = creer_joueur("Petit", "David", "444")

    def test_calculer_statistiques(self):
        poule = Poule("Poule A", [self.alice, self.bob])

        match = poule.matchs[0]
        match.ajouter_set(11, 8, comite)
        match.ajouter_set(9, 11, comite)
        match.ajouter_set(11, 7, comite)
        match.ajouter_set(11, 9, comite)

        statistiques = poule.calculer_statistiques(
            [self.alice, self.bob]
        )

        self.assertEqual(statistiques["111"]["sets_gagnes"], 3)
        self.assertEqual(statistiques["111"]["sets_perdus"], 1)
        self.assertEqual(statistiques["111"]["points_gagnes"], 42)
        self.assertEqual(statistiques["111"]["points_perdus"], 35)

    def test_calculer_rapport_sets(self):
        statistiques = {
            "111": {"sets_gagnes": 6, "sets_perdus": 3},
            "222": {"sets_gagnes": 4, "sets_perdus": 4},
            "333": {"sets_gagnes": 3, "sets_perdus": 6}
        }

        poule = Poule("Poule A", [])
        rapports = poule.calculer_rapport_sets(statistiques)

        self.assertEqual(rapports["111"], 2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.5)

    def test_calculer_rapport_points(self):
        statistiques = {
            "111": {"points_gagnes": 120, "points_perdus": 100},
            "222": {"points_gagnes": 100, "points_perdus": 100},
            "333": {"points_gagnes": 80, "points_perdus": 100}
        }

        poule = Poule("Poule A", [])
        rapports = poule.calculer_rapport_points(statistiques)

        self.assertEqual(rapports["111"], 1.2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.8)

    def test_departage_confrontation_directe(self):
        poule = Poule(
            "Poule A",
            [self.alice, self.bob, self.clara, self.david]
        )

        # Match 0 : Alice bat Bob
        poule.matchs[0].ajouter_set(11, 5, comite)
        poule.matchs[0].ajouter_set(11, 6, comite)
        poule.matchs[0].ajouter_set(11, 7, comite)

        # Match 1 : Alice bat Clara
        poule.matchs[1].ajouter_set(11, 5, comite)
        poule.matchs[1].ajouter_set(11, 6, comite)
        poule.matchs[1].ajouter_set(11, 7, comite)

        # Match 2 : David bat Alice
        poule.matchs[2].ajouter_set(5, 11, comite)
        poule.matchs[2].ajouter_set(5, 11, comite)
        poule.matchs[2].ajouter_set(5, 11, comite)

        # Match 3 : Bob bat Clara
        poule.matchs[3].ajouter_set(11, 5, comite)
        poule.matchs[3].ajouter_set(11, 6, comite)
        poule.matchs[3].ajouter_set(11, 7, comite)

        # Match 4 : Bob bat David
        poule.matchs[4].ajouter_set(11, 5, comite)
        poule.matchs[4].ajouter_set(11, 6, comite)
        poule.matchs[4].ajouter_set(11, 7, comite)

        # Match 5 : Clara bat David
        poule.matchs[5].ajouter_set(11, 5, comite)
        poule.matchs[5].ajouter_set(11, 6, comite)
        poule.matchs[5].ajouter_set(11, 7, comite)

        classement, _, _ = poule.recup_classement()

        # Alice et Bob ont 2 victoires chacun.
        # Alice a remporté leur confrontation directe.
        self.assertEqual(classement[0], self.alice)
        self.assertEqual(classement[1], self.bob)

    def test_departage_trois_joueurs_par_ratio_sets(self):
        poule = Poule(
            "Poule A",
            [self.alice, self.bob, self.clara]
        )

        # Alice bat Bob : 3-0
        poule.matchs[0].ajouter_set(11, 5, comite)
        poule.matchs[0].ajouter_set(11, 6, comite)
        poule.matchs[0].ajouter_set(11, 7, comite)

        # Clara bat Alice : 3-2
        poule.matchs[1].ajouter_set(5, 11, comite)
        poule.matchs[1].ajouter_set(11, 8, comite)
        poule.matchs[1].ajouter_set(8, 11, comite)
        poule.matchs[1].ajouter_set(11, 9, comite)
        poule.matchs[1].ajouter_set(8, 11, comite)

        # Bob bat Clara : 3-1
        poule.matchs[2].ajouter_set(11, 5, comite)
        poule.matchs[2].ajouter_set(11, 7, comite)
        poule.matchs[2].ajouter_set(8, 11, comite)
        poule.matchs[2].ajouter_set(11, 9, comite)

        classement, _, _ = poule.recup_classement()

        self.assertEqual(classement[0], self.alice)

    def test_departage_trois_joueurs_par_ratio_points(self):
        poule = Poule("Poule test", [self.alice, self.bob, self.clara])

        # Alice bat Bob : 3 sets à 0
        for _ in range(3):
            poule.matchs[0].ajouter_set(11, 0, comite)

        # Clara bat Alice : 3 sets à 0
        for _ in range(3):
            poule.matchs[1].ajouter_set(1, 11, comite)

        # Bob bat Clara : 3 sets à 0
        for _ in range(3):
            poule.matchs[2].ajouter_set(11, 9, comite)

        classement, victoires, notes = poule.recup_classement()

        self.assertEqual(classement[:3], [self.clara, self.alice, self.bob])

    def test_tirage_manuel_egalite_parfaite(self):
        poule = Poule("Poule test", [self.alice, self.bob, self.clara])

        # Alice bat Bob : 3-0
        for _ in range(3):
            poule.matchs[0].ajouter_set(11, 5, comite)

        # Clara bat Alice : 3-0
        for _ in range(3):
            poule.matchs[1].ajouter_set(5, 11, comite)

        # Bob bat Clara : 3-0
        for _ in range(3):
            poule.matchs[2].ajouter_set(11, 5, comite)

        # Ordre choisi lors du tirage manuel : Clara, Alice, Bob
        tirages = {
            ("111", "222", "333"): ["333", "111", "222"]
        }

        classement, _, notes = poule.recup_classement(
            tirages_manuels=tirages,
            utilisateur=organisateur
        )

        self.assertEqual(classement[:3], [self.clara, self.alice, self.bob])
        self.assertEqual(notes, [])

    def test_tirage_manuel_refuse_au_comite(self):
        poule = Poule("Poule test", [self.alice, self.bob, self.clara])

        tirages = {
            ("111", "222", "333"): ["333", "111", "222"]
        }

        with self.assertRaises(PermissionRefuseeError):
            poule.recup_classement(
                tirages_manuels=tirages,
                utilisateur=comite
            )


class TestGestionAppels(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_joueur("Martin", "Amina", "111")
        self.joueur2 = creer_joueur("Dupont", "Sarah", "222")
        self.match = Match(self.joueur1, self.joueur2, "Poule A")

        self.gestion = GestionAppels()
        self.date_test = datetime(2026, 12, 29, 15, 0, 0)

    def test_premier_appel_enregistre(self):
        self.gestion.enregistrer_premier_appel(self.match, organisateur)

        self.assertIn(self.match.identifiant, self.gestion.appels)
        self.assertIsNone(
            self.gestion.appels[self.match.identifiant]["deuxieme_appel"]
        )

    def test_deuxieme_appel_enregistre(self):
        self.gestion.enregistrer_premier_appel(self.match, organisateur)
        self.gestion.enregistrer_deuxieme_appel(self.match, organisateur)

        self.assertIsNotNone(
            self.gestion.appels[self.match.identifiant]["deuxieme_appel"]
        )

    def test_deuxieme_appel_impossible_sans_premier(self):
        with self.assertRaises(ValueError):
            self.gestion.enregistrer_deuxieme_appel(
                self.match, organisateur
            )

    def test_forfait_impossible_avant_cinq_minutes(self):
        self.gestion.enregistrer_premier_appel(self.match, organisateur)
        self.gestion.enregistrer_deuxieme_appel(self.match, organisateur)

        self.assertFalse(
            self.gestion.peut_declarer_forfait(
                self.match,
                datetime.now() + timedelta(minutes=4)
            )
        )

    def test_forfait_possible_apres_cinq_minutes(self):
        self.gestion.enregistrer_premier_appel(self.match, organisateur)
        self.gestion.enregistrer_deuxieme_appel(self.match, organisateur)

        self.assertTrue(
            self.gestion.peut_declarer_forfait(
                self.match,
                datetime.now() + timedelta(minutes=5)
            )
        )

    def test_comite_ne_peut_pas_enregistrer_un_appel(self):
        with self.assertRaises(PermissionRefuseeError):
            self.gestion.enregistrer_premier_appel(self.match, comite)


    def test_declarer_forfait_enregistre_score_3_0(self):
        self.gestion.enregistrer_premier_appel(self.match, organisateur)
        self.gestion.enregistrer_deuxieme_appel(self.match, organisateur)

        date_apres_delai = (
            datetime.now() + timedelta(minutes=5, seconds=1)
        )

        self.gestion.declarer_forfait(
            self.match,
            self.joueur1,
            organisateur,
            maintenant=date_apres_delai
        )

        self.assertTrue(self.match.est_termine)
        self.assertTrue(self.match.est_forfait)
        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 3)
        self.assertEqual(
            self.match.scores_sets,
            [(0, 11), (0, 11), (0, 11)]
        )

    def test_forfait_impossible_si_match_deja_termine(self):
        self.match.ajouter_set(11, 8, comite)
        self.match.ajouter_set(11, 6, comite)
        self.match.ajouter_set(11, 9, comite)

        with self.assertRaises(ValueError):
            self.gestion.declarer_forfait(
                self.match,
                self.joueur1,
                organisateur
            )





if __name__ == "__main__":
    unittest.main()
