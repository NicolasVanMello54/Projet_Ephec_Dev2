#Projet Dev II : Tournoi tennis de table

Gestion de tournoi pour le club TTC Les raquettes du Bois

## Groupe 2TL2-7
-Ange
-Sophie
-Mateo
-Nicolas

## Installation

Créer et activer l'environnement virtuel :

```bash
python -m venv .venv
```

- **Windows :**
```bash
.venv\Scripts\activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```



## Données de test  
le fichier 'data/joueurs.xlsx' contient les données pour tester le programme.
Pour le generer :

```bash
    cd data
    python creer_donnees_test.py
 ```


 ## Utilisation

 ### - Ouvrir l'interface graphique
 python gui.py 

 ### - Ouvrir interface textuelle interactive
 python tui.py

 ### - Lister tous les joueurs 
 python main.py -a

 ### - Rechercher un joueur par nom de famille(2ème mot)
 python main.py -n nom
 ex : python main.py -n smith

 ### - Rechercher un joueur par licence
 python main.py -l numero
 ex: python main.py -l 19384


### - Saisie des matchs et calcul du classement des poules
Lancer la saisie des scores par sets et afficher automatiquement le premier de chaque poule :

python main.py -m
