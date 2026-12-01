"""
Reprise à l'identique de l'ancien fichier libs/joueur.py.
Ajout uniquement de la propriété nom_complet pour faciliter l'affichage.
"""



from datetime import date


class Joueur:
    def __init__(self, nom, prenom, numero_de_licence, club, classement, date_naissance, tableau_demande, score=0):
        self.__nom = nom
        self.__prenom = prenom
        self.__numero_de_licence = numero_de_licence
        self.__club = club
        self.__classement = classement
        self.__date_naissance = date.fromisoformat(str(date_naissance))
        self.tableau_demande = tableau_demande
        self.__score = score

        # Vérification des règles d'inscription
        if self.age < 7:
            raise ValueError(f"Inscription refusée : {self.__prenom} {self.__nom} a {self.age} ans (minimum 7 ans requis pour s'inscrire)")
        if "jeune" in str(self.tableau_demande).lower() and self.age >= 15:
            raise ValueError(f"Inscription refusée : {self.__prenom} {self.__nom} a {self.age} ans et ne peut pas s'inscrire dans le tableau jeune")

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