import unittest
from libs.joueur import Joueur
from libs.poule import Poule


class TestDeterminerVainqueur(unittest.TestCase):

    def setUp(self):
        #Valeurs de tests pour une poule de 3 joueurs (et donc 3 matchs).
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Simple")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.poule = Poule("Poule 1", [self.j1, self.j2, self.j3])

    def test_vainqueur_unique_annonce_gagnant(self):
        #J1 a 2 victoires, J2 en une, J3 aucune
        self.poule.matchs[0].definir_score(3, 1) #J1 vs J2,
        self.poule.matchs[1].definir_score(3, 0) #J1 vs J3
        self.poule.matchs[2].definir_score(3, 2) # J2 vs J3

        resultat = self.poule.determiner_vainqueur()

        # On est censé obtenir cet affichage en console
        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 2 victoire(s)\n"
            "Alice Martin a 1 victoire(s)\n"
            "Luc Bernard a 0 victoire(s)\n"
            "Le vainqueur de la Poule 1 est : Jean Dupont\n"
        )
        self.assertEqual(resultat, attendu)

    def test_egalite_victoires_annonce_partage(self):
        # Et si chacun était à égalité en terme de nombre de victoires
        self.poule.matchs[0].definir_score(3, 0)  # J1 bat J2
        self.poule.matchs[1].definir_score(1, 3)  # J3 bat J1
        self.poule.matchs[2].definir_score(3, 2)  # J2 bat J3

        resultat = self.poule.determiner_vainqueur()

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
        # Et si les scores étiaient restés à None

        resultat = self.poule.determiner_vainqueur()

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
        # Et si pas tous les matchs étaient joués
        self.poule.matchs[0].definir_score(0, 3)

        resultat = self.poule.determiner_vainqueur()

        self.assertIn("Alice Martin a 1 victoire(s)", resultat)
        self.assertIn("Le vainqueur de la Poule 1 est : Alice Martin", resultat)


if __name__ == "__main__":
    unittest.main()
