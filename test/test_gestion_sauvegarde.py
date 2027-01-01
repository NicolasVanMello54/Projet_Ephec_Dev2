"""Tests de la sauvegarde du tournoi en JSON (Tournoi.vers_dict / depuis_dict) et des copies de sécurité."""
import os
import tempfile
import unittest

from libs.gestion_sauvegarde import GestionSauvegardes
from libs.tournoi import Tournoi
from test.outils import ORGANISATEUR, SETS_J1_GAGNE, creer_joueur, creer_tournoi


class TestSauvegardeTournoi(unittest.TestCase):

    def setUp(self):
        self.dossier_temp = tempfile.TemporaryDirectory()
        dossier = self.dossier_temp.name
        self.chemin = os.path.join(dossier, "tournoi.json")
        self.sauvegardes = GestionSauvegardes(self.chemin, os.path.join(dossier, "sauvegardes"))

        # 16 joueurs payés dans "Intermédiaires" (4 poules de 4) + 1 non payé
        joueurs = [creer_joueur(1000 + i, nom=f"Nom{i}", prenom=f"Prenom{i}", classement=f"C{i % 6}")
                   for i in range(16)]
        joueurs.append(creer_joueur(2000, nom="Retard", paye=False))
        self.tournoi = creer_tournoi(joueurs)
        self.tournoi.generer_poules(4, nom_tableau="Intermédiaires")
        self.tableau = self.tournoi.recup_tableau("Intermédiaires")

    def tearDown(self):
        self.dossier_temp.cleanup()

    def _recharger(self, tirages=None):
        self.sauvegardes.sauvegarder(self.tournoi, tirages or {}, "data/joueurs.xlsx")
        return self.sauvegardes.charger(utilisateur=ORGANISATEUR)

    def test_joueurs_et_paiements_retrouves(self):
        self.tournoi.recup_joueur_licence("2000").valider_paiement()
        tournoi, _, fichier = self._recharger()

        self.assertEqual(len(tournoi.recup_tous_les_joueurs()), 17)
        self.assertEqual(tournoi.recup_joueur_licence("2000").statut_financier, "Payé")
        self.assertEqual(fichier, "data/joueurs.xlsx")

    def test_poules_scores_et_forfait_retrouves(self):
        poule = self.tableau.poules[0]
        poule.matchs[0].definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        poule.matchs[1].enregistrer_forfait(poule.matchs[1].joueur2, ORGANISATEUR)

        tournoi, _, _ = self._recharger()
        poule_rechargee = tournoi.recup_tableau("Intermédiaires").poules[0]

        self.assertEqual([j.numero_de_licence for j in poule_rechargee.joueurs],
                         [j.numero_de_licence for j in poule.joueurs])
        self.assertEqual([(m.statut, m.scores_sets) for m in poule_rechargee.matchs],
                         [(m.statut, m.scores_sets) for m in poule.matchs])

    def test_abandon_et_table_retrouves(self):
        poule = self.tableau.poules[0]
        match_libre = poule.matchs[-1]
        self.tournoi.gestion_tables.attribuer_match(3, match_libre, ORGANISATEUR)
        poule.declarer_abandon(poule.joueurs[0], ORGANISATEUR)

        tournoi, _, _ = self._recharger()
        poule_rechargee = tournoi.recup_tableau("Intermédiaires").poules[0]

        self.assertEqual(poule_rechargee.joueurs_abandonnes, poule.joueurs_abandonnes)
        match_recharge = next(m for m in poule_rechargee.matchs if m.identifiant == match_libre.identifiant)
        self.assertEqual(tournoi.gestion_tables.recuperer_table_match(match_recharge), 3)

    def test_phase_finale_retrouvee_et_continue(self):
        for poule in self.tableau.poules:
            for match in poule.matchs:
                match.definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        phase = self.tournoi.generer_phase_finale("Intermédiaires")
        phase.enregistrer_score(0, 0, SETS_J1_GAGNE, ORGANISATEUR)

        tournoi, _, _ = self._recharger()
        phase_rechargee = tournoi.recup_tableau("Intermédiaires").phase_finale

        self.assertEqual(phase_rechargee.afficher_arbre_texte(), phase.afficher_arbre_texte())
        phase_rechargee.enregistrer_score(0, 1, SETS_J1_GAGNE, ORGANISATEUR)   # on peut continuer à jouer
        self.assertTrue(phase_rechargee.tours[0][1].match.est_termine)

    def test_tirages_manuels_retrouves(self):
        tirages = {"Intermédiaires": {"Intermédiaires - Poule 1": {("1000", "1001"): ["1001", "1000"]}}}
        _, tirages_recharges, _ = self._recharger(tirages)
        self.assertEqual(tirages_recharges, tirages)

    def test_tournoi_charger_lit_aussi_le_fichier(self):
        # Le fichier reste lisible par Tournoi.charger (utilisé par la TUI)
        self.sauvegardes.sauvegarder(self.tournoi)
        tournoi = Tournoi.charger(self.chemin)
        self.assertEqual(len(tournoi.recup_tous_les_joueurs()), 17)

    def test_fichier_abime_leve_value_error(self):
        with open(self.chemin, "w", encoding="utf-8") as fichier:
            fichier.write("{ pas du json")
        with self.assertRaises(ValueError):
            self.sauvegardes.charger()

    def test_fichier_absent_leve_value_error(self):
        with self.assertRaises(ValueError):
            self.sauvegardes.charger()


class TestCopiesDeSecurite(unittest.TestCase):

    def setUp(self):
        self.dossier_temp = tempfile.TemporaryDirectory()
        dossier = self.dossier_temp.name
        self.sauvegardes = GestionSauvegardes(os.path.join(dossier, "tournoi.json"),
                                              os.path.join(dossier, "sauvegardes"))
        joueurs = [creer_joueur(i, nom=f"Nom{i}", classement=f"C{i}") for i in range(6)]
        self.tournoi = creer_tournoi(joueurs)
        self.tournoi.generer_poules(3, nom_tableau="Intermédiaires")

    def tearDown(self):
        self.dossier_temp.cleanup()

    def test_version_precedente_gardee_dans_bak(self):
        self.sauvegardes.sauvegarder(self.tournoi)
        self.assertFalse(os.path.exists(self.sauvegardes.chemin_precedent))

        self.tournoi.recup_tableau("Intermédiaires").poules[0].matchs[0].definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        self.sauvegardes.sauvegarder(self.tournoi)

        tournoi_avant, _, _ = self.sauvegardes.charger(self.sauvegardes.chemin_precedent)
        self.assertEqual(tournoi_avant.recup_tableau("Intermédiaires").poules[0].matchs[0].statut, "À jouer")

    def test_archiver_garde_l_ancien_tournoi(self):
        self.sauvegardes.sauvegarder(self.tournoi)
        archive = self.sauvegardes.archiver()

        self.assertFalse(self.sauvegardes.existe())
        self.assertTrue(os.path.exists(archive))
        archives = self.sauvegardes.lister_archives()
        self.assertEqual(len(archives), 1)
        self.assertEqual(archives[0]["nb_joueurs"], 6)

        tournoi, _, _ = self.sauvegardes.charger(archive)
        self.assertEqual(len(tournoi.recup_tableau("Intermédiaires").poules), 2)

    def test_archiver_sans_tournoi_ne_fait_rien(self):
        self.assertIsNone(self.sauvegardes.archiver())

    def test_nombre_d_archives_limite(self):
        self.sauvegardes.NB_ARCHIVES_MAX = 3
        for _ in range(5):
            self.sauvegardes.sauvegarder(self.tournoi)
            self.sauvegardes.archiver()
        self.assertEqual(len(self.sauvegardes.lister_archives()), 3)

    def test_archive_garde_la_raison_et_ou_on_en_etait(self):
        self.tournoi.recup_tableau("Intermédiaires").poules[0].matchs[0].definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        self.sauvegardes.sauvegarder(self.tournoi)

        archive = self.sauvegardes.archiver("avant_restauration", "Avant la restauration")

        self.assertTrue(os.path.basename(archive).startswith("avant_restauration_"))
        resume = self.sauvegardes.lister_archives()[0]
        self.assertEqual(resume["raison"], "Avant la restauration")
        self.assertIn("Intermédiaires : 2 poule(s), 1/6 match(s) joué(s)", resume["etat"])
        self.assertIn("Jeunes : inscriptions (0 inscrit(s))", resume["etat"])

    def test_etat_phase_finale_en_cours(self):
        tableau = self.tournoi.recup_tableau("Intermédiaires")
        for poule in tableau.poules:
            for match in poule.matchs:
                match.definir_score(SETS_J1_GAGNE, ORGANISATEUR)
        self.tournoi.generer_phase_finale("Intermédiaires")
        self.sauvegardes.sauvegarder(self.tournoi)

        resume = self.sauvegardes.resumer(self.sauvegardes.chemin)

        self.assertIsNone(resume["raison"])
        self.assertIn("Intermédiaires : phase finale, Demi-finale", resume["etat"])

    def test_fichier_illisible_archive_tel_quel(self):
        with open(self.sauvegardes.chemin, "w", encoding="utf-8") as fichier:
            fichier.write("{abîmé")

        archive = self.sauvegardes.archiver("tournoi_illisible", "Illisible")

        with open(archive, encoding="utf-8") as fichier:
            self.assertEqual(fichier.read(), "{abîmé")
        self.assertFalse(self.sauvegardes.lister_archives()[0]["lisible"])


if __name__ == "__main__":
    unittest.main()
