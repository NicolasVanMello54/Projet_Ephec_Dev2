
import unittest

from libs.match import Set, Match
from libs.gestion_tables import GestionTables
from libs.poule import Poule
from libs.joueur import Joueur
from libs.exceptions import PermissionRefuseeError
from libs.tournoi import Tournoi
from libs.exceptions import JoueurIntrouvable
from libs.tableau_final import TableauFinal



# --------------------------------------------------
# UTILISATEURS DE TEST
# --------------------------------------------------

class UtilisateurTest:
    """Simule un utilisateur connecté pour les tests."""

    def __init__(self, role):
        self.role = role

    def verifier_permission(self, role_requis):
        if role_requis == "organisateur" and self.role != "organisateur":
            raise PermissionRefuseeError("Permission refusée.")

        if role_requis == "comite" and self.role not in (
            "organisateur",
            "comite"
        ):
            raise PermissionRefuseeError("Permission refusée.")


COMITE = UtilisateurTest("comite")
ORGANISATEUR = UtilisateurTest("organisateur")


# --------------------------------------------------
# OUTILS DE TEST
# --------------------------------------------------

def creer_faux_joueur(nom):
    return type("Joueur", (), {"nom_complet": nom})()


def terminer_match(match, utilisateur=COMITE):
    """Termine un match avec une victoire 3-0 du joueur 1."""

    match.ajouter_set(11, 8, utilisateur)
    match.ajouter_set(11, 6, utilisateur)
    match.ajouter_set(11, 9, utilisateur)


def creer_joueur(nom, prenom, licence):
    return Joueur(
        nom,
        prenom,
        licence,
        "Club",
        "D0",
        "2000-05-10",
        "Adulte"
    )


# --------------------------------------------------
# TESTS DE LA CLASSE SET
# --------------------------------------------------

class TestSet(unittest.TestCase):

    def test_set_valide_11_8(self):
        set_test = Set(11, 8)

        self.assertEqual(set_test.point1, 11)
        self.assertEqual(set_test.point2, 8)

    def test_set_valide_11_9(self):
        set_test = Set(11, 9)

        self.assertEqual(set_test.gagnant_set(), 1)

    def test_set_valide_12_10(self):
        set_test = Set(12, 10)

        self.assertEqual(set_test.gagnant_set(), 1)

    def test_set_valide_10_12(self):
        set_test = Set(10, 12)

        self.assertEqual(set_test.gagnant_set(), 2)

    def test_set_invalide_11_10(self):
        with self.assertRaises(ValueError):
            Set(11, 10)

    def test_set_invalide_10_8(self):
        with self.assertRaises(ValueError):
            Set(10, 8)

    def test_set_invalide_score_negatif(self):
        with self.assertRaises(ValueError):
            Set(-1, 11)

    def test_set_invalide_egalite(self):
        with self.assertRaises(ValueError):
            Set(11, 11)

    def test_set_invalide_score_decimal(self):
        with self.assertRaises(ValueError):
            Set(11.5, 8)


# --------------------------------------------------
# TESTS DE LA CLASSE MATCH
# --------------------------------------------------

class TestMatch(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_faux_joueur("Amina")
        self.joueur2 = creer_faux_joueur("Sarah")
        self.match = Match(
            self.joueur1,
            self.joueur2,
            "Poule A"
        )

    def test_match_commence_sans_set(self):
        self.assertEqual(len(self.match.sets), 0)
        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 0)
        self.assertFalse(self.match.est_termine)
        self.assertEqual(self.match.statut, "À jouer")

    def test_identifiant_unique(self):
        autre_match = Match(
            self.joueur1,
            self.joueur2,
            "Poule A"
        )

        self.assertNotEqual(
            self.match.identifiant,
            autre_match.identifiant
        )

    def test_match_termine_apres_trois_sets(self):
        terminer_match(self.match)

        self.assertTrue(self.match.est_termine)
        self.assertEqual(self.match.score1, 3)
        self.assertEqual(self.match.score2, 0)
        self.assertEqual(
            self.match.get_vainqueur(),
            self.joueur1
        )
        self.assertEqual(self.match.statut, "Terminé")

    def test_impossible_ajouter_set_apres_fin_match(self):
        terminer_match(self.match)

        with self.assertRaises(ValueError):
            self.match.ajouter_set(11, 7, COMITE)

    def test_ajouter_set_sans_utilisateur(self):
        with self.assertRaises(PermissionRefuseeError):
            self.match.ajouter_set(11, 8, None)

    def test_forfait_joueur1(self):
        self.match.enregistrer_forfait(
            self.joueur1,
            ORGANISATEUR
        )

        self.assertTrue(self.match.est_termine)
        self.assertTrue(self.match.est_forfait)
        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 3)
        self.assertEqual(
            self.match.get_vainqueur(),
            self.joueur2
        )

        self.assertEqual(
            [(s.point1, s.point2) for s in self.match.sets],
            [(0, 11), (0, 11), (0, 11)]
        )

    def test_forfait_joueur2(self):
        self.match.enregistrer_forfait(
            self.joueur2,
            ORGANISATEUR
        )

        self.assertEqual(self.match.score1, 3)
        self.assertEqual(self.match.score2, 0)
        self.assertEqual(
            self.match.get_vainqueur(),
            self.joueur1
        )

        self.assertEqual(
            [(s.point1, s.point2) for s in self.match.sets],
            [(11, 0), (11, 0), (11, 0)]
        )

    def test_forfait_joueur_absent_du_match(self):
        joueur3 = creer_faux_joueur("Nadia")

        with self.assertRaises(ValueError):
            self.match.enregistrer_forfait(
                joueur3,
                ORGANISATEUR
            )

    def test_forfait_refuse_au_comite(self):
        with self.assertRaises(PermissionRefuseeError):
            self.match.enregistrer_forfait(
                self.joueur1,
                COMITE
            )

    def test_forfait_impossible_si_match_termine(self):
        terminer_match(self.match)

        with self.assertRaises(ValueError):
            self.match.enregistrer_forfait(
                self.joueur2,
                ORGANISATEUR
            )

    def test_definir_score(self):
        self.match.definir_score(
            [(11, 8), (9, 11), (11, 7), (11, 6)],
            COMITE
        )

        self.assertTrue(self.match.est_termine)
        self.assertEqual(self.match.score1, 3)
        self.assertEqual(self.match.score2, 1)

    def test_refuser_correction_par_comite(self):
        terminer_match(self.match)

        with self.assertRaises(PermissionRefuseeError):
            self.match.definir_score(
                [(8, 11), (8, 11), (8, 11)],
                COMITE
            )

    def test_autoriser_correction_par_organisateur(self):
        terminer_match(self.match)

        self.match.definir_score(
            [(8, 11), (8, 11), (8, 11)],
            ORGANISATEUR
        )

        self.assertEqual(self.match.score1, 0)
        self.assertEqual(self.match.score2, 3)
        self.assertEqual(
            self.match.get_vainqueur(),
            self.joueur2
        )

    def test_refuser_score_apres_trois_victoires(self):
        with self.assertRaises(ValueError):
            self.match.definir_score(
                [(11, 8), (11, 8), (11, 8), (11, 8)],
                COMITE
            )

    def test_annuler_match(self):
        self.match.ajouter_set(11, 8, COMITE)

        self.match.annuler(ORGANISATEUR)

        self.assertTrue(self.match.est_annule)
        self.assertTrue(self.match.est_termine)
        self.assertEqual(self.match.statut, "Abandon")
        self.assertEqual(len(self.match.sets), 0)
        self.assertIsNone(self.match.get_vainqueur())

    def test_annulation_refusee_au_comite(self):
        with self.assertRaises(PermissionRefuseeError):
            self.match.annuler(COMITE)


# --------------------------------------------------
# TESTS DE LA CLASSE GESTIONTABLES
# --------------------------------------------------

class TestGestionTables(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_faux_joueur("Amina")
        self.joueur2 = creer_faux_joueur("Sarah")

        self.match = Match(
            self.joueur1,
            self.joueur2,
            "Poule A"
        )

        self.gestion = GestionTables([1, 2])

    def test_table_libre_au_depart(self):
        self.assertTrue(self.gestion.table_est_libre(1))

    def test_attribuer_match_a_une_table(self):
        self.gestion.attribuer_match(
            1,
            self.match,
            COMITE
        )

        self.assertFalse(self.gestion.table_est_libre(1))

    def test_impossible_attribuer_deux_matchs_meme_table(self):
        joueur3 = creer_faux_joueur("Mariam")
        joueur4 = creer_faux_joueur("Fatou")

        match2 = Match(joueur3, joueur4, "Poule B")

        self.gestion.attribuer_match(
            1,
            self.match,
            COMITE
        )

        with self.assertRaises(ValueError):
            self.gestion.attribuer_match(
                1,
                match2,
                COMITE
            )

    def test_impossible_attribuer_meme_match_deux_fois(self):
        self.gestion.attribuer_match(
            1,
            self.match,
            COMITE
        )

        with self.assertRaises(ValueError):
            self.gestion.attribuer_match(
                2,
                self.match,
                COMITE
            )

    def test_impossible_liberer_table_avant_fin_match(self):
        self.gestion.attribuer_match(
            1,
            self.match,
            COMITE
        )

        with self.assertRaises(ValueError):
            self.gestion.liberer_table(1, COMITE)

    def test_liberer_table_apres_match_termine(self):
        self.gestion.attribuer_match(
            1,
            self.match,
            COMITE
        )

        terminer_match(self.match)

        self.gestion.liberer_table(1, COMITE)

        self.assertTrue(self.gestion.table_est_libre(1))

    def test_recuperer_table_match(self):
        self.gestion.attribuer_match(
            2,
            self.match,
            COMITE
        )

        self.assertEqual(
            self.gestion.recuperer_table_match(self.match),
            2
        )

    def test_attribution_sans_utilisateur(self):
        with self.assertRaises(PermissionRefuseeError):
            self.gestion.attribuer_match(
                1,
                self.match,
                None
            )

    def test_liberer_table_deja_libre(self):
        with self.assertRaises(ValueError):
            self.gestion.liberer_table(1, COMITE)


# --------------------------------------------------
# TESTS DE LA CLASSE POULE
# --------------------------------------------------

class TestPoule(unittest.TestCase):

    def setUp(self):
        self.alice = creer_joueur("Martin", "Alice", "111")
        self.bob = creer_joueur("Dupont", "Bob", "222")

        self.poule = Poule(
            "Poule A",
            [self.alice, self.bob]
        )

    def test_creation_matchs(self):
        self.assertEqual(len(self.poule.matchs), 1)

    def test_calculer_statistiques(self):
        match = self.poule.matchs[0]

        match.ajouter_set(11, 8, COMITE)
        match.ajouter_set(9, 11, COMITE)
        match.ajouter_set(11, 7, COMITE)
        match.ajouter_set(11, 9, COMITE)

        statistiques = self.poule.calculer_statistiques(
            [self.alice, self.bob]
        )

        self.assertEqual(
            statistiques["111"]["sets_gagnes"], 3
        )
        self.assertEqual(
            statistiques["111"]["sets_perdus"], 1
        )
        self.assertEqual(
            statistiques["111"]["points_gagnes"], 42
        )
        self.assertEqual(
            statistiques["111"]["points_perdus"], 35
        )

    def test_calculer_rapport_sets(self):
        statistiques = {
            "111": {
                "sets_gagnes": 6,
                "sets_perdus": 3
            },
            "222": {
                "sets_gagnes": 4,
                "sets_perdus": 4
            },
            "333": {
                "sets_gagnes": 3,
                "sets_perdus": 6
            }
        }

        rapports = self.poule.calculer_rapport_sets(
            statistiques
        )

        self.assertEqual(rapports["111"], 2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.5)

    def test_calculer_rapport_points(self):
        statistiques = {
            "111": {
                "points_gagnes": 120,
                "points_perdus": 100
            },
            "222": {
                "points_gagnes": 100,
                "points_perdus": 100
            },
            "333": {
                "points_gagnes": 80,
                "points_perdus": 100
            }
        }

        rapports = self.poule.calculer_rapport_points(
            statistiques
        )

        self.assertEqual(rapports["111"], 1.2)
        self.assertEqual(rapports["222"], 1)
        self.assertEqual(rapports["333"], 0.8)

    def test_classement_complet_de_deux_joueurs(self):
        match = self.poule.matchs[0]
        terminer_match(match)

        classement = self.poule.determiner_classement()

        self.assertEqual(len(classement), 2)
        self.assertEqual(classement[0], [self.alice])
        self.assertEqual(classement[1], [self.bob])

    def test_classement_indisponible_si_match_non_termine(self):
        with self.assertRaises(ValueError):
            self.poule.determiner_classement()

    def test_departage_confrontation_directe(self):
        clara = creer_joueur("Durand", "Clara", "333")
        david = creer_joueur("Petit", "David", "444")

        poule = Poule(
            "Poule A",
            [self.alice, self.bob, clara, david]
        )

        # Match 0 : Alice bat Bob.
        terminer_match(poule.matchs[0])

        # Match 1 : Alice bat Clara.
        terminer_match(poule.matchs[1])

        # Match 2 : David bat Alice.
        match = poule.matchs[2]
        match.ajouter_set(5, 11, COMITE)
        match.ajouter_set(5, 11, COMITE)
        match.ajouter_set(5, 11, COMITE)

        # Match 3 : Bob bat Clara.
        terminer_match(poule.matchs[3])

        # Match 4 : Bob bat David.
        terminer_match(poule.matchs[4])

        # Match 5 : Clara bat David.
        terminer_match(poule.matchs[5])

        resultat = poule.determiner_vainqueur()

        self.assertIn(
            "Après confrontation directe, Alice Martin est devant.",
            resultat
        )
    def creer_poule_avec_egalite_persistante(self):
        """Crée trois joueurs à égalité après tous les critères."""

        clara = creer_joueur("Durand", "Clara", "333")

        poule = Poule(
            "Poule Tirage",
            [self.alice, self.bob, clara]
        )

        # Alice bat Bob.
        terminer_match(poule.matchs[0])

        # Clara bat Alice.
        match = poule.matchs[1]
        match.ajouter_set(8, 11, COMITE)
        match.ajouter_set(6, 11, COMITE)
        match.ajouter_set(9, 11, COMITE)

        # Bob bat Clara.
        terminer_match(poule.matchs[2])

        return poule, clara

    def test_classement_egalite_sans_tirage_manuel(self):
        poule, clara = self.creer_poule_avec_egalite_persistante()

        classement = poule.determiner_classement()

        self.assertEqual(len(classement), 1)
        self.assertCountEqual(
            classement[0],
            [self.alice, self.bob, clara]
        )

    def test_classement_avec_tirage_manuel(self):
        poule, clara = self.creer_poule_avec_egalite_persistante()

        tirages = {
            ("111", "222", "333"): ["222", "333", "111"]
        }

        classement = poule.determiner_classement(
            tirages,
            ORGANISATEUR
        )

        self.assertEqual(classement[0], [self.bob])
        self.assertEqual(classement[1], [clara])
        self.assertEqual(classement[2], [self.alice])

    def test_classement_refuse_tirage_invalide(self):
        poule, clara = self.creer_poule_avec_egalite_persistante()

        tirages = {
            ("111", "222", "333"): ["222", "222", "111"]
        }

        with self.assertRaises(ValueError):
            poule.determiner_classement(
                tirages,
                ORGANISATEUR
            )

    def test_comite_ne_peut_pas_valider_tirage_manuel(self):
        poule, clara = self.creer_poule_avec_egalite_persistante()

        tirages = {
            ("111", "222", "333"): ["222", "333", "111"]
        }

        with self.assertRaises(PermissionRefuseeError):
            poule.determiner_classement(
                tirages,
                COMITE
            )

# --------------------------------------------------
# TESTS DE L'ABANDON D'UN JOUEUR
# --------------------------------------------------

class TestAbandonPoule(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_joueur("Martin", "Amina", "1001")
        self.joueur2 = creer_joueur("Diallo", "Sarah", "1002")
        self.joueur3 = creer_joueur("Camara", "Nadia", "1003")
        self.joueur4 = creer_joueur("Barry", "Fatou", "1004")

        self.poule = Poule(
            "Poule A",
            [
                self.joueur1,
                self.joueur2,
                self.joueur3,
                self.joueur4
            ]
        )

    def test_abandon_moins_de_la_moitie_des_matchs(self):
        # Amina joue un seul match sur les trois prévus.
        match_joue = next(
            match for match in self.poule.matchs
            if self.joueur1 in (match.joueur1, match.joueur2)
            and self.joueur2 in (match.joueur1, match.joueur2)
        )

        terminer_match(match_joue)

        self.poule.enregistrer_abandon(
            self.joueur1,
            ORGANISATEUR
        )

        # Tous les matchs d'Amina doivent être annulés.
        for match in self.poule.matchs:
            if self.joueur1 in (match.joueur1, match.joueur2):
                self.assertTrue(match.est_annule)

    def test_abandon_moitie_ou_plus_des_matchs(self):
        # Amina joue deux matchs sur les trois prévus.
        matchs_joueur = [
            match for match in self.poule.matchs
            if self.joueur1 in (match.joueur1, match.joueur2)
        ]

        terminer_match(matchs_joueur[0])
        terminer_match(matchs_joueur[1])

        self.poule.enregistrer_abandon(
            self.joueur1,
            ORGANISATEUR
        )

        # Les deux matchs déjà joués restent terminés.
        self.assertTrue(matchs_joueur[0].est_termine)
        self.assertTrue(matchs_joueur[1].est_termine)

        # Le dernier match est perdu par forfait.
        self.assertTrue(matchs_joueur[2].est_forfait)
        self.assertTrue(matchs_joueur[2].est_termine)

    def test_abandon_refuse_au_comite(self):
        with self.assertRaises(PermissionRefuseeError):
            self.poule.enregistrer_abandon(
                self.joueur1,
                COMITE
            )

    def test_abandon_refuse_pour_un_joueur_exterieur(self):
        joueur_exterieur = creer_joueur(
            "Keita",
            "Mariam",
            "1005"
        )

        with self.assertRaises(ValueError):
            self.poule.enregistrer_abandon(
                joueur_exterieur,
                ORGANISATEUR
            )



# --------------------------------------------------
# TESTS DE LA CLASSE TOURNOI
# --------------------------------------------------

class TestTournoi(unittest.TestCase):

    def setUp(self):
        self.joueur1 = creer_joueur("Martin", "Amina", "2001")
        self.joueur2 = creer_joueur("Diallo", "Sarah", "2002")
        self.joueur3 = creer_joueur("Camara", "Nadia", "2003")
        self.joueur4 = creer_joueur("Barry", "Fatou", "2004")

        self.tournoi = Tournoi(ORGANISATEUR)

        self.tournoi.ajouter_joueurs({
            "2001": self.joueur1,
            "2002": self.joueur2,
            "2003": self.joueur3,
            "2004": self.joueur4
        })

    def test_recuperer_tous_les_joueurs(self):
        joueurs = self.tournoi.recup_tous_les_joueurs()

        self.assertEqual(len(joueurs), 4)

    def test_rechercher_joueur_par_licence(self):
        joueur = self.tournoi.recup_joueur_licence("2001")

        self.assertEqual(joueur, self.joueur1)

    def test_joueur_introuvable_par_licence(self):
        with self.assertRaises(JoueurIntrouvable):
            self.tournoi.recup_joueur_licence("9999")

    def test_rechercher_joueurs_par_nom(self):
        joueurs = self.tournoi.recup_joueurs_par_nom("Martin")

        self.assertEqual(len(joueurs), 1)
        self.assertEqual(joueurs[0], self.joueur1)

    def test_rechercher_joueurs_par_club(self):
        joueurs = self.tournoi.recup_joueurs_par_club("Club")

        self.assertEqual(len(joueurs), 4)

    def test_generer_poules(self):
        poules = self.tournoi.generer_poules(2)

        self.assertEqual(len(poules), 2)
        self.assertEqual(len(poules[0].joueurs), 2)
        self.assertEqual(len(poules[1].joueurs), 2)

    def test_generer_poules_repartit_tous_les_joueurs(self):
        poules = self.tournoi.generer_poules(2)

        nombre_joueurs = sum(
            len(poule.joueurs) for poule in poules
        )

        self.assertEqual(nombre_joueurs, 4)

    def test_taille_poule_invalide(self):
        with self.assertRaises(ValueError):
            self.tournoi.generer_poules(1)

    def test_aucun_joueur_charge(self):
        tournoi_vide = Tournoi(ORGANISATEUR)

        with self.assertRaises(ValueError):
            tournoi_vide.generer_poules()

    def test_generation_refusee_sans_organisateur(self):
        tournoi = Tournoi(COMITE)
        tournoi.ajouter_joueurs({
            "2001": self.joueur1,
            "2002": self.joueur2
        })

        with self.assertRaises(PermissionRefuseeError):
            tournoi.generer_poules()

    def test_recuperer_tous_les_matchs(self):
        self.tournoi.generer_poules(2)

        matchs = self.tournoi.recup_tous_les_matchs()

        self.assertEqual(len(matchs), 2)

    def test_classement_sans_poules(self):
        resultat = self.tournoi.determiner_classement_complet()

        self.assertEqual(resultat, "Aucune poule générée.")

    def test_classement_avec_matchs_non_termines(self):
        self.tournoi.generer_poules(2)

        resultat = self.tournoi.determiner_classement_complet()

        self.assertIn("tous les matchs ne sont pas terminés", resultat)

    def test_classement_apres_matchs_termines(self):
        self.tournoi.generer_poules(2)

        for match in self.tournoi.recup_tous_les_matchs():
            terminer_match(match)

        resultat = self.tournoi.determiner_classement_complet()

        self.assertIn("Poule 1", resultat)
        self.assertIn("Poule 2", resultat)
        self.assertIn("1e", resultat)


# --------------------------------------------------
# TESTS DU TABLEAU FINAL
# --------------------------------------------------

class TestTableauFinal(unittest.TestCase):

    def setUp(self):
        self.classements = {
            "Poule A": ["Alice", "Awa", "Nadia"],
            "Poule B": ["Marie", "Sarah", "Fatou"],
            "Poule C": ["Julie", "Emma", "Lina"],
            "Poule D": ["Ines", "Mariam", "Sophie"]
        }

        self.tableau = TableauFinal("Dames")

    def test_generer_tableau_de_8(self):
        self.tableau.generer(self.classements, 8)

        self.assertEqual(self.tableau.taille, 8)
        self.assertEqual(len(self.tableau.positions), 8)
        self.assertEqual(len(self.tableau.tours), 1)

    def test_respect_article_7_meme_poule_moitie_opposee(self):
        self.tableau.generer(self.classements, 8)

        positions = self.tableau.positions
        milieu = len(positions) // 2

        for classement in self.classements.values():

            premier = classement[0]
            deuxieme = classement[1]

            position_premier = positions.index(premier)
            position_deuxieme = positions.index(deuxieme)

            self.assertNotEqual(
                position_premier < milieu,
                position_deuxieme < milieu
            )

    def test_tous_les_qualifies_sont_places(self):
        self.tableau.generer(self.classements, 8)

        positions = self.tableau.positions

        qualifies = [
            joueur
            for classement in self.classements.values()
            for joueur in classement[:2]
        ]

        for joueur in qualifies:
            self.assertIn(joueur, positions)

    def test_refuser_taille_tableau_invalide(self):
        with self.assertRaises(ValueError):
            self.tableau.generer(self.classements, 10)

    def test_refuser_trop_de_qualifies(self):
        cinq_poules = {
            "Poule A": ["A", "B"],
            "Poule B": ["C", "D"],
            "Poule C": ["E", "F"],
            "Poule D": ["G", "H"],
            "Poule E": ["I", "J"]
        }

        with self.assertRaises(ValueError):
            self.tableau.generer(cinq_poules, 8)

    def test_generer_tableau_avec_places_libres(self):
        trois_poules = {
            "Poule A": ["Alice", "Awa"],
            "Poule B": ["Marie", "Sarah"],
            "Poule C": ["Julie", "Emma"]
        }

        tableau = TableauFinal("Dames")
        tableau.generer(trois_poules, 8)

        self.assertEqual(
            tableau.positions.count(None),
            2
        )

    def test_recuperer_matchs_premier_tour(self):
        self.tableau.generer(self.classements, 8)

        matchs = self.tableau.recuperer_matchs(1)

        self.assertEqual(len(matchs), 4)

    def test_refuser_numero_tour_inexistant(self):
        self.tableau.generer(self.classements, 8)

        with self.assertRaises(ValueError):
            self.tableau.recuperer_matchs(2)

    def test_progression_jusqua_la_finale(self):
        self.tableau.generer(self.classements, 8)

        # Terminer les quatre matchs du premier tour.
        for match in self.tableau.recuperer_matchs(1):
            terminer_match(match)

        self.tableau.actualiser()

        self.assertEqual(len(self.tableau.tours), 2)
        self.assertEqual(len(self.tableau.recuperer_matchs(2)), 2)

        # Terminer les deux demi-finales.
        for match in self.tableau.recuperer_matchs(2):
            terminer_match(match)

        self.tableau.actualiser()

        self.assertEqual(len(self.tableau.tours), 3)
        self.assertEqual(len(self.tableau.recuperer_matchs(3)), 1)

        # Terminer la finale.
        finale = self.tableau.recuperer_matchs(3)[0]
        terminer_match(finale)

        self.tableau.actualiser()

        self.assertIsNotNone(self.tableau.recuperer_vainqueur())

    def test_vainqueur_indisponible_avant_la_fin(self):
        self.tableau.generer(self.classements, 8)

        self.assertIsNone(self.tableau.recuperer_vainqueur())

    def test_article_7_tableau_16_places(self):
        classements = {}

        for numero in range(8):
            classements[f"Poule {numero + 1}"] = [
                f"Premier {numero + 1}",
                f"Deuxieme {numero + 1}"
            ]

        tableau = TableauFinal("Jeunes")
        tableau.generer(classements, 16)

        positions = tableau.positions
        milieu = len(positions) // 2

        for classement in classements.values():
            premier = classement[0]
            deuxieme = classement[1]

            position_premier = positions.index(premier)
            position_deuxieme = positions.index(deuxieme)

            # Les premiers occupent les emplacements de têtes de série.
            self.assertEqual(position_premier % 2, 0)

            # Les deux joueurs d'une même poule sont dans des moitiés opposées.
            self.assertNotEqual(
                position_premier < milieu,
                position_deuxieme < milieu
            )

    def test_article_7_tableau_32_places(self):
        classements = {}

        for numero in range(16):
            classements[f"Poule {numero + 1}"] = [
                f"Premier {numero + 1}",
                f"Deuxieme {numero + 1}"
            ]

        tableau = TableauFinal("Confirmés")
        tableau.generer(classements, 32)

        positions = tableau.positions
        milieu = len(positions) // 2

        for classement in classements.values():
            premier = classement[0]
            deuxieme = classement[1]

            position_premier = positions.index(premier)
            position_deuxieme = positions.index(deuxieme)

            self.assertEqual(position_premier % 2, 0)

            self.assertNotEqual(
                position_premier < milieu,
                position_deuxieme < milieu
            )

    def test_article_7_pour_toutes_les_categories(self):
        categories = [
            "Jeunes",
            "Débutants",
            "Intermédiaires",
            "Confirmés"
        ]

        for categorie in categories:
            classements = {
                "Poule 1": ["Alice", "Awa"],
                "Poule 2": ["Marie", "Sarah"],
                "Poule 3": ["Julie", "Emma"],
                "Poule 4": ["Ines", "Mariam"]
            }

            tableau = TableauFinal(categorie)
            tableau.generer(classements, 8)

            positions = tableau.positions
            milieu = len(positions) // 2

            for classement in classements.values():
                premier = classement[0]
                deuxieme = classement[1]

                position_premier = positions.index(premier)
                position_deuxieme = positions.index(deuxieme)

                self.assertEqual(position_premier % 2, 0)

                self.assertNotEqual(
                    position_premier < milieu,
                    position_deuxieme < milieu
                )




if __name__ == "__main__":
    unittest.main()
