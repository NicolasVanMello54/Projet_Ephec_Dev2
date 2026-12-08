import unittest

from libs.joueur import Joueur
from libs.security.utilisateur import Utilisateur
from libs.tournoi import Tournoi


def creer_joueurs(tableau, nombre, debut=0):
    """Crée `nombre` joueurs du même tableau, chacun dans un club différent."""
    naissance = "2015-01-01" if tableau == "Jeunes" else "2000-01-01"   # Jeunes : moins de 15 ans
    joueurs = {}
    for i in range(debut, debut + nombre):
        joueurs[str(i)] = Joueur("Nom" + str(i), "Prenom", str(i), "Club " + str(i), "C" + str(i % 7),
                                 naissance, tableau)
    return joueurs


class TestPoulesParTableau(unittest.TestCase):
    """Les poules sont faites tableau par tableau (RM-11) et ne mélangent jamais deux tableaux."""

    def setUp(self):
        self.tournoi = Tournoi(Utilisateur("admin", "organisateur"))

    def test_une_poule_ne_melange_pas_les_tableaux(self):
        joueurs = creer_joueurs("Debutants", 6)
        joueurs.update(creer_joueurs("Confirmes", 4, debut=100))
        self.tournoi.ajouter_joueurs(joueurs)

        poules = self.tournoi.generer_poules(taille_poule=3)

        for poule in poules:
            tableaux = {j.tableau_demande for j in poule.joueurs}
            self.assertEqual(tableaux, {poule.tableau})

    def test_ordre_des_tableaux_et_noms_uniques(self):
        joueurs = creer_joueurs("Confirmes", 3)
        joueurs.update(creer_joueurs("Jeunes", 3, debut=100))
        self.tournoi.ajouter_joueurs(joueurs)

        poules = self.tournoi.generer_poules(taille_poule=3)

        # Jeunes avant Confirmés, numérotation continue dans tout le tournoi
        self.assertEqual([(p.nom, p.tableau) for p in poules], [("Poule 1", "Jeunes"), ("Poule 2", "Confirmes")])

    def test_chaque_tableau_a_ses_poules_de_3_ou_4(self):
        joueurs = creer_joueurs("Debutants", 7)
        joueurs.update(creer_joueurs("Intermediaires", 8, debut=100))
        self.tournoi.ajouter_joueurs(joueurs)

        poules = self.tournoi.generer_poules(taille_poule=4)

        self.assertEqual(sorted(len(p.joueurs) for p in poules if p.tableau == "Debutants"), [3, 4])
        self.assertEqual([len(p.joueurs) for p in poules if p.tableau == "Intermediaires"], [4, 4])

    def test_tableau_impossible_leve_value_error(self):
        joueurs = creer_joueurs("Debutants", 6)
        joueurs.update(creer_joueurs("Jeunes", 2, debut=100))   # 2 joueurs : pas de poule possible
        self.tournoi.ajouter_joueurs(joueurs)

        with self.assertRaises(ValueError) as erreur:
            self.tournoi.generer_poules(taille_poule=3)
        self.assertIn("Jeunes", str(erreur.exception))


if __name__ == "__main__":
    unittest.main()