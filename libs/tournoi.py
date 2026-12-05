"""
Reprise de :
- La classe TableauJoueurs et ses recherches (anciennement dans libs/gestion_donnees.py)
- La génération aléatoire des groupes (anciennement dans libs/gestion_groupes.py)
Centralise les joueurs, les poules et le classement global sans passer par des fichiers Excel intermédiaires.
"""




import argparse
import random
import sys
from libs.gestion_excel import GestionExcel
from libs.poule import Poule
from libs.exceptions import JoueurIntrouvable
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError
from libs.security.utilisateur import Utilisateur
from openpyxl import Workbook   


class Tournoi:
    """Classe principale qui gère les joueurs, les poules et le classement"""

    def __init__(self,utilisateur=None):
        # Dictionnaire {numero_de_licence: objet Joueur} comme dans gestion_donnees.py
        self.joueurs = {}
        self.poules = []
        self.__utilisateur = utilisateur

    @property
    def utilisateur(self):
        return self.__utilisateur

    def definir_utilisateur(self, utilisateur):
        """Associe l'utilisateur connecté au tournoi."""
        self.__utilisateur = utilisateur


    def _verifier_organisateur(self):
        """Bloque l'action si aucun utilisateur n'est connecté ou s'il n'est pas organisateur."""
        if self.__utilisateur is None:
            raise PermissionRefuseeError("Vous devez être connecté en tant qu'organisateur.")
        self.__utilisateur.verifier_permission("organisateur")


    def ajouter_joueurs(self, dico_joueurs):
        """Charge un dictionnaire de joueurs dans le tournoi"""
        self.joueurs = dico_joueurs
        self.poules = []

    # Méthodes de recherche (reprises de TableauJoueurs) 

    def recup_tous_les_joueurs(self):
        """Retourne tous les joueurs sous forme de liste"""
        return list(self.joueurs.values())

    def recup_joueur_licence(self, numero_de_licence):
        """Récupère un joueur à partir de son numéro de licence"""
        for licence, joueur in self.joueurs.items():
            if str(licence) == str(numero_de_licence):
                return joueur
        raise JoueurIntrouvable(f"Le joueur avec le numéro de licence {numero_de_licence} est introuvable.")

    def recup_joueurs_par_nom(self, nom):
        """Récupère les joueurs dont le nom contient le texte recherché"""
        resultat = []
        for joueur in self.joueurs.values():
            if nom.lower() in joueur.nom.lower():
                resultat.append(joueur)
        return resultat

    def recup_joueurs_par_club(self, club):
        joueurs_du_club = []
        for joueur in self.joueurs.values():
            if joueur.club == club:
                joueurs_du_club.append(joueur)
        return joueurs_du_club

    def recup_joueurs_par_tableau(self, tableau):
        joueurs_du_tableau = []
        for joueur in self.joueurs.values():
            if joueur.tableau_demande == tableau:
                joueurs_du_tableau.append(joueur)
        return joueurs_du_tableau
    
    
    def generer_poules(self, input_file, output_file, taille_poule=4):
        try:
            self._verifier_organisateur()
            """Mélange les joueurs et les répartit dans des objets Poule selon la méthode du serpentin"""
            if not isinstance(taille_poule, int) or taille_poule < 2:
                raise ValueError("La taille d'une poule doit être un entier supérieur ou égal à 2.")

            players = self.recup_tous_les_joueurs()
            if len(players) == 0:
                raise ValueError("Aucun joueur chargé pour créer les poules.")

            random.shuffle(players)

            # Calcul du nombre total de poules en prenant uniquement la partie entière
            num_groups = (len(players) + taille_poule - 1) // taille_poule

            groups = []
            for i in range(num_groups):
                groups.append([])
            """
            Application du serpentin
                PRINCIPE DE LA MÉTHODE DU SERPENTIN : 
                    # Le serpentin consiste à répartir les joueurs classés par niveau en faisant des allers-retours
                    # entre les poules afin d'équilibrer leur force moyenne. 
                    # Exemple avec 3 poules et 6 joueurs classés (1 = meilleur, 6 = moins fort) :# - Tour 1 (Aller, de gauche à droite) : Joueur 1 -> Poule 1 | Joueur 2 -> Poule 2 | Joueur 3 -> Poule 3 # - Tour 2 (Retour, de droite à gauche) : Joueur 4 -> Poule 3 | Joueur 5 -> Poule 2 | Joueur 6 -> Poule 1 
            """ 
            poule_actuelle = 0
            sens = 1

            for player in players:
                groups[poule_actuelle].append(player)
                poule_actuelle = poule_actuelle + sens

                # Arrivée à la dernière poule : changement de direction
                if poule_actuelle == num_groups:
                    poule_actuelle = num_groups - 1
                    sens = -1

                # Retour à la première poule : changement de direction
                elif poule_actuelle == -1:
                    poule_actuelle = 0
                    sens = 1

            """Fin de l'implementation du serpentin"""

            wb_out = Workbook()
            sheet_out = wb_out.active
            sheet_out.title = "Groups"

            #colonne des poules
            for col_idx in range(1, len(groups) + 1):
                sheet_out.cell(
                    row=1,
                    column=col_idx,
                    value=f"Poule {col_idx}"
                )

            #ecriture des joueurs dans Excel
            max_rows = max(len(group) for group in groups)

            for row_idx in range(max_rows):

                for col_idx, group in enumerate(groups):

                    if row_idx < len(group):
                        player = group[row_idx]
                        cell_value = f"{player.prenom} {player.nom}"
                    else:
                        cell_value = ""

                    sheet_out.cell(
                        row=row_idx + 2,
                        column=col_idx + 1,
                        value=cell_value
                    )

            wb_out.save(output_file)

            print(
                f"Succès ! Le fichier des groupes a été créé : "
                f"{output_file}"
            )

        except Exception as e:
            print(
                f"Erreur : Une erreur inattendue s'est produite : {e}\n"
            )
            sys.exit(1)
        






        
        


    def recup_tous_les_matchs(self):
        """Retourne une seule liste avec tous les matchs de toutes les poules"""
        tous_les_matchs = []
        for poule in self.poules:
            for match in poule.matchs:
                tous_les_matchs.append(match)
        return tous_les_matchs

    def determiner_classement_complet(self):
        """Calcule le classement de toutes les poules"""
        if len(self.poules) == 0:
            return "Aucune poule générée."

        resultat_total = ""
        for poule in self.poules:
            resultat_total += poule.determiner_vainqueur()
        return resultat_total
    
   


def main():
    parser = argparse.ArgumentParser(description="Génération des groupes de joueurs en 1 contre 1")
    parser.add_argument("input", nargs="?", default="data/joueurs.xlsx", help="Le fichier Excel contenant les joueurs.")
    parser.add_argument("-o", "--output", default="data/generated_groups.xlsx", help="Nom du fichier Excel de sortie.")
    parser.add_argument("-t", "--taille", type=int, default=4, help="Nombre de joueurs par poule (4 par défaut).")
    args = parser.parse_args()

    # 1. Créer l'utilisateur organisateur et le tournoi
    admin = Utilisateur("Admin", "organisateur")
    mon_tournoi = Tournoi(utilisateur=admin)

    # 2. Charger les joueurs depuis data/joueurs.xlsx et les ajouter au tournoi
    dico_joueurs = GestionExcel.lire_joueurs(args.input)
    mon_tournoi.ajouter_joueurs(dico_joueurs)

    # 3. Générer les poules et créer le fichier Excel de sortie
    mon_tournoi.generer_poules(args.input, args.output, args.taille)

if __name__ == "__main__":
    main()
