import os
import sqlite3
import tempfile
import unittest

from libs.exceptions import (
    AuthentificationError,
    InputTypeError,
    PermissionRefuseeError,
)
from libs.joueur import Joueur
from libs.match import Match
from libs.security.gestion_auth import GestionAuth
from libs.security.utilisateur import Utilisateur
from libs.tournoi import Tournoi


class TestUtilisateur(unittest.TestCase):
    """Tests de la classe Utilisateur et des rôles (EF-01.2)."""

    def test_creation_utilisateurs_valides(self):
        orga = Utilisateur("  admin  ", "Organisateur")
        comite = Utilisateur("benevole", "comite")

        self.assertEqual(orga.username, "admin")
        self.assertEqual(orga.role, "organisateur")
        self.assertTrue(orga.est_organisateur())

        self.assertEqual(comite.username, "benevole")
        self.assertEqual(comite.role, "comite")
        self.assertFalse(comite.est_organisateur())

    def test_role_invalide_leve_erreur(self):
        with self.assertRaises(ValueError):
            Utilisateur("nico", "joueur")

    def test_username_vide_leve_erreur(self):
        with self.assertRaises(InputTypeError):
            Utilisateur("   ", "comite")

    def test_comite_bloque_sur_action_organisateur(self):
        """CA-01.2 : le rôle comité doit être refusé sur une action organisateur."""
        comite = Utilisateur("comite", "comite")
        with self.assertRaises(PermissionRefuseeError):
            comite.verifier_permission("organisateur")

    def test_organisateur_a_tous_les_droits(self):
        orga = Utilisateur("admin", "organisateur")
        # Aucune exception ne doit être levée
        orga.verifier_permission("organisateur")
        orga.verifier_permission("comite")


class TestGestionAuth(unittest.TestCase):
    """Tests de la base SQLite et de l'authentification (EF-01.1)."""

    def setUp(self):
        """Crée un dossier temporaire et une base SQLite vierge avant chaque test."""
        self.dossier_temp = tempfile.TemporaryDirectory()
        self.chemin_bdd = os.path.join(self.dossier_temp.name, "test_tournoi.db")
        self.auth = GestionAuth(self.chemin_bdd)

    def tearDown(self):
        """Supprime la base temporaire après chaque test."""
        self.dossier_temp.cleanup()

    def test_connexion_comptes_par_defaut(self):
        """CA-01.1 : les comptes créés au démarrage doivent pouvoir se connecter."""
        admin = self.auth.authentifier("admin", "admin123")
        comite = self.auth.authentifier("comite", "comite123")

        self.assertEqual(admin.username, "admin")
        self.assertEqual(admin.role, "organisateur")
        self.assertEqual(comite.username, "comite")
        self.assertEqual(comite.role, "comite")

    def test_connexion_mauvais_mot_de_passe(self):
        with self.assertRaises(AuthentificationError):
            self.auth.authentifier("admin", "mauvais_mdp")

    def test_connexion_utilisateur_inexistant(self):
        with self.assertRaises(AuthentificationError):
            self.auth.authentifier("inconnu", "admin123")

    def test_connexion_champs_vides(self):
        with self.assertRaises(AuthentificationError):
            self.auth.authentifier("", "")

    def test_creer_utilisateur_et_se_connecter(self):
        self.auth.creer_utilisateur("sophie", "secret2026", "comite")
        utilisateur = self.auth.authentifier("sophie", "secret2026")

        self.assertEqual(utilisateur.username, "sophie")
        self.assertEqual(utilisateur.role, "comite")

    def test_creer_utilisateur_doublon_leve_erreur(self):
        with self.assertRaises(ValueError):
            self.auth.creer_utilisateur("admin", "autre_mdp", "organisateur")

    def test_mots_de_passe_haches_et_sales_en_bdd(self):
        """Vérifie que deux utilisateurs avec le même mot de passe ont un sel et un hash différents."""
        self.auth.creer_utilisateur("user1", "MemeMotDePasse!", "comite")
        self.auth.creer_utilisateur("user2", "MemeMotDePasse!", "comite")

        conn = sqlite3.connect(self.chemin_bdd)
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT password_hash, salt FROM utilisateurs WHERE username IN ('user1', 'user2')"
            )
            lignes = cursor.fetchall()
        finally:
            conn.close()

        hash1, salt1 = lignes[0]
        hash2, salt2 = lignes[1]

        self.assertNotEqual(hash1, b"MemeMotDePasse!")
        self.assertNotEqual(salt1, salt2)
        self.assertNotEqual(hash1, hash2)


class TestPermissionsTournoiEtMatch(unittest.TestCase):
    """Tests du verrouillage des actions dans Tournoi et Match (CA-01.2 / CA-06.2)."""

    def setUp(self):
        self.orga = Utilisateur("admin", "organisateur")
        self.comite = Utilisateur("comite", "comite")
        self.joueurs = {
            "1001": Joueur("Dupont", "Jean", "1001", "Wavre TT", "D4", "2000-01-01", "Intermédiaires", statut_financier="Payé"),
            "1002": Joueur("Martin", "Luc", "1002", "Namur TT", "D6", "1999-05-10", "Intermédiaires", statut_financier="Payé"),
            "1003": Joueur("Durand", "Paul", "1003", "Manage TT", "C6", "2001-03-15", "Intermédiaires", statut_financier="Payé"),
        }

    def test_comite_ne_peut_pas_generer_poules(self):
        tournoi = Tournoi(utilisateur=self.comite)
        tournoi.ajouter_joueurs(self.joueurs)

        with self.assertRaises(PermissionRefuseeError):
            tournoi.generer_poules(3)

    def test_utilisateur_non_connecte_ne_peut_pas_generer_poules(self):
        tournoi = Tournoi()
        tournoi.ajouter_joueurs(self.joueurs)

        with self.assertRaises(PermissionRefuseeError):
            tournoi.generer_poules(3)

    def test_organisateur_peut_generer_poules(self):
        tournoi = Tournoi(utilisateur=self.orga)
        tournoi.ajouter_joueurs(self.joueurs)

        poules = tournoi.generer_poules(3)
        self.assertEqual(len(poules), 1)
        self.assertEqual(len(tournoi.recup_tous_les_matchs()), 3)

    def test_comite_ne_peut_pas_modifier_score_valide(self):
        """CA-06.2 : le comité peut encoder un score, mais pas le modifier une fois validé."""
        match = Match(self.joueurs["1001"], self.joueurs["1002"], "Poule 1")

        # 1er encodage autorisé
        match.definir_score([(11, 5), (8, 11), (11, 6), (11, 7)], self.comite)
        self.assertTrue(match.est_termine)

        # Tentative de modification bloquée
        with self.assertRaises(PermissionRefuseeError):
            match.definir_score([(11, 5), (8, 11), (11, 6), (7, 11), (11, 8)], self.comite)

    def test_organisateur_peut_modifier_score_valide(self):
        """EF-06.4 : seul l'organisateur peut corriger un score déjà validé."""
        match = Match(self.joueurs["1001"], self.joueurs["1002"], "Poule 1")
        match.definir_score([(11, 5), (8, 11), (11, 6), (11, 7)], self.comite)

        match.definir_score([(11, 5), (8, 11), (11, 6), (7, 11), (11, 8)], self.orga)
        self.assertEqual(match.score1, 3)
        self.assertEqual(match.score2, 2)


if __name__ == "__main__":
    unittest.main()
