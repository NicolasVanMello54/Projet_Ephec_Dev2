"""
Reprise à l'identique de l'ancien fichier libs/joueur.py.
Ajout uniquement de la propriété nom_complet pour faciliter l'affichage.
"""



from datetime import date, datetime
from libs.exceptions import PermissionRefuseeError

TARIF_PAR_TABLEAU = 8
#variable en global ou alors à mettre dans la classe Joueur, à voir


class Joueur:
    def __init__(self, nom, prenom, numero_de_licence, club, classement, date_naissance, tableau_demande=None, score=0, present=True,statut_financier="Non payé"):
        self.__nom = nom
        self.__prenom = prenom
        self.__numero_de_licence = str(numero_de_licence).strip() if numero_de_licence is not None else ''
        self.__club = club
        self.__classement = str(classement).strip().upper()
        if isinstance(date_naissance, datetime):
            date_naissance = date_naissance.date()
        self.__date_naissance = date.fromisoformat(str(date_naissance))
        self.tableau_demande = tableau_demande
        self.__score = score
        self.__present = bool(present)

        if statut_financier is None or str(statut_financier).strip() == "":
            # on teste si cellule Excel de statut_financier était vide ou juste des espaces
            # si oui, la valeur par défaut est "Non payé" par sécurité
            statut = "Non payé"
            #statut est un brouillon de travail
        else:
            statut = str(statut_financier).strip()

        if statut.lower() == "payé" or statut.lower() == "paye":
            #.lower() dans le test pour éviter la casse
            self.__statut_financier = "Payé"
        elif statut.lower() == "non payé" or statut.lower() == "non paye":
            #.lower() dans le test pour éviter la casse
            self.__statut_financier = "Non payé"
        else:
            raise ValueError("Statut financier invalide : " + str(statut_financier) + " (attendu : 'Payé' ou 'Non payé').")
            #on lève l'erreur de valeur si le statut financier est invalide


        # Vérification des règles d'inscription
        if self.age < 7:
            raise ValueError(f"Inscription refusée : {self.__prenom} {self.__nom} a {self.age} ans (minimum 7 ans requis).")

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
        return self.age_a_la_date(date.today())

    def age_a_la_date(self, aujourdhui):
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

    @property
    def statut_financier(self):
        return self.__statut_financier

    @property
    def montant_inscription(self):
        #8 € par tableau demandé
        if not self.tableau_demande:
            return 0

        texte = str(self.tableau_demande)
        for separateur in (";", "/", "+"):
            texte = texte.replace(separateur, ",")
        morceaux = texte.split(",")
        tableaux = list()
        for t in morceaux:
            tableau_propre = t.strip()
            if tableau_propre != "":
                tableaux.append(tableau_propre)

        return len(tableaux) * TARIF_PAR_TABLEAU

    def valider_paiement(self):
        """Passe le statut financier du joueur à 'Payé' le jour J."""
        self.__statut_financier = "Payé"


    def changer_classement(self, classement):
        self.__classement = classement

    def changer_club(self, club):
        self.__club = club

    def ajouter_score(self, points):
        if points < 0:
            raise ValueError("On ne peut pas retirer de points !")
        self.__score += points

    def __str__(self):
        return f"{self.prenom} {self.nom} | Licence : {self.numero_de_licence} | Club : {self.club} | Classement : {self.classement} | Score: {self.score} | Statut : {self.statut_financier} ({self.montant_inscription} €)"

    def vers_dict(self):
        return {
            "nom": self.__nom,
            "prenom": self.__prenom,
            "numero_de_licence": str(self.__numero_de_licence),
            "club": self.__club,
            "classement": self.__classement,
            "date_naissance": self.__date_naissance.isoformat(),  # une date ne passe pas direct en json
            "tableau_demande": self.tableau_demande,
            "score": self.__score,
            "present": self.__present,
            "statut_financier": self.__statut_financier
        }

    @staticmethod
    def depuis_dict(dico):
        return Joueur(
            nom=dico["nom"],
            prenom=dico["prenom"],
            numero_de_licence=str(dico["numero_de_licence"]),
            club=dico["club"],
            classement=dico["classement"],
            date_naissance=dico["date_naissance"],
            tableau_demande=dico["tableau_demande"],
            score=dico["score"],
            present=dico["present"],
            statut_financier=dico["statut_financier"]
        )
