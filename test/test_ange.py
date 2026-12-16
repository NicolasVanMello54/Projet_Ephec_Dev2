import unittest
from unittest.mock import patch

from libs.exceptions import PermissionRefuseeError
from libs.tournoi import Tournoi
from test.outils import ORGANISATEUR, COMITE, creer_joueur, creer_tournoi


# classe de tests pour la génération des poules d'un tableau
class TestGenererPoules(unittest.TestCase):

    def setUp(self):
        # Données à utiliser pour les tests
        self.j1 = creer_joueur("123456", "Dupont", "Jean", classement="C6")
        self.j2 = creer_joueur("234567", "Martin", "Alice", classement="C2")
        self.j3 = creer_joueur("345678", "Bernard", "Luc", classement="D0")
        self.j4 = creer_joueur("456789", "Petit", "Emma", classement="C4")
        self.j5 = creer_joueur("567890", "Durand", "Hugo", classement="C0")
        self.j6 = creer_joueur("678901", "Leroy", "Clara", classement="D2")
        self.tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4, self.j5, self.j6])

    def test_taille_poule_invalide_leve_value_error(self):
        for mauvaise_taille in [0, 1, 2, 5, 10, -2, 3.5, "4", None]:
            with self.subTest(taille_poule=mauvaise_taille):
                with self.assertRaises(ValueError):
                    self.tournoi.generer_poules(taille_poule=mauvaise_taille)

    def test_tournoi_vide_leve_value_error(self):
        tournoi_vide = Tournoi(utilisateur=ORGANISATEUR)

        with self.assertRaises(ValueError):
            tournoi_vide.generer_poules(taille_poule=4)

    def test_comite_ne_peut_pas_generer_les_poules(self):
        self.tournoi.definir_utilisateur(COMITE)

        with self.assertRaises(PermissionRefuseeError):
            self.tournoi.generer_poules(taille_poule=3)

    @patch("libs.tableau.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_3_repartit_en_2_poules(self, mock_shuffle):
        # Serpentin : Poule 1, Poule 2, puis retour Poule 2, Poule 1, puis Poule 1, Poule 2
        poules = self.tournoi.generer_poules(taille_poule=3)

        mock_shuffle.assert_called_once()
        self.assertEqual([p.nom for p in poules],
                         ["Intermédiaires - Poule 1", "Intermédiaires - Poule 2"])
        self.assertEqual(poules[0].joueurs, [self.j5, self.j1, self.j3])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j4, self.j6])
        self.assertEqual(self.tournoi.poules, poules)

    @patch("libs.tableau.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_4_pas_de_poule_de_2(self, mock_shuffle):
        poules = self.tournoi.generer_poules(taille_poule=4)

        self.assertEqual([len(p.joueurs) for p in poules], [3, 3])
        self.assertEqual(poules[0].joueurs, [self.j5, self.j1, self.j3])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j4, self.j6])

    def test_le_plus_fort_est_en_tete_de_chaque_poule(self):
        poules = self.tournoi.generer_poules(taille_poule=3)

        self.assertEqual(poules[0].joueurs[0], self.j5)   # C0
        self.assertEqual(poules[1].joueurs[0], self.j2)   # C2

    def test_12_joueurs_taille_4_ou_3(self):
        joueurs = [creer_joueur(str(i), "Nom" + str(i), classement="C" + str(i)) for i in range(12)]
        tournoi = creer_tournoi(joueurs)

        self.assertEqual([len(p.joueurs) for p in tournoi.generer_poules(taille_poule=4)], [4, 4, 4])
        self.assertEqual([len(p.joueurs) for p in tournoi.generer_poules(taille_poule=3)], [3, 3, 3, 3])

    def test_5_joueurs_impossible_leve_value_error(self):
        tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4, self.j5])

        with self.assertRaises(ValueError):
            tournoi.generer_poules(taille_poule=4)

    @patch("libs.tableau.random.shuffle", side_effect=lambda liste: None)
    def test_deux_joueurs_du_meme_club_sont_separes(self, mock_shuffle):
        # Sans correction, le serpentin mettrait j1 et j4 (même club) dans la Poule 1
        j1 = creer_joueur("1", classement="C0", club="TTC Bois")
        j2 = creer_joueur("2", classement="C2", club="CTT Nord")
        j3 = creer_joueur("3", classement="C4", club="CTT Sud")
        j4 = creer_joueur("4", classement="C6", club="TTC Bois")
        j5 = creer_joueur("5", classement="D0", club="CTT Est")
        j6 = creer_joueur("6", classement="D2", club="CTT Ouest")
        tournoi = creer_tournoi([j1, j2, j3, j4, j5, j6])

        poules = tournoi.generer_poules(taille_poule=3)

        for poule in poules:
            clubs = [j.club for j in poule.joueurs]
            self.assertEqual(len(clubs), len(set(clubs)), f"Deux joueurs du même club dans {poule.nom}")


if __name__ == "__main__":
    unittest.main()