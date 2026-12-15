import unittest

from libs.joueur import Joueur
from libs.match import Match
from libs.poule import Poule
from libs.tournoi import Tournoi
from libs.exceptions import PaiementRequisError
from libs.gestion_tables import GestionTables
from libs.security.utilisateur import Utilisateur




class TestDeterminerVainqueur(unittest.TestCase):

    def setUp(self):
        #Valeurs de tests pour une poule de 3 joueurs (et donc 3 matchs).
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Simple")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.poule = Poule("Poule 1", [self.j1, self.j2, self.j3])

    def test_vainqueur_unique_annonce_gagnant(self):
        #J1 a 2 victoires, J2 en une, J3 aucune
        self.poule.matchs[0].definir_score(3, 1) #J1 vs J2,
        self.poule.matchs[1].definir_score(3, 0) #J1 vs J3
        self.poule.matchs[2].definir_score(3, 2) # J2 vs J3

        resultat = self.poule.determiner_vainqueur()

        # On est censé obtenir cet affichage en console
        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 2 victoire(s)\n"
            "Alice Martin a 1 victoire(s)\n"
            "Luc Bernard a 0 victoire(s)\n"
            "Le vainqueur de la Poule 1 est : Jean Dupont\n"
        )
        self.assertEqual(resultat, attendu)

    def test_egalite_victoires_annonce_partage(self):
        # Et si chacun était à égalité en terme de nombre de victoires
        self.poule.matchs[0].definir_score(3, 0)  # J1 bat J2
        self.poule.matchs[1].definir_score(1, 3)  # J3 bat J1
        self.poule.matchs[2].definir_score(3, 2)  # J2 bat J3

        resultat = self.poule.determiner_vainqueur()

        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 1 victoire(s)\n"
            "Alice Martin a 1 victoire(s)\n"
            "Luc Bernard a 1 victoire(s)\n"
            "Il y a un partage de première place dans la Poule 1 entre : "
            "Jean Dupont, Alice Martin, Luc Bernard. Il faudra faire un départage.\n"
        )
        self.assertEqual(resultat, attendu)

    def test_aucun_match_joue_annonce_partage(self):
        # Et si les scores étiaient restés à None

        resultat = self.poule.determiner_vainqueur()

        attendu = (
            "\nPoule 1 :\n"
            "Jean Dupont a 0 victoire(s)\n"
            "Alice Martin a 0 victoire(s)\n"
            "Luc Bernard a 0 victoire(s)\n"
            "Il y a un partage de première place dans la Poule 1 entre : "
            "Jean Dupont, Alice Martin, Luc Bernard. Il faudra faire un départage.\n"
        )
        self.assertEqual(resultat, attendu)

    def test_matchs_partiellement_joues_vainqueur_unique(self):
        # Et si pas tous les matchs étaient joués
        self.poule.matchs[0].definir_score(0, 3)

        resultat = self.poule.determiner_vainqueur()

        self.assertIn("Alice Martin a 1 victoire(s)", resultat)
        self.assertIn("Le vainqueur de la Poule 1 est : Alice Martin", resultat)




class TestCreerMatchs(unittest.TestCase):

    def setUp(self):
        # On crée 4 joueurs de base pour tester différentes tailles de poules
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Simple")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")
        self.j4 = Joueur("Petit", "Emma", "456789", "Club C", "C0", "2001-07-03", "Simple")

    def test_creer_matchs_2_joueurs_cree_1_match(self):
        # Avec 2 joueurs, il ne doit y avoir qu'un seul match créé
        poule = Poule("Poule 1", [self.j1, self.j2])

        self.assertEqual(len(poule.matchs), 1)
        self.assertIsInstance(poule.matchs[0], Match)
        self.assertEqual(poule.matchs[0].joueur1, self.j1)
        self.assertEqual(poule.matchs[0].joueur2, self.j2)
        self.assertEqual(poule.matchs[0].poule, "Poule 1")

    def test_creer_matchs_3_joueurs_cree_3_matchs(self):
        # Avec 3 joueurs, tout le monde doit s'affronter (3 matchs au total)
        poule = Poule("Poule A", [self.j1, self.j2, self.j3])
        paires_obtenues = [(m.joueur1, m.joueur2) for m in poule.matchs]

        # On écrit les 3 rencontres attendues à la main
        paires_attendues = [
            (self.j1, self.j2),
            (self.j1, self.j3),
            (self.j2, self.j3),
        ]
        self.assertEqual(len(poule.matchs), 3)
        self.assertEqual(paires_obtenues, paires_attendues)

    def test_creer_matchs_4_joueurs_cree_6_matchs(self):
        # Avec 4 joueurs, on doit avoir 6 matchs en tout
        poule = Poule("Poule B", [self.j1, self.j2, self.j3, self.j4])

        self.assertEqual(len(poule.matchs), 6)

    def test_creer_matchs_moins_de_2_joueurs_liste_vide(self):
        # Et si la poule est vide ou n'a qu'un seul joueur, aucun match n'est possible
        poule_vide = Poule("Poule Vide", [])
        poule_un_joueur = Poule("Poule Solo", [self.j1])

        self.assertEqual(poule_vide.matchs, [])
        self.assertEqual(poule_un_joueur.matchs, [])

    def test_creer_matchs_reinitialise_liste_sans_doublons(self):
        # Si on rappelle creer_matchs() manuellement, ça ne doit pas doubler les matchs
        poule = Poule("Poule 1", [self.j1, self.j2, self.j3])
        poule.creer_matchs()

        self.assertEqual(len(poule.matchs), 3)


class TestRecupJoueursParTableau(unittest.TestCase):

    def setUp(self):
        # On prépare un tournoi avec 3 joueurs inscrits dans différents tableaux
        self.tournoi = Tournoi()
        self.j1 = Joueur("Dupont", "Jean", "123456", "Club A", "C2", "2000-05-15", "Simple")
        self.j2 = Joueur("Martin", "Alice", "234567", "Club B", "B4", "1998-11-20", "Double")
        self.j3 = Joueur("Bernard", "Luc", "345678", "Club A", "D0", "2002-01-10", "Simple")

        self.tournoi.ajouter_joueurs({
            "123456": self.j1,
            "234567": self.j2,
            "345678": self.j3,
        })

    def test_tableau_plusieurs_joueurs_renvoie_liste_joueurs(self):
        # On cherche le tableau "Simple" où il y a 2 joueurs
        resultat = self.tournoi.recup_joueurs_par_tableau("Simple")

        self.assertEqual(len(resultat), 2)
        self.assertIn(self.j1, resultat)
        self.assertIn(self.j3, resultat)

    def test_tableau_un_seul_joueur_renvoie_liste_un_element(self):
        # On cherche le tableau "Double" où il n'y a qu'Alice
        resultat = self.tournoi.recup_joueurs_par_tableau("Double")

        self.assertEqual(resultat, [self.j2])

    def test_tableau_inexistant_renvoie_liste_vide(self):
        # Et si on cherche un tableau qui n'existe pas
        resultat = self.tournoi.recup_joueurs_par_tableau("Vétéran")

        self.assertEqual(resultat, [])

    def test_casse_differente_renvoie_liste_vide(self):
        # Comme le code fait un "==" strict, "simple" en minuscule ne doit rien renvoyer
        resultat = self.tournoi.recup_joueurs_par_tableau("simple")

        self.assertEqual(resultat, [])

    def test_tournoi_vide_renvoie_liste_vide(self):
        # Et si le tournoi n'a aucun joueur inscrit
        tournoi_vide = Tournoi()
        resultat = tournoi_vide.recup_joueurs_par_tableau("Simple")

        self.assertEqual(resultat, [])

class TestStatutFinancierEtTables(unittest.TestCase):
    """Tests D-03, RM-17, EF-04.1, EF-04.2 et CA-04.1."""

    def test_statut_par_defaut_est_non_paye(self):
        joueur = Joueur("Dupont", "Jean", "111", "Club A", "C2", "2000-05-15", "Debutants")
        self.assertEqual(joueur.statut_financier, "Non payé")

    def test_montant_inscription_rm17(self):
        j_un = Joueur("Dupont", "Jean", "111", "Club A", "C2", "2000-05-15", "Debutants")
        j_deux = Joueur("Martin", "Alice", "222", "Club B", "B4", "1998-11-20", "Debutants, Doubles")
        j_vide = Joueur("Bernard", "Luc", "333", "Club A", "D0", "2002-01-10", "")

        self.assertEqual(j_un.montant_inscription, 8)
        self.assertEqual(j_deux.montant_inscription, 16)
        self.assertEqual(j_vide.montant_inscription, 0)

    def test_affichage_statut_financier_ef041(self):
        joueur = Joueur(
            "Moreau", "Romy", "84329", "Anvers TT", "C2",
            "2003-07-25", "Debutants", statut_financier="Non payé"
        )

        self.assertEqual(joueur.statut_financier, "Non payé")
        self.assertIn("Statut : Non payé (8 €)", str(joueur))

    def test_statut_financier_invalide_leve_value_error(self):
        with self.assertRaises(ValueError):
            Joueur(
                "Moreau", "Romy", "84329", "Anvers TT", "C2",
                "2003-07-25", "Debutants", statut_financier="En attente"
            )

    def test_attribuer_table_bloque_si_joueur_non_paye_ca041(self):
        j_paye = Joueur("Dupont", "Jean", "111", "Club A", "C2", "2000-05-15", "Debutants", statut_financier="Payé")
        j_non_paye = Joueur("Moreau", "Romy", "222", "Club B", "C2", "2003-07-25", "Debutants", statut_financier="Non payé")
        match = Match(j_paye, j_non_paye, "Poule 1")
        gestion = GestionTables([1, 2, 3])
        comite = Utilisateur("comite", "comite")

        with self.assertRaises(PaiementRequisError):
            gestion.attribuer_match(3, match, comite)

        self.assertTrue(gestion.table_est_libre(3))

    def test_valider_paiement_debloque_attribution_table(self):
        j_paye = Joueur("Dupont", "Jean", "111", "Club A", "C2", "2000-05-15", "Debutants", statut_financier="Payé")
        j_non_paye = Joueur("Moreau", "Romy", "222", "Club B", "C2", "2003-07-25", "Debutants", statut_financier="Non payé")
        match = Match(j_paye, j_non_paye, "Poule 1")
        gestion = GestionTables([1, 2, 3])
        comite = Utilisateur("comite", "comite")

        j_non_paye.valider_paiement()
        gestion.attribuer_match(3, match, comite)

        self.assertEqual(j_non_paye.statut_financier, "Payé")
        self.assertFalse(gestion.table_est_libre(3))


if __name__ == "__main__":
    unittest.main()
