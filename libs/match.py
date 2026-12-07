"""
Reprise de la classe Match (anciennement dans libs/gestion_matchs.py).
Contient aussi la validation des scores (anciennement dans gui.py et gestion_matchs.py).
Différence : joueur1 et joueur2 sont maintenant de vrais objets Joueur et plus du texte.
"""


from libs.exceptions import PermissionRefuseeError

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
        self.__sets = []
        self.__termine = False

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
    def sets(self):
        return self.__sets.copy()
    @property
    def score1(self):
        return sum(1 for set_joue in self.__sets
                   if set_joue.gagnant_set() == 1)
    @property
    def score2(self):
        return sum(1 for set_joue in self.__sets
                   if set_joue.gagnant_set() == 2)
    @property
    def est_termine(self):
        return self.__termine

    def ajouter_set(self, point1, point2):
        if self.__termine:
            raise ValueError("Ce match est déjà terminé.")
        if len(self.__sets) >= 5:
            raise ValueError("Un match ne peut pas dépasser 5 sets.")
        nouveau_set = Set(point1, point2)
        self.__sets.append(nouveau_set)

        if self.score1 == 3 or self.score2 == 3:
            self.__termine = True

    def definir_score(self, nouveaux_sets, utilisateur=None):
        if self.__termine:
            if utilisateur is None:
                raise PermissionRefuseeError(
                    "Seul un organisateur peut modifier un match terminé."
                )
            utilisateur.verifier_permission("organisateur")

        if not 3 <= len(nouveaux_sets) <= 5:
            raise ValueError("Un match doit comporter entre 3 et 5 sets.")

        sets_valides = []
        score1 = 0
        score2 = 0

        for p1, p2 in nouveaux_sets:
            # si un joueur a deja 3 sets, on ne peut pas en rajouter derriere
            if score1 == 3 or score2 == 3:
                raise ValueError("Le match s'arrête dès qu'un joueur a 3 sets gagnants.")

            s = Set(p1, p2)
            sets_valides.append(s)

            if s.gagnant_set() == 1:
                score1 += 1
            else:
                score2 += 1

        if score1 != 3 and score2 != 3:
            raise ValueError("Un joueur doit gagner 3 sets pour finir le match.")

        self.__sets = sets_valides
        self.__termine = True


    def enregistrer_forfait(self, joueur_absent):
        if self.__termine:
            raise ValueError("Ce match est déjà terminé.")

        if joueur_absent is self.__joueur1:
            points = (0, 11)
        elif joueur_absent is self.__joueur2:
            points = (11, 0)
        else:
            raise ValueError("Ce joueur ne participe pas à ce match.")

        for _ in range(3):
            nouveau_set = Set(points[0], points[1])
            self.__sets.append(nouveau_set)

        self.__termine = True

    def get_vainqueur(self):
        if not self.__termine:
            return None

        if self.score1 > self.score2:
            return self.joueur1
        elif self.score2 > self.score1:
            return self.joueur2

        return None





           

        





