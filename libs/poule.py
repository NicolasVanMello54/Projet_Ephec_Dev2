"""
Reprise de :
- creer_matchs() (anciennement dans libs/gestion_matchs.py)
- determiner_vainqueurs_poules() (anciennement dans libs/gestion_classements.py)
Permet de gérer les matchs et le classement d'une poule directement en mémoire.
"""



from libs.match import Match


class Poule:
    def __init__(self, nom, joueurs):
        self.nom = nom
        self.joueurs = joueurs
        self.matchs = []
        # Dès qu'on crée une poule, on génère directement ses matchs
        self.creer_matchs()

    def creer_matchs(self):
        """Crée tous les matchs entre les joueurs de la poule"""
        self.matchs = []
        for i in range(len(self.joueurs)):
            for j in range(i + 1, len(self.joueurs)):
                match = Match(self.joueurs[i], self.joueurs[j], self.nom)
                self.matchs.append(match)

    def calculer_statistiques(self, joueurs_a_comparer):
        statistiques = {}

        for joueur in joueurs_a_comparer:
            statistiques[joueur.numero_de_licence] = {
                "sets_gagnes": 0,
                "sets_perdus": 0,
                "points_gagnes": 0,
                "points_perdus": 0
            }

        for match in self.matchs:
            if not match.est_termine:
                continue

            if (match.joueur1.numero_de_licence in statistiques
                    and match.joueur2.numero_de_licence in statistiques):

                for set_joue in match.sets:
                    statistiques[match.joueur1.numero_de_licence]["points_gagnes"] += set_joue.point1
                    statistiques[match.joueur1.numero_de_licence]["points_perdus"] += set_joue.point2

                    statistiques[match.joueur2.numero_de_licence]["points_gagnes"] += set_joue.point2
                    statistiques[match.joueur2.numero_de_licence]["points_perdus"] += set_joue.point1

                    if set_joue.gagnant_set() == 1:
                        statistiques[match.joueur1.numero_de_licence]["sets_gagnes"] += 1
                        statistiques[match.joueur2.numero_de_licence]["sets_perdus"] += 1
                    else:
                        statistiques[match.joueur2.numero_de_licence]["sets_gagnes"] += 1
                        statistiques[match.joueur1.numero_de_licence]["sets_perdus"] += 1

        return statistiques

    def calculer_rapport_sets(self, statistiques):
        rapports = {}

        for numero_licence, stats in statistiques.items():
            sets_gagnes = stats["sets_gagnes"]
            sets_perdus = stats["sets_perdus"]

            if sets_perdus == 0:
                rapport = float("inf") if sets_gagnes > 0 else 0
            else:
                rapport = sets_gagnes / sets_perdus

            rapports[numero_licence] = rapport

        return rapports

    def calculer_rapport_points(self, statistiques):
        rapports = {}

        for numero_licence, stats in statistiques.items():
            points_gagnes = stats["points_gagnes"]
            points_perdus = stats["points_perdus"]

            if points_perdus == 0:
                rapport = float("inf") if points_gagnes > 0 else 0
            else:
                rapport = points_gagnes / points_perdus

            rapports[numero_licence] = rapport

        return rapports

    def determiner_vainqueur(self):
        """Calcule les victoires et retourne le texte du classement de la poule."""

        # Dictionnaire pour compter les victoires de chaque joueur
        brouillon_scores = {}

        # Tous les joueurs commencent avec 0 victoire
        for joueur in self.joueurs:
            brouillon_scores[joueur.nom_complet] = 0

        # Compter les victoires des matchs terminés
        for match in self.matchs:
            gagnant = match.get_vainqueur()

            if gagnant is not None:
                brouillon_scores[gagnant.nom_complet] += 1

        # Préparer le résultat
        resultat = "\n" + self.nom + " :\n"

        for nom_joueur in brouillon_scores:
            victoires = brouillon_scores[nom_joueur]
            resultat += (
                    nom_joueur + " a " + str(victoires)
                    + " victoire(s)\n"
            )

        # Trouver le nombre maximum de victoires
        vainqueurs = []
        max_victoires = -1

        for nom_joueur in brouillon_scores:
            victoires_actuelles = brouillon_scores[nom_joueur]

            if victoires_actuelles > max_victoires:
                max_victoires = victoires_actuelles
                vainqueurs = [nom_joueur]

            elif victoires_actuelles == max_victoires:
                vainqueurs.append(nom_joueur)

        # Un seul joueur a le plus de victoires
        if len(vainqueurs) == 1:
            resultat += (
                    "Le vainqueur de la " + self.nom
                    + " est : " + vainqueurs[0] + "\n"
            )

        else:
            joueurs_a_departager = [
                joueur for joueur in self.joueurs
                if joueur.nom_complet in vainqueurs
            ]

            # Départager deux joueurs par confrontation directe
            if len(joueurs_a_departager) == 2:
                joueur1, joueur2 = joueurs_a_departager

                for match in self.matchs:
                    numeros = (
                        match.joueur1.numero_de_licence,
                        match.joueur2.numero_de_licence
                    )

                    numeros_recherches = (
                        joueur1.numero_de_licence,
                        joueur2.numero_de_licence
                    )

                    if set(numeros) == set(numeros_recherches):
                        gagnant = match.get_vainqueur()

                        if gagnant is not None:
                            resultat += (
                                    "Après confrontation directe, "
                                    + gagnant.nom_complet
                                    + " est devant.\n"
                            )
                        else:
                            resultat += (
                                "La confrontation directe "
                                "n'est pas terminée.\n"
                            )

                        break

            else:
                resultat += (
                    "Il y a une égalité entre plusieurs joueurs. "
                    "Un départage par les rapports de sets sera effectué.\n"
                )

        return resultat
