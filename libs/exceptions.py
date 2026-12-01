"""
Reprise à l'identique de l'ancien fichier libs/exceptions.py.
Contient les classes d'erreurs personnalisées et les méthodes de validation (AllErrors).
"""



import os


class DatasheetError(Exception):
    pass

class InputTypeError(DatasheetError):
    pass

class JoueurIntrouvable(Exception):
    pass


class AllErrors:
    # Classe avec des méthodes utilitaires pour vérifier les données et les fichiers

    @staticmethod
    def verify_str(value, field_name):
        if value is None:
            raise InputTypeError(f"Erreur: Le champ '{field_name}' ne contient pas de valeur.")

        # Conversion en chaine et suppression des espaces inutiles
        clean_value = str(value).strip()

        if clean_value == "":
            raise InputTypeError(f"Erreur: Le champ '{field_name}' est vide après nettoyage.")

        return clean_value

    @staticmethod
    def verify_if_file_exists(destination_file):
        if not os.path.exists(destination_file):
            raise DatasheetError(f"Le fichier '{destination_file}' n'existe pas dans ce répertoire.")