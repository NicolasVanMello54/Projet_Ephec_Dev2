import unittest
from unittest.mock import patch

from libs.exceptions import DatasheetError, InputTypeError, JoueurIntrouvable, AllErrors, PermissionRefuseeError
from libs.tournoi import Tournoi
from test.outils import ORGANISATEUR, COMITE, creer_joueur, creer_tournoi


# classe de tests pour la fonction generer_poules
class TestGenererPoules(unittest.TestCase):

    def setUp(self):
        # 6 joueurs du tableau Intermédiaires (classements entre D9 et C0), chacun dans un club différent.
        # Du plus fort au plus faible : j5 (C0), j2 (C2), j4 (C4), j1 (C6), j3 (D0), j6 (D2)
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
    @patch("libs.tournoi.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_3_repartit_en_2_poules(self, mock_shuffle):
        # Ordre après tri par classement (EF-05.3) : j5 (B2), j2 (B4), j4 (C0), j1 (C2), j3 (D0), j6 (D2)
        # Serpentin : Poule 1, Poule 2, puis retour Poule 2, Poule 1, puis Poule 1, Poule 2
        poules = self.tournoi.generer_poules(taille_poule=3)

        mock_shuffle.assert_called_once()
        self.assertEqual(len(poules), 2)
        self.assertEqual([p.nom for p in poules], ["Poule 1", "Poule 2"])
        self.assertEqual(poules[0].joueurs, [self.j5, self.j1, self.j3])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j4, self.j6])
        self.assertEqual(self.tournoi.poules, poules)

    @patch("libs.tournoi.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_4_pas_de_poule_de_2(self, mock_shuffle):
        poules = self.tournoi.generer_poules(taille_poule=4)

        self.assertEqual([len(p.joueurs) for p in poules], [3, 3])
        self.assertEqual(poules[0].joueurs, [self.j5, self.j1, self.j3])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j4, self.j6])

    def test_12_joueurs_taille_4_ou_3(self):
        joueurs = {}
        for i in range(12):
            joueurs[str(i)] = Joueur("Nom" + str(i), "Prenom", str(i), "Club " + str(i), "C" + str(i),
                                     "2000-01-01", "Simple")
        self.tournoi.ajouter_joueurs(joueurs)
        self.assertEqual([len(p.joueurs) for p in self.tournoi.generer_poules(taille_poule=4)], [4, 4, 4])
        self.assertEqual([len(p.joueurs) for p in self.tournoi.generer_poules(taille_poule=3)], [3, 3, 3, 3])

    def test_5_joueurs_impossible_leve_value_error(self):
        del self.tournoi.joueurs["678901"]
        with self.assertRaises(ValueError):
            self.tournoi.generer_poules(taille_poule=4)



class TestExceptionsHierarchy(unittest.TestCase):
    """Vérifie l'héritage des classes d'exceptions personnalisées."""

    def test_inheritance(self):
        self.assertTrue(issubclass(DatasheetError, Exception))
        self.assertTrue(issubclass(InputTypeError, DatasheetError))
        self.assertTrue(issubclass(JoueurIntrouvable, Exception))

class TestHierarchieExceptions(unittest.TestCase):
    """Vérifie l'héritage des classes d'exceptions personnalisées."""

    def test_heritage_exceptions(self):
        self.assertTrue(issubclass(DatasheetError, Exception))
        self.assertTrue(issubclass(InputTypeError, DatasheetError))
        self.assertTrue(issubclass(JoueurIntrouvable, Exception))


class TestAllErrors(unittest.TestCase):
 
    def test_verifier_chaine_valide(self):
        resultat = AllErrors.verify_str("  Jean Dupont  ", "Nom")
        self.assertEqual(resultat, "Jean Dupont")

    def test_verifier_chaine_conversion_autres_types(self):
        resultat = AllErrors.verify_str(42, "Age")
        self.assertEqual(resultat, "42")

    def test_verifier_chaine_none_leve_erreur(self):
        with self.assertRaises(InputTypeError) as context:
            AllErrors.verify_str(None, "Prénom")
        self.assertIn("Prénom", str(context.exception))

    def test_verifier_chaine_vide_ou_espaces_leve_erreur(self):
        with self.assertRaises(InputTypeError):
            AllErrors.verify_str("   ", "Ville")
        with self.assertRaises(InputTypeError):
            AllErrors.verify_str("", "Ville")

    @patch("libs.exceptions.os.path.exists")
    def test_verifier_fichier_existe_succes(self, mock_exists):
        mock_exists.return_value = True
        try:
            AllErrors.verify_if_file_exists("data/joueurs.csv")
        except DatasheetError:
            self.fail("verify_if_file_exists() a levé DatasheetError alors que le fichier existe.")

    @patch("libs.exceptions.os.path.exists")
    def test_verifier_fichier_introuvable_leve_erreur(self, mock_exists):
        mock_exists.return_value = False
        with self.assertRaises(DatasheetError) as context:
            AllErrors.verify_if_file_exists("data/inexistant.csv")
        self.assertIn("data/inexistant.csv", str(context.exception))




if __name__ == "__main__":
    unittest.main()
