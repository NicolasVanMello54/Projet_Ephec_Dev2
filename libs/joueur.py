"""
Reprise à l'identique de l'ancien fichier libs/joueur.py.
Ajout uniquement de la propriété nom_complet pour faciliter l'affichage.
"""



from datetime import date
from libs.exceptions import PermissionRefuseeError


class Joueur:
    def __init__(self, nom, prenom, numero_de_licence, club, classement, date_naissance, tableau_demande=None, score=0, present=True):
        self.__nom = nom
        self.__prenom = prenom
        self.__numero_de_licence = numero_de_licence
        self.__club = club
        self.__classement = classement
        self.__date_naissance = date.fromisoformat(str(date_naissance))
        self.tableau_demande = tableau_demande
        self.__score = score
        self.__present = bool(present)

        if self.age < 7:
            raise ValueError(f"Inscription refusée : {self.__prenom} {self.__nom} a {self.age} ans (minimum 7 ans requis).")
        if tableau_demande is not None and "jeune" in str(self.tableau_demande).lower() and self.age >= 15:
            raise ValueError(f"Inscription refusée : {self.__prenom} {self.__nom} a {self.age} ans et ne peut pas s'inscrire dans le tableau Jeunes.")

    @property
    def nom(self):
        return self.__nom

    @property
    def prenom(self):
        return self.__prenom

    @property
    def nom_complet(self):
        return self.__prenom + " " + self.__nom

    @property
    def numero_de_licence(self):
        return self.__numero_de_licence

    @property
    def date_naissance(self):
        return self.__date_naissance

    @property
    def age(self):
        aujourdhui = date.today()
        ans = aujourdhui.year - self.__date_naissance.year
        if (aujourdhui.month, aujourdhui.day) < (self.__date_naissance.month, self.__date_naissance.day):
            ans -= 1
        return ans

    @property
    def score(self):
        return self.__score

    @property
    def club(self):
        return self.__club

    @property
    def classement(self):
        return self.__classement

    @property
    def present(self):
        return self.__present

    def valider_presence(self, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté pour valider une présence.")
        utilisateur.verifier_permission("comite")
        self.__present = True

    def declarer_absent(self, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté pour déclarer une absence.")
        utilisateur.verifier_permission("comite")
        self.__present = False

    def changer_classement(self, classement):
        self.__classement = classement

    def changer_club(self, club):
        self.__club = club

    def ajouter_score(self, points):
        if points < 0:
            raise ValueError("On ne peut pas retirer de points !")
        self.__score += points

    def __str__(self):
        return f"{self.prenom} {self.nom} | Licence : {self.numero_de_licence} | Club : {self.club} | Classement : {self.classement} | Score: {self.score}"