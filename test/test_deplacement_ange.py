import unittest
from libs.exceptions import PermissionRefuseeError
from libs.joueur import Joueur
from libs.security.utilisateur import Utilisateur
from libs.tournoi import Tournoi


class TestDeplacerJoueur(unittest.TestCase):
    """Vérifie le déplacement manuel d'un joueur d'une poule à une autre (EF-05.2)."""

    def setUp(self):
        self.tournoi = Tournoi(Utilisateur("admin", "organisateur"))
        joueurs = {}
        for i in range(6):
            joueurs[str(i)] = Joueur("Nom" + str(i), "Prenom", str(i), "Club " + str(i), "C" + str(i),
                                     "2000-01-01", "Simple")
        self.tournoi.ajouter_joueurs(joueurs)
        self.tournoi.generer_poules(taille_poule=3)   # 2 poules de 3
        self.poule1 = self.tournoi.recup_poule("Poule 1")
        self.poule2 = self.tournoi.recup_poule("Poule 2")
        
    def test_le_joueur_change_de_poule(self):
        joueur = self.poule1.joueurs[0]

        self.assertTrue(self.tournoi.deplacer_joueur(joueur, "Poule 2"))

        self.assertNotIn(joueur, self.poule1.joueurs)
        self.assertIn(joueur, self.poule2.joueurs)
        self.assertEqual(self.tournoi.recup_poule_du_joueur(joueur), self.poule2)
        
    def test_les_matchs_des_deux_poules_sont_recrees(self):
        joueur = self.poule1.joueurs[0]

        self.tournoi.deplacer_joueur(joueur, "Poule 2")

        self.assertEqual(len(self.poule1.matchs), 1)   # 2 joueurs : 1 match
        self.assertEqual(len(self.poule2.matchs), 6)   # 4 joueurs : 6 matchs

    def test_deplacer_dans_sa_propre_poule_ne_change_rien(self):
        joueur = self.poule1.joueurs[0]

        self.assertFalse(self.tournoi.deplacer_joueur(joueur, "Poule 1"))
        self.assertEqual(len(self.poule1.joueurs), 3)

    def test_une_poule_videe_est_supprimee(self):
        for joueur in list(self.poule1.joueurs):
            self.tournoi.deplacer_joueur(joueur, "Poule 2")

        self.assertEqual([p.nom for p in self.tournoi.poules], ["Poule 2"])
        self.assertEqual(len(self.poule2.joueurs), 6)

    def test_poule_inexistante_leve_value_error(self):
        with self.assertRaises(ValueError):
            self.tournoi.deplacer_joueur(self.poule1.joueurs[0], "Poule 9")

    def test_comite_ne_peut_pas_deplacer(self):
        self.tournoi.definir_utilisateur(Utilisateur("comite", "comite"))

        with self.assertRaises(PermissionRefuseeError):
            self.tournoi.deplacer_joueur(self.poule1.joueurs[0], "Poule 2")


if __name__ == "__main__":
    unittest.main()