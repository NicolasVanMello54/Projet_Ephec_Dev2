import unittest
from libs.joueur import Joueur
from libs.poule import Poule
from libs.phase_finale import PhaseFinale
from libs.tournoi import Tournoi
from libs.security.utilisateur import Utilisateur
from libs.exceptions import PermissionRefuseeError


class TestPhaseFinale(unittest.TestCase):

    def setUp(self):
        self.orga = Utilisateur("admin", "organisateur")
        self.comite = Utilisateur("comite", "comite")
        self.score_3_0 = [(11, 5), (11, 6), (11, 4)]

    def _poule_finie(self, nom, class_1er, class_2e):
        # Crée une poule de 3 joueurs où j1 finit 1er et j2 finit 2e
        j1 = Joueur(f"Prem_{nom}", "Alex", f"L1_{nom}", "TTC", class_1er, "2000-01-01", "Confirmes")
        j2 = Joueur(f"Deux_{nom}", "Sam", f"L2_{nom}", "TTC", class_2e, "2000-01-01", "Confirmes")
        j3 = Joueur(f"Trois_{nom}", "Leo", f"L3_{nom}", "TTC", "NC", "2000-01-01", "Confirmes")

        poule = Poule(nom, [j1, j2, j3])
        for match in poule.matchs:
            match.definir_score(self.score_3_0)
        return poule, j1, j2

    def test_blocage_si_poule_non_finie(self):
        j1 = Joueur("A", "A", "1", "TTC", "B2", "2000-01-01", "Confirmes")
        j2 = Joueur("B", "B", "2", "TTC", "C2", "2000-01-01", "Confirmes")
        j3 = Joueur("C", "C", "3", "TTC", "D2", "2000-01-01", "Confirmes")
        poule = Poule("P1", [j1, j2, j3])

        with self.assertRaises(ValueError):
            PhaseFinale([poule])

    def test_permission_organisateur(self):
        tournoi = Tournoi(utilisateur=self.comite)
        tournoi.poules = [self._poule_finie("P1", "B2", "C4")[0], self._poule_finie("P2", "B4", "C6")[0]]

        with self.assertRaises(PermissionRefuseeError):
            tournoi.generer_phase_finale()

    def test_bye_et_taille_tableau(self):
        # 6 poules = 12 qualifiés -> tableau de 16 avec 4 BYE pour les meilleurs 1ers (CA-07.1)
        p1, prem1, _ = self._poule_finie("P1", "A10", "C4")
        p2, prem2, _ = self._poule_finie("P2", "B2", "C6")
        p3, prem3, _ = self._poule_finie("P3", "B10", "D2")
        p4, prem4, _ = self._poule_finie("P4", "C4", "D4")
        p5, prem5, _ = self._poule_finie("P5", "D2", "E2")
        p6, prem6, _ = self._poule_finie("P6", "E6", "NC")

        phase = PhaseFinale([p1, p2, p3, p4, p5, p6])
        byes = [c.joueur1 for c in phase.tours[0] if c.est_bye]

        self.assertEqual(phase.taille, 16)
        self.assertEqual(len(byes), 4)
        self.assertIn(prem1, byes)
        self.assertIn(prem2, byes)
        self.assertIn(prem3, byes)
        self.assertIn(prem4, byes)
        self.assertNotIn(prem5, byes)

    def test_separation_meme_poule(self):
        # RM-10 : le 1er et le 2e d'une poule ne sont pas dans la même moitié
        p1, prem1, deux1 = self._poule_finie("P1", "A10", "C4")
        p2, prem2, deux2 = self._poule_finie("P2", "B2", "C6")
        p3, prem3, deux3 = self._poule_finie("P3", "C2", "D2")
        p4, prem4, deux4 = self._poule_finie("P4", "D4", "E2")

        phase = PhaseFinale([p1, p2, p3, p4])
        tour1 = phase.tours[0]
        haut = [j for c in tour1[:2] for j in (c.joueur1, c.joueur2)]
        bas = [j for c in tour1[2:] for j in (c.joueur1, c.joueur2)]

        for prem, deux in [(prem1, deux1), (prem2, deux2), (prem3, deux3), (prem4, deux4)]:
            self.assertTrue((prem in haut and deux in bas) or (prem in bas and deux in haut))

    def test_progression_jusqua_finale(self):
        # EF-07.3 : les vainqueurs montent jusqu'au gagnant final
        poules = [self._poule_finie(f"P{i}", "B4", "C4")[0] for i in range(4)]
        phase = PhaseFinale(poules)

        for i in range(4):
            phase.enregistrer_score(0, i, self.score_3_0, self.comite)  # 1/4
        for i in range(2):
            phase.enregistrer_score(1, i, self.score_3_0, self.comite)  # 1/2

        gagnant_attendu = phase.tours[2][0].joueur1
        phase.enregistrer_score(2, 0, self.score_3_0, self.comite)      # Finale

        self.assertEqual(phase.get_vainqueur_tournoi(), gagnant_attendu)


if __name__ == "__main__":
    unittest.main()