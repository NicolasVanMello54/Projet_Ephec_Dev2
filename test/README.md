## Lancer les tests
 Le lancement se fait depuis la racine du Projet

### Lancer Tous les tests

```
python -m unittest discover -s test -t .
```

Résultat attendu : `OK` 

### Seulement certains tests

| But | Commande |
|---|---|
| Un fichier | `python -m unittest test.test_deplacement -v` |
| Plusieurs fichiers | `python -m unittest test.test_deplacement_ange test.test_ange -v` |
| Une classe | `python -m unittest test.test_deplacement_ange.TestDeplacerJoueur -v` |
| Un seul test | `python -m unittest test.test_deplacement_ange.TestDeplacerJoueur.test_comite_ne_peut_pas_deplacer -v` |

