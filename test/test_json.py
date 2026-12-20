import os
import tempfile
import unittest


from libs.gestion_json import GestionJson


class TestGestionJson(unittest.TestCase):
    "Tests de la lecture et d'ecriture du fichier JSON"
    
    def setUp(self):
        self.dossier_temp = tempfile.TemporaryDirectory()
        self.chemin = os.path.join(self.dossier_temp.name, "donnees", "test.json")
        
   

if __name__ == "__main__":
    unittest.main()        