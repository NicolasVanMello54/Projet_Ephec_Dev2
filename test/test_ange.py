import unittest
from libs.exceptions import DatasheetError, InputTypeError, JoueurIntrouvable, AllErrors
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
    @patch("libs.tournoi.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_2_repartit_en_3_poules(self, mock_shuffle):
        poules = self.tournoi.generer_poules(taille_poule=2)


        mock_shuffle.assert_called_once()
        self.assertEqual(len(poules), 3)
        self.assertEqual([p.nom for p in poules], ["Poule 1", "Poule 2", "Poule 3"])
        self.assertEqual(poules[0].joueurs, [self.j1, self.j6])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j5])
        self.assertEqual(poules[2].joueurs, [self.j3, self.j4])
        self.assertEqual(self.tournoi.poules, poules)
    @patch("libs.tournoi.random.shuffle", side_effect=lambda liste: None)
    def test_serpentin_6_joueurs_taille_4_repartit_en_2_poules(self, mock_shuffle):
        poules = self.tournoi.generer_poules(taille_poule=4)


        self.assertEqual(len(poules), 2)
        self.assertEqual([p.nom for p in poules], ["Poule 1", "Poule 2"])
        self.assertEqual(poules[0].joueurs, [self.j1, self.j4, self.j5])
        self.assertEqual(poules[1].joueurs, [self.j2, self.j3, self.j6])
    @patch("libs.tournoi.random.shuffle", side_effect=lambda liste: None)
    def test_taille_poule_superieure_au_nombre_de_joueurs_cree_une_seule_poule(self, mock_shuffle):
        poules = self.tournoi.generer_poules(taille_poule=10)


        self.assertEqual(len(poules), 1)
        self.assertEqual(poules[0].nom, "Poule 1")
        self.assertEqual(poules[0].joueurs, [self.j1, self.j2, self.j3, self.j4, self.j5, self.j6])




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
