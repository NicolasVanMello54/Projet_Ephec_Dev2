
import argparse
import random
import sys
from openpyxl import Workbook
from libs.exceptions import AllErrors
from libs.gestion_donnees import TableauJoueurs


def generate_groups(input_file, output_file_path, group_length=4):
    """
    Répartit aléatoirement les joueurs d'un fichier Excel en poules
    selon la méthode du serpentin pour des matchs en 1 contre 1.

    PRE :
        - Le fichier d'entrée existe et est au format Excel (.xlsx).
        - Le chemin de sortie est une destination valide.
        - La taille d'une poule est un entier strictement positif.

    POST :
        - Génère un fichier Excel contenant les joueurs répartis
          individuellement par colonnes (Poule 1, Poule 2, etc.).
        - Arrête le programme avec un message d'erreur si le fichier
          est introuvable, vide ou invalide.
    """

    try:
      
        AllErrors.verify_if_file_exists(input_file)

     
        gestionnaire = TableauJoueurs(input_file)
        players = gestionnaire.recup_tous_les_joueurs()

        if not players:
            print("Erreur : Le fichier ne contient aucun joueur valide.")
            sys.exit(1)

        if not isinstance(group_length, int) or group_length <= 0:
            print("Erreur : La taille d'une poule doit être un entier positif.")
            sys.exit(1)

        random.shuffle(players)

        # 5. Calcul du nombre total de poules
        num_groups = (len(players) + group_length - 1) // group_length

        # 6. Création des poules vides
        groups = []

        for i in range(num_groups):
            groups.append([])

        # 7. Répartition des joueurs selon la méthode du serpentin
        """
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

        wb_out.save(output_file_path)

        print(
            f"Succès ! Le fichier des groupes a été créé : "
            f"{output_file_path}"
        )

    except Exception as e:
        print(
            f"Erreur : Une erreur inattendue s'est produite : {e}\n"
        )
        sys.exit(1)


def main():

    parser = argparse.ArgumentParser(
        description="Génération des groupes de joueurs en 1 contre 1"
    )

    parser.add_argument(
        "input",
        nargs="?",
        default="joueurs.xlsx",
        help="Le fichier Excel contenant les joueurs."
    )

    parser.add_argument(
        "-o",
        "--output",
        default="generated_groups.xlsx",
        help="Nom du fichier Excel de sortie."
    )

    parser.add_argument(
        "-t",
        "--taille",
        type=int,
        default=4,
        help="Nombre de joueurs par poule (4 par défaut)."
    )

    args = parser.parse_args()

    generate_groups(
        args.input,
        args.output,
        args.taille
    )


if __name__ == "__main__":
    main()
