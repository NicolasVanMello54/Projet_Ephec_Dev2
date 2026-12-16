import unittest
from libs.joueur import Joueur
from libs.tournoi import Tournoi
from libs.exceptions import PermissionRefuseeError
from test.outils import COMITE, creer_joueur, creer_tournoi

class TestRecupJoueursParTableau(unittest.TestCase):

    def setUp(self):
        self.j1 = creer_joueur("123456", "Dupont", "Jean", classement="C2", tableau="Intermediaires")
        self.j2 = creer_joueur("234567", "Martin", "Alice", classement="B4", tableau="Confirmes")
        self.j3 = creer_joueur("345678", "Bernard", "Luc", classement="D0", tableau="Intermediaires")
        self.tournoi = creer_tournoi([self.j1, self.j2, self.j3])

    def test_tableau_plusieurs_joueurs_renvoie_liste_joueurs(self):
        resultat = self.tournoi.recup_joueurs_par_tableau("Intermédiaires")

        self.assertEqual(len(resultat), 2)
        self.assertIn(self.j1, resultat)
        self.assertIn(self.j3, resultat)

    def test_tableau_un_seul_joueur_renvoie_liste_un_element(self):
        self.assertEqual(self.tournoi.recup_joueurs_par_tableau("Confirmés"), [self.j2])

    def test_tableau_inexistant_leve_value_error(self):
        with self.assertRaises(ValueError):
            self.tournoi.recup_joueurs_par_tableau("Vétéran")

    def test_casse_et_accents_ignores(self):
        # "intermediaires" sans majuscule ni accent désigne le même tableau
        resultat = self.tournoi.recup_joueurs_par_tableau("intermediaires")

        self.assertEqual(len(resultat), 2)

    def test_tournoi_vide_renvoie_liste_vide(self):
        self.assertEqual(Tournoi().recup_joueurs_par_tableau("Intermédiaires"), [])

    def test_joueur_non_eligible_n_est_pas_inscrit(self):
        # Un B4 est trop fort pour le tableau Intermédiaires (D9 à C0)
        trop_fort = creer_joueur("999", classement="B4", tableau="Intermediaires")
        tournoi = creer_tournoi([trop_fort])

        self.assertEqual(tournoi.recup_joueurs_par_tableau("Intermédiaires"), [])
        self.assertEqual(len(tournoi.erreurs_import), 1)


class TestDeplacerJoueur(unittest.TestCase):
    # Verification du deplacement manuel d'un joueur d'une poule à l'autre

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
        # 2 joueurs jouent à 1 match
        self.assertEqual(len(self.poule1.matchs), 1)  
        # 4 joueurs joueunt à 6 matchs
        self.assertEqual(len(self.poule2.matchs), 6)   
        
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