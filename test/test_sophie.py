
import unittest

from libs.match import Set, Match
from libs.gestion_tables import GestionTables
from libs.poule import Poule
from libs.joueur import Joueur

class TestSet(unittest.TestCase):

    # Tests des scores valides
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

    # Tests des scores invalides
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

    def test_match_commence_sans_set(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        self.assertEqual(len(match.sets), 0)
        self.assertEqual(match.score1, 0)
        self.assertEqual(match.score2, 0)
        self.assertFalse(match.est_termine)

    def test_match_termine_apres_trois_sets_gagnes(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        match.ajouter_set(11, 8)
        match.ajouter_set(11, 6)
        match.ajouter_set(11, 9)

        self.assertTrue(match.est_termine)
        self.assertEqual(match.score1, 3)
        self.assertEqual(match.score2, 0)
        self.assertEqual(match.get_vainqueur(), joueur1)

    def test_impossible_ajouter_set_apres_fin_match(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        match.ajouter_set(11, 8)
        match.ajouter_set(11, 6)
        match.ajouter_set(11, 9)

        with self.assertRaises(ValueError):
            match.ajouter_set(11, 7)

    def test_forfait_joueur1(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        match.enregistrer_forfait(joueur1)

        self.assertTrue(match.est_termine)
        self.assertEqual(match.score1, 0)
        self.assertEqual(match.score2, 3)
        self.assertEqual(match.get_vainqueur(), joueur2)
        self.assertEqual(len(match.sets), 3)
        self.assertEqual(
            [(s.point1, s.point2) for s in match.sets],
            [(0, 11), (0, 11), (0, 11)]
        )

    def test_forfait_joueur2(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        match.enregistrer_forfait(joueur2)

        self.assertTrue(match.est_termine)
        self.assertEqual(match.score1, 3)
        self.assertEqual(match.score2, 0)
        self.assertEqual(match.get_vainqueur(), joueur1)
        self.assertEqual(len(match.sets), 3)
        self.assertEqual(
            [(s.point1, s.point2) for s in match.sets],
            [(11, 0), (11, 0), (11, 0)]
        )

    def test_forfait_joueur_absent_du_match(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()
        joueur3 = type("Joueur", (), {"nom_complet": "Nadia"})()

        match = Match(joueur1, joueur2, "Poule A")

        with self.assertRaises(ValueError):
            match.enregistrer_forfait(joueur3)

    def test_forfait_impossible_si_match_termine(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")

        match.ajouter_set(11, 8)
        match.ajouter_set(11, 6)
        match.ajouter_set(11, 9)

        with self.assertRaises(ValueError):
            match.enregistrer_forfait(joueur2)


class TestGestionTables(unittest.TestCase):

    def test_table_libre_au_depart(self):
        gestion = GestionTables([1, 2])

        self.assertTrue(gestion.table_est_libre(1))

    def test_attribuer_match_a_une_table(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")
        gestion = GestionTables([1, 2])

        gestion.attribuer_match(1, match)

        self.assertFalse(gestion.table_est_libre(1))

    def test_impossible_attribuer_deux_matchs_meme_table(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()
        joueur3 = type("Joueur", (), {"nom_complet": "Mariam"})()
        joueur4 = type("Joueur", (), {"nom_complet": "Fatou"})()

        match1 = Match(joueur1, joueur2, "Poule A")
        match2 = Match(joueur3, joueur4, "Poule B")

        gestion = GestionTables([1, 2])
        gestion.attribuer_match(1, match1)

        with self.assertRaises(ValueError):
            gestion.attribuer_match(1, match2)

    def test_impossible_liberer_table_avant_fin_match(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")
        gestion = GestionTables([1])

        gestion.attribuer_match(1, match)

        with self.assertRaises(ValueError):
            gestion.liberer_table(1)

    def test_liberer_table_apres_match_termine(self):
        joueur1 = type("Joueur", (), {"nom_complet": "Amina"})()
        joueur2 = type("Joueur", (), {"nom_complet": "Sarah"})()

        match = Match(joueur1, joueur2, "Poule A")
        gestion = GestionTables([1])

        gestion.attribuer_match(1, match)

        match.ajouter_set(11, 8)
        match.ajouter_set(11, 6)
        match.ajouter_set(11, 9)

        gestion.liberer_table(1)

        self.assertTrue(gestion.table_est_libre(1))
class TestPoule(unittest.TestCase):

    def test_calculer_statistiques(self):
        alice = Joueur(
            "Martin", "Alice", "111", "Club A",
            "D0", "2000-05-10", "Adulte"
        )
        bob = Joueur(
            "Dupont", "Bob", "222", "Club B",
            "D0", "2000-06-10", "Adulte"
        )

        poule = Poule("Poule A", [alice, bob])

        match = poule.matchs[0]
        match.ajouter_set(11, 8)
        match.ajouter_set(9, 11)
        match.ajouter_set(11, 7)
        match.ajouter_set(11, 9)

        statistiques = poule.calculer_statistiques([alice, bob])

        assert statistiques["111"]["sets_gagnes"] == 3
        assert statistiques["111"]["sets_perdus"] == 1
        assert statistiques["111"]["points_gagnes"] == 42
        assert statistiques["111"]["points_perdus"] == 35

    def test_calculer_rapport_sets(self):
        statistiques = {
            "111": {
                "sets_gagnes": 6,
                "sets_perdus": 3
            },
            "222": {
                "sets_gagnes": 4,
                "sets_perdus": 4
            },
            "333": {
                "sets_gagnes": 3,
                "sets_perdus": 6
            }
        }

        poule = Poule("Poule A", [])

        rapports = poule.calculer_rapport_sets(statistiques)

        self.assertEqual(rapports["111"], 2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.5)

    def test_calculer_rapport_points(self):
        statistiques = {
            "111": {
                "points_gagnes": 120,
                "points_perdus": 100
            },
            "222": {
                "points_gagnes": 100,
                "points_perdus": 100
            },
            "333": {
                "points_gagnes": 80,
                "points_perdus": 100
            }
        }

        poule = Poule("Poule A", [])

        rapports = poule.calculer_rapport_points(statistiques)

        self.assertEqual(rapports["111"], 1.2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.8)

    def test_departage_confrontation_directe(self):
        alice = Joueur(
            "Martin", "Alice", "111", "Club A",
            "D0", "2000-05-10", "Adulte"
        )
        bob = Joueur(
            "Dupont", "Bob", "222", "Club B",
            "D0", "2000-06-10", "Adulte"
        )
        clara = Joueur(
            "Durand", "Clara", "333", "Club C",
            "D0", "2000-07-10", "Adulte"
        )
        david = Joueur(
            "Petit", "David", "444", "Club D",
            "D0", "2000-08-10", "Adulte"
        )

        poule = Poule("Poule A", [alice, bob, clara, david])

        # Match 0 : Alice bat Bob
        poule.matchs[0].ajouter_set(11, 5)
        poule.matchs[0].ajouter_set(11, 6)
        poule.matchs[0].ajouter_set(11, 7)

        # Match 1 : Alice bat Clara
        poule.matchs[1].ajouter_set(11, 5)
        poule.matchs[1].ajouter_set(11, 6)
        poule.matchs[1].ajouter_set(11, 7)

        # Match 2 : David bat Alice
        poule.matchs[2].ajouter_set(5, 11)
        poule.matchs[2].ajouter_set(5, 11)
        poule.matchs[2].ajouter_set(5, 11)

        # Match 3 : Bob bat Clara
        poule.matchs[3].ajouter_set(11, 5)
        poule.matchs[3].ajouter_set(11, 6)
        poule.matchs[3].ajouter_set(11, 7)

        # Match 4 : Bob bat David
        poule.matchs[4].ajouter_set(11, 5)
        poule.matchs[4].ajouter_set(11, 6)
        poule.matchs[4].ajouter_set(11, 7)

        # Match 5 : Clara bat David
        poule.matchs[5].ajouter_set(11, 5)
        poule.matchs[5].ajouter_set(11, 6)
        poule.matchs[5].ajouter_set(11, 7)

        resultat = poule.determiner_vainqueur()

        self.assertIn("Après confrontation directe, Alice Martin est devant.", resultat)


if __name__ == "__main__":
    unittest.main()
