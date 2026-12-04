import unittest
from libs.joueur import Joueur
from libs.poule import Poule


class TestDeterminerVainqueur(unittest.TestCase):

    def setUp(self):
        """Arrange : Prépare une poule de 3 joueurs (et donc 3 matchs) avant chaque test."""
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Simple")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.poule = Poule("Poule 1", [self.j1, self.j2, self.j3])

    def test_vainqueur_unique_annonce_gagnant(self):
        # Arrange : J1 gagne ses 2 matchs, J2 en gagne 1, J3 aucun
        # Matchs générés : [0] J1 vs J2, [1] J1 vs J3, [2] J2 vs J3
        self.poule.matchs[0].definir_score(3, 1)
        self.poule.matchs[1].definir_score(3, 0)
        self.poule.matchs[2].definir_score(3, 2)

        # Act
        resultat = self.poule.determiner_vainqueur()

        # Assert : On écrit la chaîne exacte attendue selon la spécification
        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 2 victoire(s)\n"
            "Alice Martin a 1 victoire(s)\n"
            "Luc Bernard a 0 victoire(s)\n"
            "Le vainqueur de la Poule 1 est : Jean Dupont\n"
        )
        self.assertEqual(resultat, attendu)

    def test_egalite_victoires_annonce_partage(self):
        # Arrange : Boucle de victoires (chacun 1 victoire)
        self.poule.matchs[0].definir_score(3, 0)  # J1 bat J2
        self.poule.matchs[1].definir_score(1, 3)  # J3 bat J1
        self.poule.matchs[2].definir_score(3, 2)  # J2 bat J3

        # Act
        resultat = self.poule.determiner_vainqueur()

        # Assert
        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 1 victoire(s)\n"
            "Alice Martin a 1 victoire(s)\n"
            "Luc Bernard a 1 victoire(s)\n"
            "Il y a un partage de première place dans la Poule 1 entre : "
            "Jean Dupont, Alice Martin, Luc Bernard. Il faudra faire un départage.\n"
        )
        self.assertEqual(resultat, attendu)

    def test_aucun_match_joue_annonce_partage(self):
        # Arrange : Aucun score défini (tous à None -> 0 victoire)

        # Act
        resultat = self.poule.determiner_vainqueur()

        # Assert
        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 0 victoire(s)\n"
            "Alice Martin a 0 victoire(s)\n"
            "Luc Bernard a 0 victoire(s)\n"
            "Il y a un partage de première place dans la Poule 1 entre : "
            "Jean Dupont, Alice Martin, Luc Bernard. Il faudra faire un départage.\n"
        )
        self.assertEqual(resultat, attendu)

    def test_matchs_partiellement_joues_vainqueur_unique(self):
        # Arrange : Seul le premier match est joué (Alice bat Jean)
        self.poule.matchs[0].definir_score(0, 3)

        # Act
        resultat = self.poule.determiner_vainqueur()

        # Assert
        self.assertIn("Alice Martin a 1 victoire(s)", resultat)
        self.assertIn("Le vainqueur de la Poule 1 est : Alice Martin", resultat)


if __name__ == "__main__":
    unittest.main()
