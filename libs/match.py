"""
Reprise de la classe Match (anciennement dans libs/gestion_matchs.py).
Contient aussi la validation des scores (anciennement dans gui.py et gestion_matchs.py).
Différence : joueur1 et joueur2 sont maintenant de vrais objets Joueur et plus du texte.
"""





class Set:
    def __init__(self,point1, point2):
        if point1 < 0 or point2 < 0:
            raise ValueError("Entrez un score valide")

        gagnant = max(point1, point2)
        perdant = min(point1, point2)
        cas_normal = (gagnant == 11 and perdant <= 9)
        cas_prolongation = (gagnant > 11 and gagnant - perdant == 2)

        if not (cas_normal or cas_prolongation):
            raise ValueError("Score de set invalide (11 points minimum et 2 points d'écart).")


        self.__point1 = point1
        self.__point2 = point2

        @property
        def point1(self):
            return self.__point1
        @property
        def point2(self):
            return self.__point2

        def gagnant_set(self):
            if self.__point1 > self.__point2:
                return 1
            else:
                return 2



class Match:
    def __init__(self, joueur1, joueur2, poule):
        # joueur1 et joueur2 sont des objets Joueur (pas juste du texte)
        self.__joueur1 = joueur1
        self.__joueur2 = joueur2
        self.__poule = poule
        self.__score1 = None
        self.__score2 = None

    @property
    def joueur1(self):
        return self.__joueur1
    @property
    def joueur2(self):
        return self.__joueur2
    @property
    def poule(self):
        return self.__poule
    @property
    def score1 (self):
        return self.__score1
    @property
    def score2 (self):
        return self.__score2
    
    

    def definir_score(self, score1, score2):
        """Vérifie et enregistre les scores du match"""
        if score1 < 0 or score2 < 0:
            raise ValueError("Les scores ne peuvent pas être négatifs.")

        # pas d'egalité en tenis de table
        if (score1 != 0 or score2 != 0) and score1 == score2:
            raise ValueError("Score invalide pour " + self.joueur1.nom_complet + " vs " + self.joueur2.nom_complet)

        self.__score1 = score1
        self.__score2 = score2

    def get_vainqueur(self):
        """Retourne l'objet Joueur qui a gagné, ou None si le match n'est pas joué"""
        if self.score1 is None or self.score2 is None:
            return None
        if self.score1 > self.score2:
            return self.joueur1
        elif self.score2 > self.score1:
            return self.joueur2
        return None







           

        





