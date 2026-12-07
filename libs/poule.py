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

    def _match_entre(self, joueur1, joueur2):
        # cherche le match qui oppose ces deux joueurs dans la poule
        id1 = joueur1.numero_de_licence
        id2 = joueur2.numero_de_licence

        for match in self.matchs:
            m1 = match.joueur1.numero_de_licence
            m2 = match.joueur2.numero_de_licence

            if (m1 == id1 and m2 == id2) or (m1 == id2 and m2 == id1):
                return match

        return None

    def determiner_vainqueur(self):
        #On compte les victoires de chaque joueur (avec sa licence comme cle)
        victoires = {}
        for joueur in self.joueurs:
            victoires[joueur.numero_de_licence] = 0

        for match in self.matchs:
            gagnant = match.get_vainqueur()
            if gagnant is not None:
                victoires[gagnant.numero_de_licence] += 1

        #On recupere les differents nombres de victoires du plus grand au plus petit
        niveaux_victoires = []
        for nb in victoires.values():
            if nb not in niveaux_victoires:
                niveaux_victoires.append(nb)
        niveaux_victoires.sort(reverse=True)

        classement = []
        notes_egalite = []

        #Pour chaque niveau de victoires, on regroupe les joueurs concernes
        for nb_v in niveaux_victoires:
            groupe = []
            for joueur in self.joueurs:
                if victoires[joueur.numero_de_licence] == nb_v:
                    groupe.append(joueur)

            #le joueur est seul avec ce nombre de victoires
            if len(groupe) == 1:
                classement.append(groupe[0])

            #egalite entre 2 joueurs -> on regarde leur match direct
            elif len(groupe) == 2:
                j1 = groupe[0]
                j2 = groupe[1]
                match = self._match_entre(j1, j2)

                gagnant = None
                if match is not None:
                    gagnant = match.get_vainqueur()

                if gagnant is not None and gagnant.numero_de_licence == j2.numero_de_licence:
                    classement.append(j2)
                    classement.append(j1)
                else:
                    classement.append(j1)
                    classement.append(j2)
                    if gagnant is None:
                        notes_egalite.append(
                            f"Match pas encore joué entre {j1.nom_complet} et {j2.nom_complet}."
                        )

            #egalite entre 3 joueurs ou plus -> rapports de sets puis de points
            else:
                stats = self.calculer_statistiques(groupe)
                rap_sets = self.calculer_rapport_sets(stats)
                rap_pts = self.calculer_rapport_points(stats)

                # petite fonction pour dire a sort() sur quoi trier chaque joueur
                def cle_tri(joueur):
                    licence = joueur.numero_de_licence
                    return (rap_sets[licence], rap_pts[licence])

                groupe.sort(key=cle_tri, reverse=True)

                for joueur in groupe:
                    classement.append(joueur)

                # on verifie que tous les matchs entre eux sont bien termines
                matchs_finis = True
                for i in range(len(groupe)):
                    for j in range(i + 1, len(groupe)):
                        match = self._match_entre(groupe[i], groupe[j])
                        if match is None or not match.est_termine:
                            matchs_finis = False

                # si tous les matchs sont finis et que deux joueurs ont exactement les memes ratios
                if matchs_finis:
                    for i in range(len(groupe) - 1):
                        j_a = groupe[i]
                        j_b = groupe[i + 1]
                        id_a = j_a.numero_de_licence
                        id_b = j_b.numero_de_licence

                        if rap_sets[id_a] == rap_sets[id_b] and rap_pts[id_a] == rap_pts[id_b]:
                            notes_egalite.append(
                                f"Égalité parfaite entre {j_a.nom_complet} et {j_b.nom_complet} -> tirage au sort."
                            )

        #On construit le texte final a afficher
        resultat = f"\n=== {self.nom} ===\n"
        position = 1

        for joueur in classement:
            nb_v = victoires[joueur.numero_de_licence]
            ligne = f"{position}. {joueur.nom_complet} - {nb_v} victoire(s)"
            if position <= 2:
                ligne += " (Qualifié)"
            resultat += ligne + "\n"
            position += 1

        for note in notes_egalite:
            resultat += f"   /!\\ {note}\n"

        return resultat