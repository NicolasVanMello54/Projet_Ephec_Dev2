
from uuid import uuid4
from libs.exceptions import PermissionRefuseeError


class Set:
    """Représente un set d'un match."""

    def __init__(self, point1, point2):

        if (not isinstance(point1, int) or isinstance(point1, bool)
                or not isinstance(point2, int) or isinstance(point2, bool)):
            raise ValueError("Les scores doivent être des nombres entiers.")

        if point1 < 0 or point2 < 0:
            raise ValueError("Entrez un score valide.")

        gagnant = max(point1, point2)
        perdant = min(point1, point2)

        cas_normal = gagnant == 11 and perdant <= 9
        cas_prolongation = gagnant > 11 and gagnant - perdant == 2

        if not (cas_normal or cas_prolongation):
            raise ValueError(
                "Score de set invalide : 11 points minimum "
                "et 2 points d'écart."
            )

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
        return 2


class Match:
    """Gère les scores et le déroulement d'un match."""

    def __init__(self, joueur1, joueur2, poule, phase="Poule"):

        if not isinstance(phase, str) or not phase.strip():
            raise ValueError("La phase du match doit être renseignée.")

        self.__identifiant = "M-" + uuid4().hex[:8].upper()
        self.__joueur1 = joueur1
        self.__joueur2 = joueur2
        self.__poule = poule
        self.__phase = phase
        self.__sets = []
        self.__termine = False
        self.__est_forfait = False
        self.__est_annule = False

    @property
    def identifiant(self):
        return self.__identifiant

    @property
    def id_match(self):
        return self.__identifiant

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
    def phase(self):
        return self.__phase

    @property
    def sets(self):
        return self.__sets.copy()

    @property
    def scores_sets(self):
        return [
            (set_joue.point1, set_joue.point2)
            for set_joue in self.__sets
        ]

    @property
    def score1(self):
        return sum(
            1 for set_joue in self.__sets
            if set_joue.gagnant_set() == 1
        )

    @property
    def score2(self):
        return sum(
            1 for set_joue in self.__sets
            if set_joue.gagnant_set() == 2
        )

    @property
    def est_termine(self):
        return self.__termine

    @property
    def est_forfait(self):
        return self.__est_forfait

    @property
    def est_annule(self):
        return self.__est_annule

    @property
    def statut(self):
        if self.__est_annule:
            return "Abandon"

        if self.__est_forfait:
            return "Forfait"

        if self.__termine:
            return "Terminé"

        if len(self.__sets) > 0:
            return "En cours"

        return "À jouer"

    def _verifier_organisateur(self, utilisateur):
        """Vérifie que l'utilisateur est organisateur."""

        if utilisateur is None:
            raise PermissionRefuseeError(
                "Vous devez être connecté en tant qu'organisateur."
            )

        utilisateur.verifier_permission("organisateur")

    def ajouter_set(self, point1, point2, utilisateur):
        """Ajoute un set au match après vérification des permissions."""

        if utilisateur is None:
            raise PermissionRefuseeError(
                "Vous devez être connecté pour encoder un score."
            )

        utilisateur.verifier_permission("comite")

        if self.__termine or self.__est_annule:
            raise ValueError("Ce match ne peut plus être modifié.")

        if len(self.__sets) >= 5:
            raise ValueError("Un match ne peut pas dépasser 5 sets.")

        nouveau_set = Set(point1, point2)
        self.__sets.append(nouveau_set)

        if self.score1 == 3 or self.score2 == 3:
            self.__termine = True

    def definir_score(self, nouveaux_sets, utilisateur=None):
        """Enregistre ou corrige les scores d'un match."""

        if self.__est_annule:
            raise ValueError("Ce match a été annulé.")

        if self.__termine:
            self._verifier_organisateur(utilisateur)
        else:
            if utilisateur is None:
                raise PermissionRefuseeError(
                    "Vous devez être connecté pour enregistrer le score."
                )

            utilisateur.verifier_permission("comite")

        if not isinstance(nouveaux_sets, (list, tuple)):
            raise ValueError("Les scores doivent être fournis sous forme de liste.")

        if not 3 <= len(nouveaux_sets) <= 5:
            raise ValueError(
                "Un match doit comporter entre 3 et 5 sets."
            )

        sets_valides = [
            Set(point1, point2)
            for point1, point2 in nouveaux_sets
        ]

        score1 = 0
        score2 = 0

        for index, set_joue in enumerate(sets_valides):

            if score1 == 3 or score2 == 3:
                raise ValueError(
                    "Le match doit s'arrêter dès qu'un joueur gagne 3 sets."
                )

            if set_joue.gagnant_set() == 1:
                score1 += 1
            else:
                score2 += 1

            if (score1 == 3 or score2 == 3) and index != len(sets_valides) - 1:
                raise ValueError(
                    "Aucun set ne peut être joué après la troisième victoire."
                )

        if score1 != 3 and score2 != 3:
            raise ValueError("Un joueur doit gagner exactement 3 sets.")

        self.__sets = sets_valides
        self.__termine = True
        self.__est_forfait = False

    def enregistrer_forfait(self, joueur_absent, utilisateur):
        """Déclare un forfait après vérification de l'organisateur."""

        self._verifier_organisateur(utilisateur)

        if self.__termine or self.__est_annule:
            raise ValueError("Ce match ne peut plus être modifié.")

        if joueur_absent is self.__joueur1:
            points = (0, 11)
        elif joueur_absent is self.__joueur2:
            points = (11, 0)
        else:
            raise ValueError("Ce joueur ne participe pas à ce match.")

        self.__sets = [
            Set(points[0], points[1])
            for _ in range(3)
        ]

        self.__termine = True
        self.__est_forfait = True

    def annuler(self, utilisateur):
        """Annule un match après vérification de l'organisateur."""

        self._verifier_organisateur(utilisateur)

        if self.__est_annule:
            raise ValueError("Ce match est déjà annulé.")

        self.__sets = []
        self.__est_forfait = False
        self.__est_annule = True
        self.__termine = True

    def get_vainqueur(self):
        """Retourne le vainqueur si le match est terminé et non annulé."""

        if not self.__termine or self.__est_annule:
            return None

        if self.score1 > self.score2:
            return self.joueur1

        if self.score2 > self.score1:
            return self.joueur2

        return None
