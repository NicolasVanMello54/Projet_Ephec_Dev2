"""
Reprise de :
- creer_matchs() (anciennement dans libs/gestion_matchs.py)
- determiner_vainqueurs_poules() (anciennement dans libs/gestion_classements.py)
Permet de gérer les matchs et le classement d'une poule directement en mémoire.
"""



from libs.match import Match


class Poule:
    def __init__(self, nom, joueurs):
        self.nom = nom
        self.joueurs = joueurs
        self.matchs = []
        # Dès qu'on crée une poule, on génère directement ses matchs
        self.creer_matchs()

    def creer_matchs(self):
        """Crée tous les matchs entre les joueurs de la poule"""
        self.matchs = []
        for i in range(len(self.joueurs)):
            for j in range(i + 1, len(self.joueurs)):
                match = Match(self.joueurs[i], self.joueurs[j], self.nom)
                self.matchs.append(match)

    def determiner_vainqueur(self):
        """Calcule les victoires et retourne le texte du classement de la poule"""
        # Dictionnaire brouillon pour compter les victoires de chaque joueur
        brouillon_scores = {}

        # On met tous les joueurs de la poule à 0 victoire au départ
        for joueur in self.joueurs:
            brouillon_scores[joueur.nom_complet] = 0

        # On parcourt tous les matchs de la poule pour compter les victoires
        for match in self.matchs:
            gagnant = match.get_vainqueur()
            if gagnant is not None:
                brouillon_scores[gagnant.nom_complet] += 1

        # On prépare le texte du résultat
        resultat = "\n" + self.nom + " :\n"
        for nom_joueur in brouillon_scores:
            victoires = brouillon_scores[nom_joueur]
            resultat += nom_joueur + " a " + str(victoires) + " victoire(s)\n"

        # Algorithme étape par étape pour trouver le maximum de victoires
        vainqueurs = []
        max_victoires = -1

        for nom_joueur in brouillon_scores:
            victoires_actuelles = brouillon_scores[nom_joueur]

            if victoires_actuelles > max_victoires:
                max_victoires = victoires_actuelles
                vainqueurs = [nom_joueur]
            elif victoires_actuelles == max_victoires:
                vainqueurs.append(nom_joueur)

        if len(vainqueurs) == 1:
            resultat += "Le vainqueur de la " + self.nom + " est : " + vainqueurs[0] + "\n"
        else:
            resultat += "Il y a un partage de première place dans la " + self.nom + " entre : " + ", ".join(vainqueurs) + ". Il faudra faire un départage.\n"

        return resultat