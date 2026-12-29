
from datetime import datetime, timedelta
from libs.exceptions import PermissionRefuseeError


class GestionAppels:
    DELAI_FORFAIT = timedelta(minutes=5)

    def __init__(self):
        self.appels = {}

    def _verifier_organisateur(self, utilisateur):
        if utilisateur is None:
            raise PermissionRefuseeError(
                "Seul l'organisateur peut gérer les appels."
            )
        utilisateur.verifier_permission("organisateur")

    def _verifier_match(self, match):
        if match.est_termine or match.est_annule:
            raise ValueError(
                "Impossible de gérer les appels d'un match terminé ou annulé."
            )

    def enregistrer_premier_appel(self, match, utilisateur):
        self._verifier_organisateur(utilisateur)
        self._verifier_match(match)

        identifiant = match.identifiant

        if identifiant in self.appels:
            raise ValueError(
                "Le premier appel a déjà été enregistré."
            )

        self.appels[identifiant] = {
            "premier_appel": datetime.now(),
            "deuxieme_appel": None
        }

    def enregistrer_deuxieme_appel(self, match, utilisateur):
        self._verifier_organisateur(utilisateur)
        self._verifier_match(match)

        identifiant = match.identifiant

        if identifiant not in self.appels:
            raise ValueError(
                "Le premier appel doit être enregistré avant le deuxième."
            )

        if self.appels[identifiant]["deuxieme_appel"] is not None:
            raise ValueError(
                "Le deuxième appel a déjà été enregistré."
            )

        self.appels[identifiant]["deuxieme_appel"] = datetime.now()

    def peut_declarer_forfait(self, match, maintenant=None):
        identifiant = match.identifiant

        if identifiant not in self.appels:
            return False

        deuxieme_appel = self.appels[identifiant]["deuxieme_appel"]

        if deuxieme_appel is None:
            return False

        if maintenant is None:
            maintenant = datetime.now()

        return maintenant >= deuxieme_appel + self.DELAI_FORFAIT

    def declarer_forfait(
        self, match, joueur_absent, utilisateur, maintenant=None
    ):
        self._verifier_organisateur(utilisateur)
        self._verifier_match(match)

        if not self.peut_declarer_forfait(match, maintenant):
            raise ValueError(
                "Le forfait ne peut être déclaré qu'après "
                "5 minutes suivant le deuxième appel."
            )

        match.enregistrer_forfait(joueur_absent, utilisateur)

        del self.appels[match.identifiant]

    def vers_dict(self):
        donnees = {}

        for identifiant, appels in self.appels.items():
            donnees[identifiant] = {
                "premier_appel": appels["premier_appel"].isoformat(),
                "deuxieme_appel": (
                    appels["deuxieme_appel"].isoformat()
                    if appels["deuxieme_appel"] is not None
                    else None
                )
            }

        return donnees

    @staticmethod
    def depuis_dict(donnees):
        gestion = GestionAppels()

        for identifiant, appels in donnees.items():
            gestion.appels[identifiant] = {
                "premier_appel": datetime.fromisoformat(
                    appels["premier_appel"]
                ),
                "deuxieme_appel": (
                    datetime.fromisoformat(appels["deuxieme_appel"])
                    if appels["deuxieme_appel"] is not None
                    else None
                )
            }

        return gestion

