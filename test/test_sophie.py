
import os
import tempfile
import unittest

from openpyxl import Workbook

from libs.poule import *

class TestCreerMatchs(unittest.TestCase):
    """Vérifie la création des matchs à partir du fichier Excel."""

    def setUp(self):
        """Prépare un fichier Excel temporaire pour les tests."""
        self.dossier = tempfile.TemporaryDirectory()
        self.fichier = os.path.join(self.dossier.name, "poules.xlsx")

    def tearDown(self):
        """Supprime les fichiers temporaires."""
        self.dossier.cleanup()

    def creer_fichier_excel(self, joueurs):
        workbook = Workbook()
        feuille = workbook.active

        for ligne, valeur in enumerate(joueurs, start=1):
            feuille.cell(row=ligne, column=1, value=valeur)

        workbook.save(self.fichier)
        workbook.close()

    def test_creer_matchs_avec_deux_joueurs(self):
        self.creer_fichier_excel([
            "Poule A",
            "Jean",
            "Paul"
        ])

        matchs = creer_matchs(self.fichier)

        self.assertEqual(len(matchs), 1)
        self.assertEqual(matchs[0].joueur1, "Jean")
        self.assertEqual(matchs[0].joueur2, "Paul")

    def test_creer_matchs_avec_trois_joueurs(self):
        self.creer_fichier_excel([
            "Poule A",
            "Jean",
            "Paul",
            "Marie"
        ])

        matchs = creer_matchs(self.fichier)

        self.assertEqual(len(matchs), 3)

    def test_creer_matchs_avec_quatre_joueurs(self):
        self.creer_fichier_excel([
            "Poule A",
            "Jean",
            "Paul",
            "Marie",
            "Lucas"
        ])

        matchs = creer_matchs(self.fichier)

        self.assertEqual(len(matchs), 6)

    def test_fichier_inexistant_leve_erreur(self):
        with self.assertRaises(FileNotFoundError):
            creer_matchs("fichier_inexistant.xlsx")


if __name__ == "__main__":
    unittest.main()
