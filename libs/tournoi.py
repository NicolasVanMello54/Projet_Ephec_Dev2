"""
Reprise de :
- La classe TableauJoueurs et ses recherches (anciennement dans libs/gestion_donnees.py)
- La génération aléatoire des groupes (anciennement dans libs/gestion_groupes.py)
Centralise les joueurs, les poules et le classement global sans passer par des fichiers Excel intermédiaires.
"""

import unicodedata
import random
from libs.poule import Poule
from libs.exceptions import JoueurIntrouvable
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.security import utilisateur
from libs.phase_finale import PhaseFinale


class Tournoi:
    """Classe principale qui gère les joueurs, les poules et le classement"""

    def __init__(self,utilisateur=None):
        # Dictionnaire {numero_de_licence: objet Joueur} comme dans gestion_donnees.py
        self.joueurs = {}
        self.poules = []
        self.__utilisateur = utilisateur
        self.phase_finale = None

    @property
    def utilisateur(self):
        return self.__utilisateur

    def definir_utilisateur(self, utilisateur):
        """Associe l'utilisateur connecté au tournoi."""
        self.__utilisateur = utilisateur


    def _verifier_organisateur(self):
        """Bloque l'action si aucun utilisateur n'est connecté ou s'il n'est pas organisateur."""
        if self.__utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté en tant qu'organisateur.")
        self.__utilisateur.verifier_permission("organisateur")


    def ajouter_joueurs(self, dico_joueurs):
        """Charge un dictionnaire de joueurs dans le tournoi"""
        self.joueurs = dico_joueurs
        self.poules = []
        self.phase_finale = None

    # Méthodes de recherche (reprises de TableauJoueurs) 

    def recup_tous_les_joueurs(self):
        """Retourne tous les joueurs sous forme de liste"""
        return list(self.joueurs.values())

    def recup_joueur_licence(self, numero_de_licence):
        """Récupère un joueur à partir de son numéro de licence"""
        for licence, joueur in self.joueurs.items():
            if str(licence) == str(numero_de_licence):
                return joueur
        raise JoueurIntrouvable(f"Le joueur avec le numéro de licence {numero_de_licence} est introuvable.")

    def recup_joueurs_par_nom(self, nom):
        """Récupère les joueurs dont le nom contient le texte recherché"""
        resultat = []
        for joueur in self.joueurs.values():
            if nom.lower() in joueur.nom.lower():
                resultat.append(joueur)
        return resultat

    def recup_joueurs_par_club(self, club):
        joueurs_du_club = []
        for joueur in self.joueurs.values():
            if joueur.club == club:
                joueurs_du_club.append(joueur)
        return joueurs_du_club

    def recup_joueurs_par_tableau(self, tableau):
        joueurs_du_tableau = []
        for joueur in self.joueurs.values():
            if joueur.tableau_demande == tableau:
                joueurs_du_tableau.append(joueur)
        return joueurs_du_tableau
    
    """Methodes de deplacement manuel du joueur"""
    
    def recup_poule(self, nom_poule):
        """Retourne l'objet Poule qui porte ce nom."""
        for poule in self.poules:
            if poule.nom == nom_poule:
                return poule
        raise ValueError(f"La poule '{nom_poule}' n'existe pas.")

    def recup_poule_du_joueur(self, joueur):
        """Retourne la poule dans laquelle se trouve le joueur."""
        for poule in self.poules:
            if joueur in poule.joueurs:
                return poule
        raise JoueurIntrouvable(f"{joueur.nom_complet} n'est dans aucune poule.")
    
    def deplacer_joueur(self, joueur, nom_poule_cible):
        """
        Déplace un joueur de sa poule actuelle vers une autre poule (réservé à l'organisateur).
        Les matchs des deux poules concernées sont recréés, donc leurs scores sont remis à zéro.
        Si la poule de départ devient vide, elle est supprimée.
        Retourne True si le joueur a été déplacé, False s'il était déjà dans cette poule.
        """
        self._verifier_organisateur()

        poule_source = self.recup_poule_du_joueur(joueur)
        poule_cible = self.recup_poule(nom_poule_cible)

        if poule_source is poule_cible:
            return False

        poule_source.joueurs.remove(joueur)
        poule_cible.joueurs.append(joueur)

        poule_source.creer_matchs()
        poule_cible.creer_matchs()

        if len(poule_source.joueurs) == 0:
            self.poules.remove(poule_source)

        return True
    """"Fin"""
    
    
    @staticmethod
    def cle_classement(classement):
        """
        EF5.3 .Tri selon le classement fédéral : plus la clé est petite, plus le joueur est fort.
        Transforme un classement fédéral en clé de tri : plus la clé est petite, plus le joueur est fort.
        Ordre : A, B, C, D, E puis NC. Dans une même lettre, le plus petit chiffre est le plus fort
        (B0 avant B2, C3 avant C8). Un classement inconnu est placé à la fin.
        """
        texte = str(classement or "").strip().upper()
        if texte == "NC":
            return (5, 0)
        lettres = "ABCDE"
        if len(texte) > 0 and texte[0] in lettres:
            chiffres = texte[1:]
            numero = int(chiffres) if chiffres.isdigit() else 0
            return (lettres.index(texte[0]), numero)
        return (6, 0)



    def generer_poules(self, taille_poule=4):
        """
        Trie les joueurs par classement et les répartit en poules de 3 ou 4 joueurs
        selon la méthode du serpentin (EF-05.1, EF-05.3).
        taille_poule = taille préférée : 4 -> le moins de poules possible, 3 -> le plus possible.
        """
        # 1. On vérifie d'abord les données : une demande invalide est refusée pour tout le monde
        if not isinstance(taille_poule, int) or isinstance(taille_poule, bool) or taille_poule not in (3, 4):
            raise ValueError("Les poules doivent être de 3 ou 4 joueurs")

        players = self.recup_tous_les_joueurs()
        if len(players) == 0:
            raise ValueError("Aucun joueur chargé pour créer les poules.")

        # Regroupement des joueurs par tableau
        joueurs_par_tableau = self.regrouper_par_tableau(players)

        # Chaque tableau doit pouvoir être réparti en poules de 3 ou 4 joueurs
        for tableau, joueurs_du_tableau in joueurs_par_tableau.items():
            if len(joueurs_du_tableau) in (1, 2, 5):
                raise ValueError("Tableau " + tableau + " : impossible de faire des poules de 3 ou 4 joueurs avec "
                                 + str(len(joueurs_du_tableau)) + " joueur(s).")

        self._verifier_organisateur()

        # Les noms restent uniques dans tout le tournoi (Poule 1, Poule 2...), tableau après tableau
        self.poules = []
        self.phase_finale = None
        numero_poule = 1
        for tableau, joueurs_du_tableau in joueurs_par_tableau.items():
            for groupe in self._repartir_serpentin(joueurs_du_tableau, taille_poule):
                self.poules.append(Poule("Poule " + str(numero_poule), groupe, tableau))
                numero_poule += 1

        return self.poules

    # Ordre d'affichage des tableaux: un tableau inconnu vient après, par ordre alphabétique
    ORDRE_TABLEAUX = ["jeunes", "debutants", "intermediaires", "confirmes"]

    @staticmethod
    def _normaliser(texte):
        """Minuscules et sans accents : « Débutants » et « Debutants » désignent le même tableau."""
        texte = unicodedata.normalize("NFD", str(texte).strip().lower())
        return "".join(c for c in texte if unicodedata.category(c) != "Mn")

    def regrouper_par_tableau(self, joueurs):
        """Retourne {tableau: [joueurs]} dans l'ordre Jeunes, Débutants, Intermédiaires, Confirmés."""
        groupes = {}
        for joueur in joueurs:
            groupes.setdefault(str(joueur.tableau_demande), []).append(joueur)

        def ordre(tableau):
            nom = self._normaliser(tableau)
            if nom in self.ORDRE_TABLEAUX:
                return (self.ORDRE_TABLEAUX.index(nom), nom)
            return (len(self.ORDRE_TABLEAUX), nom)

        return {tableau: groupes[tableau] for tableau in sorted(groupes, key=ordre)}

    def _repartir_serpentin(self, players, taille_poule):
        """Trie les joueurs d'UN tableau par classement puis les répartit en serpentin (EF-05.3)."""
        random.shuffle(players)

        self._verifier_organisateur()
        
        """
            # Tri du plus fort au plus faible selon le classement fédéral (EF-05.3).
            # Le tri garde l'ordre du mélange entre joueurs de même classement :
            # le hasard ne départage donc que les joueurs de même niveau.
        """
        
        players.sort(key=lambda joueur: self.cle_classement(joueur.classement))

        if taille_poule == 4:
            num_groups = (len(players) + 3) // 4   # arrondi supérieur : poules de 4, et de 3 si besoin
        else:
            num_groups = len(players) // 3         # arrondi inférieur : poules de 3, et de 4 si besoin

        groups = []
        for i in range(num_groups):
            groups.append([])
        """
        Application du serpentin
            PRINCIPE DE LA MÉTHODE DU SERPENTIN : 
                # Le serpentin consiste à répartir les joueurs classés par niveau en faisant des allers-retours
                # entre les poules afin d'équilibrer leur force moyenne. 
                # Exemple avec 3 poules et 6 joueurs classés (1 = meilleur, 6 = moins fort) :# - Tour 1 (Aller, de gauche à droite) : Joueur 1 -> Poule 1 | Joueur 2 -> Poule 2 | Joueur 3 -> Poule 3 # - Tour 2 (Retour, de droite à gauche) : Joueur 4 -> Poule 3 | Joueur 5 -> Poule 2 | Joueur 6 -> Poule 1 
        """ 
        poule_actuelle = 0
        sens = 1

        for player in players:
            groups[poule_actuelle].append(player)
            poule_actuelle = poule_actuelle + sens

            # Arrivée à la dernière poule : changement de direction
            if poule_actuelle == num_groups:
                poule_actuelle = num_groups - 1
                sens = -1

            # Retour à la première poule : changement de direction
            elif poule_actuelle == -1:
                poule_actuelle = 0
                sens = 1

        # On transforme chaque groupe de joueurs en objet Poule
        return groups


    def generer_phase_finale(self):
        """Génère le tableau final à partir des poules terminées (réservé à l'organisateur)."""
        self._verifier_organisateur()
        self.phase_finale = PhaseFinale(self.poules)
        return self.phase_finale

    def recup_tous_les_matchs(self, inclure_phase_finale=False):
        """Retourne les matchs des poules (et ceux de la phase finale si demandé)."""
        tous_les_matchs = []
        for poule in self.poules:
            for match in poule.matchs:
                tous_les_matchs.append(match)

        if inclure_phase_finale and self.phase_finale is not None:
            for match in self.phase_finale.recup_vrais_matchs():
                tous_les_matchs.append(match)

        return tous_les_matchs

    def determiner_classement_complet(self):
        """Calcule le classement de toutes les poules"""
        if len(self.poules) == 0:
            return "Aucune poule générée."

        resultat_total = ""
        for poule in self.poules:
            resultat_total += poule.determiner_vainqueur()
        return resultat_total



        
    