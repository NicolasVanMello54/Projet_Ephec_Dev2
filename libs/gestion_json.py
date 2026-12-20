import json
import os


class GestionJson:
    @staticmethod
    
    def lire_json(chemin, defaut=None):
        "Lit un fichier json et renvoi son contenu. Par defaut le fichier n''existe pas encore"
        #Une fois un chemin par defaut créé, on l'importera ici
        if not os.path.exists(chemin):
            return defaut
        
        try:
            with open(chemin, "r", encoding="utf-8") as fichier:
                return json.load(fichier)
        except json.JSONDecodeError as erreur:
            raise ValueError(f"Le fichier {chemin} est Invalide")