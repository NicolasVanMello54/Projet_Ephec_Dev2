"""Tests d'Ange : génération des poules en serpentin (libs/tableau.py) et exceptions (libs/exceptions.py)."""
import unittest
from unittest.mock import patch

from libs.exceptions import (DatasheetError, InputTypeError, JoueurIntrouvable, AllErrors, PermissionRefuseeError,
                             PaiementRequisError, AuthentificationError)
from libs.tournoi import Tournoi
from test.outils import ORGANISATEUR, COMITE, creer_joueur, creer_tournoi


# classe de tests pour la génération des poules d'un tableau (EF-05.1, EF-05.3)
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

    def test_comite_ne_peut_pas_generer_les_poules(self):
        self.tournoi.definir_utilisateur(COMITE)

        with self.assertRaises(PermissionRefuseeError):
            self.tournoi.generer_poules(taille_poule=3)
        self.assertEqual(self.tournoi.poules, [])

    def test_tableau_sans_joueur_valide_leve_value_error(self):
        tournoi = creer_tournoi([creer_joueur(str(i), classement="C2", paye=False) for i in range(6)])

        with self.assertRaises(ValueError):
            tournoi.generer_poules(taille_poule=3, nom_tableau="Intermédiaires")
        self.assertEqual(tournoi.recup_tableau("Intermédiaires").poules, [])

    def test_taille_booleenne_refusee(self):
        with self.assertRaises(ValueError):
            self.tournoi.generer_poules(taille_poule=True)

    def test_poules_inchangees_apres_une_erreur(self):
        poules = self.tournoi.generer_poules(taille_poule=3)

        with self.assertRaises(ValueError):
            self.tournoi.generer_poules(taille_poule=5)
        self.assertEqual(self.tournoi.poules, poules)

    def test_joueur_absent_exclu_des_poules(self):
        absent = creer_joueur("999999", "Moreau", "Romy", classement="C8")
        absent.declarer_absent(ORGANISATEUR)
        tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4, self.j5, self.j6, absent])

        joueurs_places = [j for poule in tournoi.generer_poules(taille_poule=3) for j in poule.joueurs]

        self.assertNotIn(absent, joueurs_places)
        self.assertEqual(len(joueurs_places), 6)

    def test_chaque_poule_a_ses_matchs(self):
        poules = self.tournoi.generer_poules(taille_poule=3)

        self.assertEqual([len(p.matchs) for p in poules], [3, 3])

    def test_regenerer_remplace_les_poules_et_la_phase_finale(self):
        anciennes = self.tournoi.generer_poules(taille_poule=3)
        tableau = self.tournoi.recup_tableau("Intermédiaires")
        tableau.phase_finale = "ancienne phase finale"

        nouvelles = self.tournoi.generer_poules(taille_poule=4)

        self.assertIsNot(nouvelles[0], anciennes[0])
        self.assertEqual(tableau.poules, nouvelles)
        self.assertIsNone(tableau.phase_finale)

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

    def test_joueur_non_paye_exclu_des_poules(self):
        # EF-04 : un joueur encore "Non payé" n'est placé dans aucune poule
        non_paye = creer_joueur("999999", "Moreau", "Romy", classement="C8", paye=False)
        tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4, self.j5, self.j6, non_paye])

        poules = tournoi.generer_poules(taille_poule=3)

        joueurs_places = [j for poule in poules for j in poule.joueurs]
        self.assertNotIn(non_paye, joueurs_places)
        self.assertEqual(len(joueurs_places), 6)
        self.assertIn(non_paye, tournoi.recup_joueurs_par_tableau("Intermédiaires"))   # il reste inscrit

    def test_apres_paiement_le_joueur_est_dans_les_poules(self):
        non_paye = creer_joueur("999999", "Moreau", "Romy", classement="C8", paye=False)
        tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4, self.j5, non_paye])

        with self.assertRaises(ValueError):          # 5 joueurs payés : impossible de faire des poules
            tournoi.generer_poules(taille_poule=3)

        non_paye.valider_paiement()
        poules = tournoi.generer_poules(taille_poule=3)

        self.assertIn(non_paye, [j for poule in poules for j in poule.joueurs])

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


class TestExceptionsHierarchy(unittest.TestCase):
    """Vérifie l'héritage des classes d'exceptions personnalisées."""

    def test_inheritance(self):
        self.assertTrue(issubclass(DatasheetError, Exception))
        self.assertTrue(issubclass(InputTypeError, DatasheetError))
        self.assertTrue(issubclass(JoueurIntrouvable, Exception))


class TestHierarchieExceptions(unittest.TestCase):
    """Vérifie les exceptions des permissions et du paiement (pas déjà testées au-dessus)."""

    def test_heritage_exceptions(self):
        self.assertTrue(issubclass(PermissionRefuseeError, Exception))
        self.assertTrue(issubclass(PaiementRequisError, Exception))
        self.assertTrue(issubclass(AuthentificationError, Exception))
        self.assertFalse(issubclass(PermissionRefuseeError, DatasheetError))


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

    def test_clean_string_retire_espaces_debut_et_fin(self):
        self.assertEqual(AllErrors.clean_string("   abc  ", "Nom"), "abc")

    def test_clean_string_garde_espaces_au_milieu(self):
        self.assertEqual(AllErrors.clean_string("  Jean   Dupont ", "Nom"), "Jean   Dupont")

    def test_clean_string_convertit_un_nombre(self):
        self.assertEqual(AllErrors.clean_string(0, "Score"), "0")

    def test_clean_string_none_leve_input_type_error(self):
        with self.assertRaises(InputTypeError):
            AllErrors.clean_string(None, "Nom")

    def test_clean_string_seulement_espaces_leve_input_type_error(self):
        with self.assertRaises(InputTypeError):
            AllErrors.clean_string(" \t ", "Nom")

    def test_verify_str_donne_le_meme_resultat_que_clean_string(self):
        self.assertEqual(AllErrors.verify_str("  abc ", "Nom"), AllErrors.clean_string("  abc ", "Nom"))


if __name__ == "__main__":
    unittest.main()