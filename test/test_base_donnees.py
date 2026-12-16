import os
import sqlite3
import tempfile
import unittest

from libs.base_donnees import BaseDeDonnees
from libs.match import Match
from test.outils import COMITE, SETS_J1_GAGNE, creer_joueur, creer_tournoi


class TestBaseDeDonnees(unittest.TestCase):
    """Chaque test travaille sur une base neuve, dans un dossier temporaire."""

    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier.name, "test.db")
        self.bdd = BaseDeDonnees(self.chemin)

        self.j1 = creer_joueur("111", "Dupont", "Jean", classement="C2")
        self.j2 = creer_joueur("222", "Martin", "Alice", classement="C4")
        self.j3 = creer_joueur("333", "Bernard", "Luc", classement="C6")
        self.j4 = creer_joueur("444", "Petit", "Emma", classement="D0", paye=False)   # pas encore payé
        self.tournoi = creer_tournoi([self.j1, self.j2, self.j3, self.j4])
        self.bdd.enregistrer_joueurs_et_inscriptions(self.tournoi)

    def tearDown(self):
        self.dossier.cleanup()

    def _generer_et_enregistrer_poules(self):
        poules = self.tournoi.generer_poules(taille_poule=3)
        self.bdd.enregistrer_poules("Intermédiaires", poules)
        return poules[0]

    # ----- joueurs et inscriptions

    def test_import_enregistre_joueurs_et_inscriptions(self):
        self.assertEqual(len(self.bdd.recup_joueurs()), 4)
        inscrits = {ligne["licence"]: ligne["paye"] for ligne in self.bdd.recup_inscrits("Intermédiaires")}
        self.assertEqual(inscrits, {"111": 1, "222": 1, "333": 1, "444": 0})

    def test_reimporter_ne_cree_pas_de_doublons(self):
        self.bdd.enregistrer_joueurs_et_inscriptions(self.tournoi)

        self.assertEqual(len(self.bdd.recup_joueurs()), 4)
        self.assertEqual(len(self.bdd.recup_inscrits("Intermédiaires")), 4)

    def test_ajouter_joueur_existant_met_a_jour(self):
        self.bdd.ajouter_joueur(creer_joueur("111", "Dupond", "Jean"))

        noms = sorted(ligne["nom"] for ligne in self.bdd.recup_joueurs())
        self.assertEqual(noms, ["Bernard", "Dupond", "Martin", "Petit"])

    def test_inscription_en_double_refusee(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.bdd.inscrire("111", "Intermédiaires", "2026-12-01")

    def test_inscription_licence_inconnue_refusee(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.bdd.inscrire("999", "Intermédiaires", "2026-12-01")

    def test_paiement_marque_toutes_les_inscriptions(self):
        self.bdd.marquer_paye_partout("444")

        payes = {ligne["licence"]: ligne["paye"] for ligne in self.bdd.recup_inscrits("Intermédiaires")}
        self.assertEqual(payes["444"], 1)

    def test_supprimer_joueur_supprime_ses_inscriptions(self):
        self.bdd.supprimer_joueur("111")

        licences = [ligne["licence"] for ligne in self.bdd.recup_inscrits("Intermédiaires")]
        self.assertNotIn("111", licences)

    # ----- poules et matchs

    def test_enregistrer_poules_et_matchs(self):
        poule = self._generer_et_enregistrer_poules()

        # 444 n'a pas payé : il n'est dans aucune poule
        self.assertEqual(self.bdd.recup_poules("Intermédiaires"), {poule.nom: ["111", "222", "333"]})
        self.assertEqual(len(self.bdd.recup_matchs(poule.nom)), 3)

    def test_regenerer_poules_remplace_les_anciennes(self):
        self._generer_et_enregistrer_poules()
        poule = self._generer_et_enregistrer_poules()

        self.assertEqual(len(self.bdd.recup_poules("Intermédiaires")), 1)
        self.assertEqual({ligne["id"] for ligne in self.bdd.recup_matchs(poule.nom)},
                         {match.identifiant for match in poule.matchs})

    def test_sauvegarder_match_apres_score(self):
        poule = self._generer_et_enregistrer_poules()
        match = poule.matchs[0]
        match.definir_score(SETS_J1_GAGNE, COMITE)

        self.bdd.sauvegarder_match(match, "Intermédiaires")

        self.assertEqual(self.bdd.recup_sets(match.identifiant), SETS_J1_GAGNE)
        statuts = {ligne["id"]: ligne["statut"] for ligne in self.bdd.recup_matchs(poule.nom)}
        self.assertEqual(statuts[match.identifiant], "Terminé")

    def test_regenerer_poules_supprime_l_ancienne_phase_finale(self):
        self._generer_et_enregistrer_poules()
        match_final = Match(self.j1, self.j2, "Finale", phase="Élimination directe")
        match_final.definir_score(SETS_J1_GAGNE, COMITE)
        self.bdd.sauvegarder_match(match_final, "Intermédiaires")
        self.assertEqual(self.bdd.recup_sets(match_final.identifiant), SETS_J1_GAGNE)

        self._generer_et_enregistrer_poules()

        self.assertEqual(self.bdd.recup_sets(match_final.identifiant), [])

    def test_attribuer_table(self):
        match = self._generer_et_enregistrer_poules().matchs[0]

        self.bdd.attribuer_table(match.identifiant, 3)

        tables = {ligne["id"]: ligne["numero_table"] for ligne in self.bdd.recup_matchs(match.poule)}
        self.assertEqual(tables[match.identifiant], 3)

    def test_table_inexistante_refusee(self):
        match = self._generer_et_enregistrer_poules().matchs[0]

        with self.assertRaises(sqlite3.IntegrityError):
            self.bdd.attribuer_table(match.identifiant, 99)

    def test_declarer_abandon(self):
        self.bdd.declarer_abandon("333", "Intermédiaires")

        abandons = {ligne["licence"]: ligne["abandon"] for ligne in self.bdd.recup_inscrits("Intermédiaires")}
        self.assertEqual(abandons["333"], 1)

    def test_erreur_annule_toute_la_transaction(self):
        """Si une partie de l'enregistrement échoue, rien n'est écrit (rollback)."""
        poule = self._generer_et_enregistrer_poules()
        joueur_inconnu = creer_joueur("999")
        poule.joueurs.append(joueur_inconnu)
        poule.creer_matchs()          # des matchs contre un joueur non inscrit dans la base

        with self.assertRaises(ValueError):
            self.bdd.enregistrer_poules("Intermédiaires", [poule])

        # Les anciennes poules sont toujours là : la suppression a été annulée
        self.assertEqual(len(self.bdd.recup_poules("Intermédiaires")), 1)
        self.assertEqual(len(self.bdd.recup_poules("Intermédiaires")[poule.nom]), 3)

    # ----- mise à jour d'une ancienne base

    def test_ancienne_base_est_mise_a_jour(self):
        chemin = os.path.join(self.dossier.name, "ancienne.db")
        conn = sqlite3.connect(chemin)
        conn.execute("CREATE TABLE poule (id INTEGER PRIMARY KEY, numero INTEGER NOT NULL)")
        conn.execute("CREATE TABLE utilisateurs (id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, "
                     "password_hash BLOB NOT NULL, salt BLOB NOT NULL, role TEXT NOT NULL)")
        conn.execute("INSERT INTO utilisateurs (username, password_hash, salt, role) VALUES ('admin', x'00', x'00', 'organisateur')")
        conn.commit()
        conn.close()

        bdd = BaseDeDonnees(chemin)
        bdd.enregistrer_joueurs_et_inscriptions(self.tournoi)
        bdd.enregistrer_poules("Intermédiaires", self.tournoi.generer_poules(taille_poule=3))

        conn = sqlite3.connect(chemin)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM utilisateurs").fetchone()[0], 1)   # comptes gardés
        conn.close()


if __name__ == "__main__":
    unittest.main()