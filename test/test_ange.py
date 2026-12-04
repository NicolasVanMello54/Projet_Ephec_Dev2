import unittest
from unittest.mock import patch
from libs.joueur import Joueur
from libs.tournoi import Tournoi


# classe de tests pour la fonction generer_poules
class TestGenererPoules(unittest.TestCase):

    def setUp(self):
        self.tournoi = Tournoi()
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Double")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.j4 = Joueur("Petit", "Emma", "456789", "Club C", "C0", "2001-07-03", "Mixte")
        self.j5 = Joueur("Durand", "Hugo", "567890", "Club B", "B2", "1999-09-25", "Simple")
        self.j6 = Joueur("Leroy", "Clara", "678901", "Club C", "D2", "2003-03-12", "Simple")

        self.tournoi.ajouter_joueurs({
            "123456": self.j1,
            "234567": self.j2,
            "345678": self.j3,
            "456789": self.j4,
            "567890": self.j5,
            "678901": self.j6,
        })

    def test_taille_poule_invalide_leve_value_error(self):
        for mauvaise_taille in [0, 1, -2, 3.5, "4", None]:
            with self.subTest(taille_poule=mauvaise_taille):
                with self.assertRaises(ValueError):
                    self.tournoi.generer_poules(taille_poule=mauvaise_taille)
                    
    def test_tournoi_vide_leve_value_error(self):
        tournoi_vide = Tournoi()


        with self.assertRaises(ValueError):
            tournoi_vide.generer_poules(taille_poule=4)



if __name__ == "__main__":
    unittest.main()
