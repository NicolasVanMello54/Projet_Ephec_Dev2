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
            raise ValueError(f"Le fichier {chemin} est invalide (JSON abîmé) : {erreur}")
        
    @staticmethod   
    def ecrire_json(chemin, donnees):
        
        #Ecriture de données dans le fichier JSON. On fait une ecriture temporaire, puis on remplace l'ancien après une modification
        
        dossier = os.path.dirname(chemin)
        if dossier != "":
            os.makedirs(dossier, exist_ok=True) 
             
        chemin_temporaire = chemin + ".tmp"
        
        with open(chemin_temporaire, "w", encoding="utf-8") as fichier:
            json.dump(donnees, fichier, ensure_ascii=False, indent=2)
        os.replace(chemin_temporaire, chemin)