"""
Reprise de :
- La classe TableauJoueurs et ses recherches (anciennement dans libs/gestion_donnees.py)
- La génération aléatoire des groupes (anciennement dans libs/gestion_groupes.py)
Centralise les joueurs, les poules et le classement global sans passer par des fichiers Excel intermédiaires.
"""




import random
from libs.poule import Poule
from libs.exceptions import JoueurIntrouvable


class Tournoi:
    """Classe principale qui gère les joueurs, les poules et le classement"""

    def __init__(self):
        # Dictionnaire {numero_de_licence: objet Joueur} comme dans gestion_donnees.py
        self.joueurs = {}
        self.poules = []

    def ajouter_joueurs(self, dico_joueurs):
        """Charge un dictionnaire de joueurs dans le tournoi"""
        self.joueurs = dico_joueurs
        self.poules = []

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

    # Création des poules (reprise de gestion_groupes.py, sans Excel) 

    def generer_poules(self, taille_poule=3):
        """Mélange les joueurs et les répartit dans des objets Poule"""
        if taille_poule < 2:
            raise ValueError("Il faut au moins 2 joueurs par poule.")

        liste_joueurs = self.recup_tous_les_joueurs()
        if len(liste_joueurs) == 0:
            raise ValueError("Aucun joueur chargé pour créer les poules.")

        random.shuffle(liste_joueurs)

        # On découpe la liste en groupes de taille_poule
        self.poules = []
        numero_poule = 1
        for i in range(0, len(liste_joueurs), taille_poule):
            groupe = liste_joueurs[i : i + taille_poule]
            nom_poule = "Poule " + str(numero_poule)
            poule = Poule(nom_poule, groupe)
            self.poules.append(poule)
            numero_poule += 1

        return self.poules

    def recup_tous_les_matchs(self):
        """Retourne une seule liste avec tous les matchs de toutes les poules"""
        tous_les_matchs = []
        for poule in self.poules:
            for match in poule.matchs:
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