"""
Reprise de la classe Match (anciennement dans libs/gestion_matchs.py).
Contient aussi la validation des scores (anciennement dans gui.py et gestion_matchs.py).
Différence : joueur1 et joueur2 sont maintenant de vrais objets Joueur et plus du texte.
"""




class Match:
    def __init__(self, joueur1, joueur2, poule):
        # joueur1 et joueur2 sont des objets Joueur (pas juste du texte)
        self.joueur1 = joueur1
        self.joueur2 = joueur2
        self.poule = poule
        self.score1 = None
        self.score2 = None

    def definir_score(self, score1, score2):
        """Vérifie et enregistre les scores du match"""
        if score1 < 0 or score2 < 0:
            raise ValueError("Les scores ne peuvent pas être négatifs.")

        # pas d'egalité en tenis de table
        if (score1 != 0 or score2 != 0) and score1 == score2:
            raise ValueError("Score invalide pour " + self.joueur1.nom_complet + " vs " + self.joueur2.nom_complet)

        self.score1 = score1
        self.score2 = score2

    def get_vainqueur(self):
        """Retourne l'objet Joueur qui a gagné, ou None si le match n'est pas joué"""
        if self.score1 is None or self.score2 is None:
            return None
        if self.score1 > self.score2:
            return self.joueur1
        elif self.score2 > self.score1:
            return self.joueur2
        return None