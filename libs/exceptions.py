"""
Reprise à l'identique de l'ancien fichier libs/exceptions.py.
Contient les classes d'erreurs personnalisées et les méthodes de validation (AllErrors).
"""



import os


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
    def verify_str(value, field_name):
        if value is None:
            raise InputTypeError(f"Erreur: Le champ '{field_name}' ne contient pas de valeur.")

        clean_value = str(value).strip()

        if clean_value == "":
            raise InputTypeError(f"Erreur: Le champ '{field_name}' est vide après nettoyage.")

        return clean_value
    @staticmethod
    def verify_if_file_exists(destination_file):
        if not os.path.exists(destination_file):
            raise DatasheetError(f"Le fichier '{destination_file}' n'existe pas dans ce répertoire.")