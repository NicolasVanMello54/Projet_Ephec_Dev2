import argparse
from libs.tournoi import Tournoi
from libs.gestion_excel import GestionExcel
from libs.security.gestion_auth import GestionAuth
from tui import se_connecter
from libs.exceptions import DatasheetError, JoueurIntrouvable


def parse_arguments():
    parser = argparse.ArgumentParser(description="Gestion du tournoi de tennis de table")
    parser.add_argument("-a", "--afficher", action="store_true", help="Affiche la liste des joueurs")
    parser.add_argument("-n", "--nom", help="Affiche un seul joueur par son nom")
    parser.add_argument("-l", "--licence", help="Affiche un joueur par son numéro de licence")
    parser.add_argument("-m", "--matchs", action="store_true", help="Génère les poules, saisit les scores et calcule le classement")
    parser.add_argument("-t", "--taille", type=int, default=3, help="Nombre de joueurs par poule")
    parser.add_argument("-c", "--categorie", help="Nom du tableau (Jeunes, Débutants, Intermédiaires, Confirmés)")
    return parser.parse_args()


def saisir_scores(matchs, utilisateur):
    numero = 1
    for match in matchs:
        print(f"\nMatch {numero} - {match.poule}")
        print(f"{match.joueur1.nom_complet} contre {match.joueur2.nom_complet}")

        while True:
            try:
                saisie = input("Sets (ex: 11-7 11-5 11-8) : ").strip()
                sets = []
                for bloc in saisie.split():
                    p1, p2 = bloc.split("-")
                    sets.append((int(p1), int(p2)))
                match.definir_score(sets, utilisateur)
                break
            except ValueError as erreur:
                print(f"Erreur : {erreur}")
        numero += 1


def main():
    args = parse_arguments()

    organisateur = se_connecter(GestionAuth())
    if args.matchs and not organisateur.est_organisateur():
        print("Seul l’organisateur peut générer les poules.")
        return
    tournoi = Tournoi(utilisateur=organisateur)
    try:
        joueurs = GestionExcel.lire_joueurs("data/joueurs.xlsx")
        tournoi.ajouter_joueurs(joueurs)
        if args.categorie:
            tournoi.recup_tableau(args.categorie)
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
        if args.categorie:
            joueurs_affiches = tournoi.recup_joueurs_par_tableau(args.categorie)
        else:
            joueurs_affiches = tournoi.recup_tous_les_joueurs()
        for joueur in joueurs_affiches:
            print(joueur)

    elif args.matchs:
        tournoi.generer_poules(args.taille, nom_tableau=args.categorie)
        matchs = tournoi.recup_tous_les_matchs(nom_tableau=args.categorie)
        saisir_scores(matchs, organisateur)

        resultat = tournoi.determiner_classement_complet(nom_tableau=args.categorie)
        print(resultat)

        GestionExcel.enregistrer_excel(matchs, "resultats_tournoi.xlsx")
        print("Les résultats ont été enregistrés dans resultats_tournoi.xlsx")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as erreur:
        print(erreur)
