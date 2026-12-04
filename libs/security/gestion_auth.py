"""
Gère la base de données SQLite des utilisateurs et l'authentification (EF-01).
"""

import hashlib
import hmac
import os
import sqlite3

from libs.exceptions import AllErrors, AuthentificationError
from libs.security.utilisateur import Utilisateur


class GestionAuth:
    def __init__(self, chemin_bdd="data/tournoi.db"):
        self.__chemin_bdd = chemin_bdd
        self.initialiser_bdd()

    def _connecter(self):
        """Ouvre une connexion vers le fichier SQLite."""
        dossier = os.path.dirname(self.__chemin_bdd)
        if dossier != "":
            os.makedirs(dossier, exist_ok=True)
        return sqlite3.connect(self.__chemin_bdd)

    def _hacher_mot_de_passe(self, mot_de_passe, salt=None):
        """Transforme un mot de passe en hash sécurisé (PBKDF2-SHA256 + sel)."""
        if salt is None:
            salt = os.urandom(16)

        password_hash = hashlib.pbkdf2_hmac(
            "sha256",
            mot_de_passe.encode("utf-8"),
            salt,
            100_000
        )
        return password_hash, salt

    def initialiser_bdd(self):
        """Crée la table utilisateurs et ajoute les comptes par défaut si la base est vide."""
        conn = self._connecter()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS utilisateurs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash BLOB NOT NULL,
                    salt BLOB NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('organisateur', 'comite'))
                )
            """)
            conn.commit()

            cursor.execute("SELECT COUNT(*) FROM utilisateurs")
            nb_utilisateurs = cursor.fetchone()[0]
        finally:
            conn.close()

        # On crée les comptes par défaut uniquement après avoir fermé la connexion ci-dessus
        if nb_utilisateurs == 0:
            self.creer_utilisateur("admin", "admin123", "organisateur")
            self.creer_utilisateur("comite", "comite123", "comite")

    def creer_utilisateur(self, username, mot_de_passe, role):
        """Enregistre un nouvel utilisateur dans la base de données."""
        username_propre = AllErrors.verify_str(username, "username")
        mot_de_passe_propre = AllErrors.verify_str(mot_de_passe, "mot_de_passe")
        role_propre = AllErrors.verify_str(role, "role").lower()

        if role_propre not in Utilisateur.ROLES_VALIDES:
            raise ValueError(f"Rôle invalide : '{role}'.")

        password_hash, salt = self._hacher_mot_de_passe(mot_de_passe_propre)

        conn = self._connecter()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO utilisateurs (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                (username_propre, password_hash, salt, role_propre)
            )
            conn.commit()
        except sqlite3.IntegrityError:
            raise ValueError(f"L'utilisateur '{username_propre}' existe déjà.")
        finally:
            conn.close()

    def authentifier(self, username, mot_de_passe):
        """Vérifie les identifiants et retourne un objet Utilisateur si tout est bon."""
        if not username or not mot_de_passe:
            raise AuthentificationError("Identifiant ou mot de passe incorrect.")

        username_propre = str(username).strip()

        conn = self._connecter()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT password_hash, salt, role FROM utilisateurs WHERE username = ?",
                (username_propre,)
            )
            resultat = cursor.fetchone()
        finally:
            conn.close()

        # L'utilisateur n'existe pas en base
        if resultat is None:
            raise AuthentificationError("Identifiant ou mot de passe incorrect.")

        hash_stocke, salt_stocke, role = resultat
        hash_test, _ = self._hacher_mot_de_passe(str(mot_de_passe), salt_stocke)

        # Comparaison sécurisée des deux hashs
        if not hmac.compare_digest(hash_test, hash_stocke):
            raise AuthentificationError("Identifiant ou mot de passe incorrect.")

        return Utilisateur(username_propre, role)