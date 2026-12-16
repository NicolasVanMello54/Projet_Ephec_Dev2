"""
Accès à la base SQLite du tournoi.

C'est la SEULE classe du projet qui contient du SQL : Tournoi, Tableau, Poule et Match
restent indépendants de la base. L'interface appelle ces méthodes après chaque action réussie.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DOSSIER_DATA = Path(__file__).resolve().parent.parent / "data"

# Tables du tournoi (sans la table utilisateurs, qui garde les comptes)
TABLES_TOURNOI = ["set_match", "participation", "match", "inscription", "poule",
                  "table_jeu", "tableau", "joueur", "club"]


class BaseDeDonnees:
    """Regroupe toutes les requêtes SQL du tournoi."""

    def __init__(self, chemin_bdd=DOSSIER_DATA / "tournoi.db", chemin_schema=DOSSIER_DATA / "schema.sql"):
        self.__chemin_bdd = str(chemin_bdd)
        schema = Path(chemin_schema).read_text(encoding="utf-8")
        with self._connexion() as conn:
            self._supprimer_ancien_schema(conn)
            conn.executescript(schema)

    @contextmanager
    def _connexion(self):
        """Ouvre une connexion, valide (commit) si tout va bien, annule tout (rollback) sinon, puis ferme."""
        conn = sqlite3.connect(self.__chemin_bdd)
        conn.row_factory = sqlite3.Row            # lignes lisibles par nom de colonne : ligne["nom"]
        conn.execute("PRAGMA foreign_keys = ON")    # SQLite l'oublie à chaque connexion : à remettre à chaque fois
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _supprimer_ancien_schema(conn):
        """Une ancienne base (poule sans tableau_id) ne peut pas recevoir les nouvelles colonnes :
        CREATE TABLE IF NOT EXISTS ne modifie pas une table existante. On supprime alors les tables
        du tournoi (pas les comptes utilisateurs) pour les recréer."""
        colonnes = [ligne["name"] for ligne in conn.execute("PRAGMA table_info(poule)")]
        if colonnes and "tableau_id" not in colonnes:
            conn.execute("PRAGMA foreign_keys = OFF")
            for table in TABLES_TOURNOI:
                conn.execute(f"DROP TABLE IF EXISTS {table}")
            conn.execute("PRAGMA foreign_keys = ON")

    # ------------------------------------------------------------------ outils internes

    @staticmethod
    def _id_club(conn, nom):
        conn.execute("INSERT OR IGNORE INTO club (nom) VALUES (?)", (nom,))
        return conn.execute("SELECT id FROM club WHERE nom = ?", (nom,)).fetchone()["id"]

    @staticmethod
    def _id_tableau(conn, nom_tableau):
        ligne = conn.execute("SELECT id FROM tableau WHERE nom = ?", (nom_tableau,)).fetchone()
        if ligne is None:
            raise ValueError(f"Le tableau '{nom_tableau}' n'existe pas dans la base.")
        return ligne["id"]

    @staticmethod
    def _id_inscription(conn, licence, nom_tableau):
        ligne = conn.execute(
            """SELECT i.id FROM inscription i JOIN tableau t ON t.id = i.tableau_id
               WHERE i.licence = ? AND t.nom = ?""", (str(licence), nom_tableau)).fetchone()
        if ligne is None:
            raise ValueError(f"Aucune inscription de la licence {licence} dans {nom_tableau}.")
        return ligne["id"]

    @classmethod
    def _inserer_joueur(cls, conn, joueur):
        conn.execute(
            """INSERT INTO joueur (licence, nom, prenom, date_naissance, classement, club_id)
               VALUES (?, ?, ?, ?, ?, ?)
               ON CONFLICT(licence) DO UPDATE SET
                   nom = excluded.nom, prenom = excluded.prenom,
                   date_naissance = excluded.date_naissance,
                   classement = excluded.classement, club_id = excluded.club_id""",
            (str(joueur.numero_de_licence), joueur.nom, joueur.prenom,
             str(joueur.date_naissance), joueur.classement, cls._id_club(conn, joueur.club)))

    @classmethod
    def _inserer_match(cls, conn, match, nom_tableau, poule_id=None):
        """Insère (ou remplace) un match, ses deux joueurs et ses sets."""
        conn.execute("INSERT OR REPLACE INTO match (id, poule_id, phase, statut) VALUES (?, ?, ?, ?)",
                     (match.identifiant, poule_id, match.phase, match.statut))
        for cote, joueur in ((1, match.joueur1), (2, match.joueur2)):
            conn.execute("INSERT OR REPLACE INTO participation (match_id, cote, inscription_id) VALUES (?, ?, ?)",
                         (match.identifiant, cote, cls._id_inscription(conn, joueur.numero_de_licence, nom_tableau)))
        conn.execute("DELETE FROM set_match WHERE match_id = ?", (match.identifiant,))
        conn.executemany("INSERT INTO set_match (match_id, numero, points1, points2) VALUES (?, ?, ?, ?)",
                         [(match.identifiant, i, s.point1, s.point2) for i, s in enumerate(match.sets, start=1)])

    # ------------------------------------------------------------------ INSERT / UPDATE

    def ajouter_joueur(self, joueur):
        """Insère un joueur, ou met à jour ses informations si sa licence existe déjà."""
        with self._connexion() as conn:
            self._inserer_joueur(conn, joueur)

    def inscrire(self, licence, nom_tableau, date_reception, paye=False):
        """Inscrit un joueur dans un tableau et renvoie l'id de l'inscription."""
        with self._connexion() as conn:
            curseur = conn.execute(
                "INSERT INTO inscription (licence, tableau_id, date_reception, paye) VALUES (?, ?, ?, ?)",
                (str(licence), self._id_tableau(conn, nom_tableau), date_reception, int(paye)))
            return curseur.lastrowid

    def enregistrer_joueurs_et_inscriptions(self, tournoi):
        """Après l'import Excel : enregistre tous les joueurs et leurs inscriptions en UNE transaction."""
        with self._connexion() as conn:
            for joueur in tournoi.recup_tous_les_joueurs():
                self._inserer_joueur(conn, joueur)
            for tableau in tournoi.tableaux:
                tableau_id = self._id_tableau(conn, tableau.nom)
                for inscription in tableau.inscriptions:
                    joueur = inscription.joueur
                    paye = int(joueur.statut_financier == "Payé")
                    conn.execute(
                        """INSERT INTO inscription (licence, tableau_id, date_reception, paye, abandon)
                           VALUES (?, ?, ?, ?, ?)
                           ON CONFLICT(licence, tableau_id) DO UPDATE SET
                               paye = excluded.paye, abandon = excluded.abandon""",
                        (str(joueur.numero_de_licence), tableau_id,
                         inscription.date_reception.isoformat(), paye, int(inscription.abandon)))

    def enregistrer_poules(self, nom_tableau, poules):
        """Remplace toutes les poules d'un tableau (et leurs matchs) par celles qu'on vient de générer."""
        with self._connexion() as conn:
            tableau_id = self._id_tableau(conn, nom_tableau)
            # De nouvelles poules annulent aussi l'ancienne phase finale du tableau (matchs sans poule)
            conn.execute(
                """DELETE FROM match WHERE poule_id IS NULL AND id IN (
                       SELECT p.match_id FROM participation p
                       JOIN inscription i ON i.id = p.inscription_id
                       WHERE i.tableau_id = ?)""", (tableau_id,))
            conn.execute("UPDATE inscription SET poule_id = NULL WHERE tableau_id = ?", (tableau_id,))
            conn.execute("DELETE FROM poule WHERE tableau_id = ?", (tableau_id,))   # ses matchs partent aussi (CASCADE)
            for numero, poule in enumerate(poules, start=1):
                poule_id = conn.execute("INSERT INTO poule (tableau_id, nom, numero) VALUES (?, ?, ?)",
                                        (tableau_id, poule.nom, numero)).lastrowid
                for joueur in poule.joueurs:
                    conn.execute("UPDATE inscription SET poule_id = ? WHERE licence = ? AND tableau_id = ?",
                                 (poule_id, str(joueur.numero_de_licence), tableau_id))
                for match in poule.matchs:
                    self._inserer_match(conn, match, nom_tableau, poule_id)

    def sauvegarder_match(self, match, nom_tableau):
        """Après une saisie de score ou un forfait : met à jour le statut et les sets du match."""
        with self._connexion() as conn:
            ligne = conn.execute("SELECT poule_id FROM match WHERE id = ?", (match.identifiant,)).fetchone()
            self._inserer_match(conn, match, nom_tableau, ligne["poule_id"] if ligne else None)

    def attribuer_table(self, id_match, numero_table):
        with self._connexion() as conn:
            conn.execute("UPDATE match SET numero_table = ? WHERE id = ?", (numero_table, id_match))

    def declarer_abandon(self, licence, nom_tableau):
        with self._connexion() as conn:
            conn.execute("UPDATE inscription SET abandon = 1 WHERE id = ?",
                         (self._id_inscription(conn, licence, nom_tableau),))

    def marquer_paye(self, licence, nom_tableau):
        """Marque payée l'inscription d'un joueur dans un tableau. Renvoie True si elle existait."""
        with self._connexion() as conn:
            curseur = conn.execute(
                """UPDATE inscription SET paye = 1
                   WHERE licence = ? AND tableau_id = (SELECT id FROM tableau WHERE nom = ?)""",
                (str(licence), nom_tableau))
            return curseur.rowcount == 1

    def marquer_paye_partout(self, licence):
        """Le paiement est géré par joueur dans l'application : on marque toutes ses inscriptions."""
        with self._connexion() as conn:
            return conn.execute("UPDATE inscription SET paye = 1 WHERE licence = ?", (str(licence),)).rowcount

    # ------------------------------------------------------------------ SELECT

    def recup_joueurs(self):
        """Renvoie tous les joueurs avec le nom de leur club."""
        with self._connexion() as conn:
            return conn.execute(
                """SELECT j.licence, j.nom, j.prenom, j.classement, c.nom AS club
                   FROM joueur j JOIN club c ON c.id = j.club_id
                   ORDER BY j.nom, j.prenom""").fetchall()

    def recup_inscrits(self, nom_tableau):
        """Renvoie les inscrits d'un tableau, avec leur statut de paiement."""
        with self._connexion() as conn:
            return conn.execute(
                """SELECT i.id, j.licence, j.nom, j.prenom, i.paye, i.abandon
                   FROM inscription i
                   JOIN joueur j  ON j.licence = i.licence
                   JOIN tableau t ON t.id = i.tableau_id
                   WHERE t.nom = ? ORDER BY i.date_reception, j.nom""", (nom_tableau,)).fetchall()

    def recup_poules(self, nom_tableau):
        """Renvoie {nom de poule: [licences]} pour un tableau."""
        with self._connexion() as conn:
            lignes = conn.execute(
                """SELECT p.nom, i.licence FROM poule p
                   JOIN tableau t ON t.id = p.tableau_id
                   LEFT JOIN inscription i ON i.poule_id = p.id
                   WHERE t.nom = ? ORDER BY p.numero, i.licence""", (nom_tableau,)).fetchall()
        poules = {}
        for ligne in lignes:
            poules.setdefault(ligne["nom"], [])
            if ligne["licence"] is not None:
                poules[ligne["nom"]].append(ligne["licence"])
        return poules

    def recup_matchs(self, nom_poule):
        """Renvoie les matchs d'une poule : id, statut, table et licences des deux joueurs."""
        with self._connexion() as conn:
            return conn.execute(
                """SELECT m.id, m.statut, m.numero_table,
                          i1.licence AS licence1, i2.licence AS licence2
                   FROM match m
                   JOIN poule p ON p.id = m.poule_id
                   JOIN participation p1 ON p1.match_id = m.id AND p1.cote = 1
                   JOIN participation p2 ON p2.match_id = m.id AND p2.cote = 2
                   JOIN inscription i1 ON i1.id = p1.inscription_id
                   JOIN inscription i2 ON i2.id = p2.inscription_id
                   WHERE p.nom = ?""", (nom_poule,)).fetchall()

    def recup_sets(self, id_match):
        """Renvoie les sets d'un match : [(points1, points2), ...]."""
        with self._connexion() as conn:
            return [(ligne["points1"], ligne["points2"]) for ligne in conn.execute(
                "SELECT points1, points2 FROM set_match WHERE match_id = ? ORDER BY numero", (id_match,))]

    # ------------------------------------------------------------------ DELETE

    def supprimer_joueur(self, licence):
        """Supprime un joueur ; ses inscriptions partent avec lui (ON DELETE CASCADE)."""
        with self._connexion() as conn:
            conn.execute("DELETE FROM joueur WHERE licence = ?", (str(licence),))