import os
import tempfile
import unittest


from libs.gestion_json import GestionJson


class TestGestionJson(unittest.TestCase):
    "Tests de la lecture et d'ecriture du fichier JSON"
    
    def setUp(self):
        self.dossier_temp = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier_temp.name, "donnees", "test.json")
        
    # supprime le dossier temporaire qu'a créé le test lors de son execution
    def suppression_dossier_temporaire_apres_tous_les_tests(self):
        self.dossier_temp.cleanup()
        
        
    def test_fichier_absent_renvoie_valeur_par_defaut(self):
        self.assertEqual(GestionJson.lire_json(self.chemin, defaut={}), {})
        
    def test_ecriture_puis_relecture(self):
        donnees = {"joueur": "Ange Donald", "licence": "66959", "sets": [[11,7], [9,11]]}
        
        GestionJson.ecrire_json(self.chemin, donnees)
        
        self.assertEqual(GestionJson.lire_json(self.chemin), donnees)
        # remplacement du fichier temporaire
        self.assertFalse(os.path.exists(self.chemin + "temp"))
        
        
    def test_accents_lisibles_dans_le_fichier(self):
        GestionJson.ecrire_json(self.chemin, {"tableau": "Débutants"})
        with open(self.chemin, "r", encoding="utf-8") as fichier:
            self.assertIn("Débutants", fichier.read())
            
            
    def test_mauvais_fichier_leve_erreur(self):
        os.makedirs(os.path.dirname(self.chemin), exist_ok=True)
        with open(self.chemin, "w", encoding="utf-8") as fichier:
            fichier.write("{ Ceci n'est pas du json ou est un json corrumpu }")
            
        with self.assertRaises(ValueError):
            GestionJson.lire_json(self.chemin)

if __name__ == "__main__":
    unittest.main()        