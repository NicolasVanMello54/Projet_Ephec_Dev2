import hashlib
import os
import sqlite3

CHEMIN_BDD = "data/tournoi.db"
CHEMIN_SCHEMA = "data/schema.sql"


def creer_bdd():
    os.makedirs(os.path.dirname(CHEMIN_BDD), exist_ok=True)

    with open(CHEMIN_SCHEMA, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = sqlite3.connect(CHEMIN_BDD)
    try:
        conn.executescript(schema_sql)

        # Comptes par défaut (identiques à gestion_auth.py)
        for username, mdp, role in [("admin", "admin123", "organisateur"), ("comite", "comite123", "comite")]:
            salt = os.urandom(16)
            password_hash = hashlib.pbkdf2_hmac("sha256", mdp.encode("utf-8"), salt, 100_000)
            conn.execute(
                "INSERT OR IGNORE INTO utilisateurs (username, password_hash, salt, role) VALUES (?, ?, ?, ?)",
                (username, password_hash, salt, role)
            )
        conn.commit()
        print(f"Base créée avec succès : {CHEMIN_BDD}")
    finally:
        conn.close()


if __name__ == "__main__":
    creer_bdd()