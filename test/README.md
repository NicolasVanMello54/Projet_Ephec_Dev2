## Lancer les tests
Depuis la racine du projet, avec le `.venv` activé :

```
python -m unittest discover -s test -t .
```

Pour voir le nom de chaque test et son résultat, ajouter `-v` :

```
python -m unittest discover -s test -t . -v
```

### Seulement certains tests

| But | Commande |
|---|---|
| Un fichier | `python -m unittest test.test_gestion_accueil -v` |
| Plusieurs fichiers | `python -m unittest test.test_ange test.test_deplacement_ange test.test_json test.test_gestion_accueil test.test_gestion_sauvegarde -v` |
| Une classe | `python -m unittest test.test_deplacement_ange.TestDeplacerJoueur -v` |
| Un seul test | `python -m unittest test.test_deplacement_ange.TestDeplacerJoueur.test_comite_ne_peut_pas_deplacer -v` |

### Couverture

```
pip install coverage
coverage run -m unittest discover -s test -t .
coverage report -m --include="libs/*"
```
