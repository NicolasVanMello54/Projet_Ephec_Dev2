"""
Reprise de :
- creer_matchs() (anciennement dans libs/gestion_matchs.py)
- determiner_vainqueurs_poules() (anciennement dans libs/gestion_classements.py)
Permet de gérer les matchs et le classement d'une poule directement en mémoire.
"""



from libs.match import Match


class Poule:
    def __init__(self, nom, joueurs, tableau = None):
        self.nom = nom
        self.joueurs = joueurs
        self.matchs = []
        self.tableau = tableau # reference pour la categorie de joueur qu'on voudrait mettre [Jeunes, Debutants]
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

    def est_terminee(self):
        # Verifie que tous les matchs de la poule sont bien finis
        if len(self.matchs) == 0:
            return False

        for match in self.matchs:
            if not match.est_termine:
                return False
        return True

    def recup_classement(self):
        # On garde exactement le meme calcul qu'avant, mais on renvoie les objets Joueur
        victoires = {}
        for joueur in self.joueurs:
            victoires[joueur.numero_de_licence] = 0

        for match in self.matchs:
            gagnant = match.get_vainqueur()
            if gagnant is not None:
                victoires[gagnant.numero_de_licence] += 1

        niveaux_victoires = []
        for nb in victoires.values():
            if nb not in niveaux_victoires:
                niveaux_victoires.append(nb)
        niveaux_victoires.sort(reverse=True)

        classement = []
        notes_egalite = []

        for nb_v in niveaux_victoires:
            groupe = []
            for joueur in self.joueurs:
                if victoires[joueur.numero_de_licence] == nb_v:
                    groupe.append(joueur)

            if len(groupe) == 1:
                classement.append(groupe[0])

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

            else:
                stats = self.calculer_statistiques(groupe)
                rap_sets = self.calculer_rapport_sets(stats)
                rap_pts = self.calculer_rapport_points(stats)

                def cle_tri(joueur):
                    licence = joueur.numero_de_licence
                    return (rap_sets[licence], rap_pts[licence])

                groupe.sort(key=cle_tri, reverse=True)

                for joueur in groupe:
                    classement.append(joueur)

                matchs_finis = True
                for i in range(len(groupe)):
                    for j in range(i + 1, len(groupe)):
                        match = self._match_entre(groupe[i], groupe[j])
                        if match is None or not match.est_termine:
                            matchs_finis = False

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

        return classement, victoires, notes_egalite

    def recup_qualifies(self):
        # RM-07 : on renvoie le 1er et le 2e de la poule
        if not self.est_terminee():
            raise ValueError(f"La poule '{self.nom}' n'est pas encore terminée.")

        classement, _, _ = self.recup_classement()
        if len(classement) < 2:
            raise ValueError(f"Pas assez de joueurs dans la poule '{self.nom}'.")

        return classement[0], classement[1]

    def determiner_vainqueur(self):
        classement, victoires, notes_egalite = self.recup_classement()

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