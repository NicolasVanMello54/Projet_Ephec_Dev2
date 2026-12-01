import argparse
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.exceptions import DatasheetError, JoueurIntrouvable


def parse_arguments():
    parser = argparse.ArgumentParser(description="Gestion du tournoi de tennis de table")
    parser.add_argument("-a", "--afficher", action="store_true", help="Affiche la liste des joueurs")
    parser.add_argument("-n", "--nom", help="Affiche un seul joueur par son nom")
    parser.add_argument("-l", "--licence", help="Affiche un joueur par son numéro de licence")
    parser.add_argument("-m", "--matchs", action="store_true", help="Génère les poules, saisit les scores et calcule le classement")
    parser.add_argument("-t", "--taille", type=int, default=3, help="Nombre de joueurs par poule")
    return parser.parse_args()


def saisir_scores(matchs):
    """Demande les scores de chaque match dans le terminal"""
    numero = 1
    for match in matchs:
        print(f"\nMatch {numero} - {match.poule}")
        print(f"{match.joueur1.nom_complet} contre {match.joueur2.nom_complet}")

        while True:
            try:
                score1 = int(input(f"Score de {match.joueur1.nom_complet} : "))
                score2 = int(input(f"Score de {match.joueur2.nom_complet} : "))
                match.definir_score(score1, score2)
                break
            except ValueError as erreur:
                print(f"Erreur : {erreur}")
        numero += 1


def main():
    args = parse_arguments()

    # On crée le tournoi et on charge les joueurs depuis Excel
    tournoi = Tournoi()
    try:
        joueurs = GestionExcel.lire_joueurs("data/joueurs.xlsx")
        tournoi.ajouter_joueurs(joueurs)
    except (DatasheetError, FileNotFoundError, ValueError) as erreur:
        print(f"{erreur}")
        return

    if args.licence:
        try:
            joueur = tournoi.recup_joueur_licence(args.licence)
            print(joueur)
        except JoueurIntrouvable as erreur:
            print(erreur)

    elif args.nom:
        resultat = tournoi.recup_joueurs_par_nom(args.nom)
        if len(resultat) > 0:
            for j in resultat:
                print(j)
        else:
            print(f"Aucun joueur trouvé avec le nom {args.nom}")

    elif args.afficher:
        for joueur in tournoi.recup_tous_les_joueurs():
            print(joueur)

    elif args.matchs:
        tournoi.generer_poules(args.taille)
        matchs = tournoi.recup_tous_les_matchs()
        saisir_scores(matchs)

        # On affiche le classement calculé directement en mémoire
        resultat = tournoi.determiner_classement_complet()
        print(resultat)

        # Export final en Excel
        GestionExcel.enregistrer_excel(matchs, "resultats_tournoi.xlsx")
        print("Les résultats ont été enregistrés dans resultats_tournoi.xlsx")


if __name__ == "__main__":
    main()