import os
import tempfile
import unittest
from openpyxl import Workbook
from libs.gestion_excel import GestionExcel
from libs.joueur import Joueur
from libs.exceptions import DatasheetError
from libs.tournoi import Tournoi


# premiere classe de tests pour la fonction lire_joueurs
class TestLireJoueurs(unittest.TestCase):

    def setUp(self):
        self.dossier_temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.dossier_temp.cleanup()

    def creer_fichier_excel(self, nom_fichier, lignes):
        chemin = os.path.join(self.dossier_temp.name, nom_fichier)
        wb = Workbook()
        feuille = wb.active
        feuille.append([
            "nom", "prenom", "numero_de_licence", "club",
            "classement", "date_naissance", "tableau_demande"
        ])
        for ligne in lignes:
            feuille.append(ligne)
        wb.save(chemin)
        wb.close()
        return chemin

    def test_fichier_normal_renvoie_dict_joueurs(self):
        donnees = [
            ["Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple"],
            ["Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Double"],
            ["Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple"],
            ["Petit", "Emma", "456789", "Club C", "C0", "2001-07-03", "Mixte"],
            ["Durand", "Hugo", "567890", "Club B", "B2", "1999-09-25", "Simple"],
        ]
        chemin = self.creer_fichier_excel("joueurs.xlsx", donnees)

        resultat = GestionExcel.lire_joueurs(chemin)


        self.assertIsInstance(resultat, dict)
        self.assertEqual(len(resultat), 5)
        self.assertIn("123456", resultat)
        self.assertIsInstance(resultat["123456"], Joueur)
        self.assertEqual(resultat["123456"].nom, "Dupont")
        self.assertEqual(resultat["123456"].prenom, "Jean")

    def test_fichier_vide_renvoie_dict_vide(self):

        chemin = self.creer_fichier_excel("vide.xlsx", [])


        resultat = GestionExcel.lire_joueurs(chemin)

   
        self.assertEqual(resultat, {})

    def test_fichier_inexistant_leve_file_not_found_error(self):
  
        chemin_inexistant = os.path.join(self.dossier_temp.name, "existe_pas.xlsx")

     
        with self.assertRaises(FileNotFoundError):
            GestionExcel.lire_joueurs(chemin_inexistant)

    def test_ligne_incomplete_leve_datasheet_error(self):

        donnees = [
            ["Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple"],
            ["Martin", "Alice", None, "Club B", "B4", "1998-11-20", "Double"],
        ]
        chemin = self.creer_fichier_excel("ligne_incomplete.xlsx", donnees)

        with self.assertRaises(DatasheetError) as contexte:
            GestionExcel.lire_joueurs(chemin)
        self.assertIn("Ligne 3", str(contexte.exception))

    def test_fichier_excel_pas_modifie(self):

        donnees = [["Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple"]]
        chemin = self.creer_fichier_excel("non_modifie.xlsx", donnees)
        with open(chemin, "rb") as fichier:
            contenu_avant = fichier.read()

        GestionExcel.lire_joueurs(chemin)

        with open(chemin, "rb") as fichier:
            self.assertEqual(fichier.read(), contenu_avant)

    def test_date_mal_ecrite_leve_value_error(self):

        donnees = [
            ["Dupont", "Jean", "123456", "Club A", "C2", "15/05/2000", "Simple"],
        ]
        chemin = self.creer_fichier_excel("mauvaise_date.xlsx", donnees)

       
        with self.assertRaises(ValueError):
            GestionExcel.lire_joueurs(chemin)

    def test_ignore_lignes_vides(self):
   
        donnees = [
            ["Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple"],
            [None, None, None, None, None, None, None],
            ["Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Double"],
        ]
        chemin = self.creer_fichier_excel("lignes_vides.xlsx", donnees)

     
        resultat = GestionExcel.lire_joueurs(chemin)
        self.assertEqual(len(resultat), 2)
        self.assertIn("123456", resultat)
        self.assertIn("234567", resultat)


# deuxieme classe de tests pour la fonction recup_joueurs_par_nom
class TestRecupJoueursParNom(unittest.TestCase):

    def setUp(self):
        self.tournoi = Tournoi()
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Dupont", "Claire", "234567", "Club B", "B4", "1998-11-20", "Double")
        self.j3 = Joueur("Martin", "Alice", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.j4 = Joueur("Durand", "Lucas", "456789", "Club C", "C0", "2001-07-03", "Mixte")

        self.tournoi.ajouter_joueurs({
            "123456": self.j1,
            "234567": self.j2,
            "345678": self.j3,
            "456789": self.j4,
        })

    def test_nom_exact_un_seul_joueur_renvoie_liste_un_element(self):
      
        resultat = self.tournoi.recup_joueurs_par_nom("Martin")

    
        self.assertEqual(resultat, [self.j3])

    def test_nom_commun_renvoie_plusieurs_joueurs(self):
    
        resultat = self.tournoi.recup_joueurs_par_nom("Dupont")

  
        self.assertEqual(len(resultat), 2)
        self.assertIn(self.j1, resultat)
        self.assertIn(self.j2, resultat)

    def test_recherche_partielle_insensible_casse(self):
   
        resultat = self.tournoi.recup_joueurs_par_nom("ran")

    
        self.assertEqual(resultat, [self.j4])

    def test_nom_inexistant_renvoie_liste_vide(self):
  
        resultat = self.tournoi.recup_joueurs_par_nom("Zidane")

        self.assertEqual(resultat, [])

    def test_tournoi_vide_renvoie_liste_vide(self):

        tournoi_vide = Tournoi()

        resultat = tournoi_vide.recup_joueurs_par_nom("Dupont")

        self.assertEqual(resultat, [])



# troisieme classe de tests pour la fonction recup_joueurs_par_club
class TestRecupJoueursParClub(unittest.TestCase):

    def setUp(self):
    
        self.tournoi = Tournoi()
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club A", "B4", "1998-11-20", "Double")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club B", "D0", "2002-01-10", "Simple")

        self.tournoi.ajouter_joueurs({
            "123456": self.j1,
            "234567": self.j2,
            "345678": self.j3,
        })

    def test_club_plusieurs_joueurs_renvoie_liste_joueurs(self):
     
        resultat = self.tournoi.recup_joueurs_par_club("Club A")

      
        self.assertEqual(len(resultat), 2)
        self.assertIn(self.j1, resultat)
        self.assertIn(self.j2, resultat)

    def test_club_un_seul_joueur_renvoie_liste_un_element(self):
     
        resultat = self.tournoi.recup_joueurs_par_club("Club B")

      
        self.assertEqual(resultat, [self.j3])

    def test_club_inexistant_renvoie_liste_vide(self):
    
        resultat = self.tournoi.recup_joueurs_par_club("Club Inconnu")

     
        self.assertEqual(resultat, [])

    def test_casse_differente_renvoie_liste_vide(self):
  
        resultat = self.tournoi.recup_joueurs_par_club("club a")

    
        self.assertEqual(resultat, [])

    def test_tournoi_vide_renvoie_liste_vide(self):
   
        tournoi_vide = Tournoi()

   
        resultat = tournoi_vide.recup_joueurs_par_club("Club A")

 
        self.assertEqual(resultat, [])






if __name__ == "__main__":
    unittest.main()



