#Projet Dev II : Tournoi tennis de table

Gestion de tournoi pour le club TTC Les raquettes du Bois

## Groupe 2TL2-7
-Ange
-Sophie
-Mateo
-Nicolas

## Installation
python -m venv .venv
pip install -r requirements.txt


## Données de test  
le fichier 'data/joueurs.xlsx' contient les données pour tester le programme.
Pour le generer :

'''bash
    cd data
    python creer_donnees_test.py
 '''


 ## Utilisation 

 ### lister tous les joueurs 
 python main.py -a

 ### Rechercher un joueur par nom
 python main.py -n nom
 ex : python main.py -n smith

 ### Rechercher un joueur par licence
 python main.py -l numero
 ex: python main.py -l 19384




### Génération des poules

Pour générer les poules depuis un fichier de joueurs, exécutez la commande suivante en précisant le nom du fichier de sortie (`-o`) et la taille des groupes (`-t`) :

```bash
python libs/gestion_groupes.py data/joueurs.xlsx -o groupes.xlsx -t 4
```

Vous pouvez également omettre l'option `-o` :

```bash
python libs/gestion_groupes.py data/joueurs.xlsx -t 4
```

Dans ce cas, le fichier généré portera automatiquement le nom par défaut : **`generated_groups.xlsx`**.



### Saisie des matchs et calcul du classement des poules
Lancer la saisie des scores et afficher automatiquement le premier de chaque poule :

python main.py -m

### Pour generer les matchs
Taper la commande python gestion_matchs.py --fichier generated_groups.xlsx et remplir les scores