"""
Reprise à l'identique de l'ancien fichier libs/exceptions.py.
Contient les classes d'erreurs personnalisées et les méthodes de validation (AllErrors).
"""



import os
from typing import Any


#exceptions security
class AuthentificationError(Exception):
    pass


class PermissionRefuseeError(Exception):
    pass

class DatasheetError(Exception):
    pass

class InputTypeError(DatasheetError):
    pass

class JoueurIntrouvable(Exception):
    pass

class PaiementRequisError(Exception):
    pass
#la commande pass permet d'hériter du fonctionnement de 'Exception' càd,
#stocker un message d'erreur, l'afficher, pouvoir être utilisé par la commande raise,
#être reconnue par except si utilisé


class AllErrors:

    @staticmethod
    def clean_string(value: Any, field_name: str) -> str:
        """Nettoie une donnée saisie : la convertit en texte et retire les espaces au début et à la fin.
        Utilisée pour les identifiants, mots de passe et rôles

        PRE : aucune.
        POST : renvoie str(value) sans les espaces de début et de fin. Ne modifie pas value.
        Exceptions : InputTypeError si value vaut None, ou si le texte est vide après nettoyage.
        """
        if value is None:
            raise InputTypeError(f"Erreur: Le champ '{field_name}' ne contient pas de valeur.")

        clean_value = str(value).strip()

        if clean_value == "":
            raise InputTypeError(f"Erreur: Le champ '{field_name}' est vide après nettoyage.")

        return clean_value

    @staticmethod
    def verify_str(value: Any, field_name: str) -> str:
        """Ancien nom de clean_string, gardé pour ne pas casser le code qui l'utilise."""
        return AllErrors.clean_string(value, field_name)