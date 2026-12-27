"""Tests d'Ange : déplacement manuel d'un joueur d'une poule à une autre (libs/tournoi.py, libs/tableau.py)."""
import unittest

from libs.exceptions import PermissionRefuseeError
from test.outils import COMITE, creer_joueur, creer_tournoi


class TestDeplacerJoueur(unittest.TestCase):
    """Vérifie le déplacement manuel d'un joueur d'une poule à une autre (EF-05.2)."""

    POULE_1 = "Intermédiaires - Poule 1"
    POULE_2 = "Intermédiaires - Poule 2"

    def setUp(self):
        joueurs = [creer_joueur(str(i), "Nom" + str(i), classement="C" + str(i)) for i in range(6)]
        self.tournoi = creer_tournoi(joueurs)
        self.tournoi.generer_poules(taille_poule=3)   # 2 poules de 3
        self.poule1 = self.tournoi.recup_poule(self.POULE_1)
        self.poule2 = self.tournoi.recup_poule(self.POULE_2)

    def test_le_joueur_change_de_poule(self):
        joueur = self.poule1.joueurs[0]

        self.assertTrue(self.tournoi.deplacer_joueur(joueur, self.POULE_2))

        self.assertNotIn(joueur, self.poule1.joueurs)
        self.assertIn(joueur, self.poule2.joueurs)
        self.assertEqual(self.tournoi.recup_poule_du_joueur(joueur), self.poule2)

    def test_les_matchs_des_deux_poules_sont_recrees(self):
        joueur = self.poule1.joueurs[0]

        self.tournoi.deplacer_joueur(joueur, self.POULE_2)

        self.assertEqual(len(self.poule1.matchs), 1)   # 2 joueurs : 1 match
        self.assertEqual(len(self.poule2.matchs), 6)   # 4 joueurs : 6 matchs

    def test_deplacer_dans_sa_propre_poule_ne_change_rien(self):
        joueur = self.poule1.joueurs[0]

        self.assertFalse(self.tournoi.deplacer_joueur(joueur, self.POULE_1))
        self.assertEqual(len(self.poule1.joueurs), 3)

    def test_une_poule_videe_est_supprimee(self):
        for joueur in list(self.poule1.joueurs):
            self.tournoi.deplacer_joueur(joueur, self.POULE_2)

        self.assertEqual([p.nom for p in self.tournoi.poules], [self.POULE_2])
        self.assertEqual(len(self.poule2.joueurs), 6)

    def test_poule_inexistante_leve_value_error(self):
        with self.assertRaises(ValueError):
            self.tournoi.deplacer_joueur(self.poule1.joueurs[0], "Intermédiaires - Poule 9")

    def test_comite_ne_peut_pas_deplacer(self):
        self.tournoi.definir_utilisateur(COMITE)

        with self.assertRaises(PermissionRefuseeError):
            self.tournoi.deplacer_joueur(self.poule1.joueurs[0], self.POULE_2)


if __name__ == "__main__":
    unittest.main()