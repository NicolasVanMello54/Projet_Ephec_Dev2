from datetime import date
from libs.exceptions import PermissionRefuseeError


class Inscription:
    def __init__(self, joueur, tableau, date_reception=None):
        if date_reception is None:
            date_reception = date.today()
        elif isinstance(date_reception, str):
            date_reception = date.fromisoformat(date_reception)

        self.__joueur = joueur
        self.__tableau = tableau
        self.__date_reception = date_reception
        self.__abandon = False

    @property
    def joueur(self):
        return self.__joueur

    @property
    def tableau(self):
        return self.__tableau

    @property
    def date_reception(self):
        return self.__date_reception

    @property
    def abandon(self):
        return self.__abandon

    def declarer_abandon(self, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError("Seul l'organisateur peut déclarer un abandon.")
        utilisateur.verifier_permission("organisateur")
        if self.__abandon:
            raise ValueError("Cette inscription est déjà marquée comme abandonnée.")
        self.__abandon = True

    def est_paye(self):
        return self.__joueur.statut_financier == "Payé"

    def est_valide_pour_jouer(self):
        # Un joueur ne va dans les poules que s'il est présent, n'a pas abandonné et a payé
        return not self.__abandon and self.__joueur.present and self.est_paye()

    def __str__(self):
        statut = "Abandon" if self.__abandon else "Inscrit"
        return f"{self.__joueur.nom_complet} -> {self.__tableau.nom} ({statut})"

    def vers_dict(self):
        return {
            "licence": str(self.__joueur.numero_de_licence),
            "date_reception": self.__date_reception.isoformat(),
            "abandon": self.__abandon
        }

    @staticmethod
    def depuis_dict(dico, tableau, joueurs_par_licence):
        # On recupere le vrai objet Joueur grace a sa licence
        joueur = joueurs_par_licence[str(dico["licence"])]
        inscription = Inscription(joueur, tableau, date_reception=dico["date_reception"])
        inscription.__abandon = dico["abandon"]
        return inscription