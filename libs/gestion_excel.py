"""
Reprise uniquement des fonctions liées à Excel :
- lire_joueurs() (anciennement dans libs/gestion_donnees.py)
- enregistrer_excel() (anciennement dans libs/gestion_matchs.py)
Sert uniquement à l'import des joueurs au début et à l'export final des résultats.
"""




from openpyxl import load_workbook, Workbook
from libs.joueur import Joueur
from libs.exceptions import AllErrors


class GestionExcel:
    """S'occupe uniquement de lire et écrire les fichiers Excel"""

    @staticmethod
    def lire_joueurs(chemin_fichier):
        """Lit le fichier Excel et retourne un dictionnaire {licence: Joueur}"""
        AllErrors.verify_if_file_exists(chemin_fichier)

        wb = load_workbook(filename=chemin_fichier)
        feuille = wb.active
        joueurs = {}

        for ligne in feuille.iter_rows(min_row=2):
            nom = ligne[0].value
            prenom = ligne[1].value
            numero_de_licence = ligne[2].value
            club = ligne[3].value
            classement = ligne[4].value
            date_naissance = ligne[5].value
            tableau_demande = ligne[6].value

            # On ignore les lignes vides s'il y en a
            if nom is None:
                continue

            if len(ligne) > 7 and ligne[7].value is not None:
                statut_financier = ligne[7].value
            else:
                statut_financier = "Non payé"
                # considéré comme non Payé par sécurité

            joueur = Joueur(nom, prenom, numero_de_licence, club, classement, date_naissance, tableau_demande, statut_financier=statut_financier)
            joueurs[numero_de_licence] = joueur

        wb.close()
        return joueurs

    @staticmethod
    def enregistrer_excel(matchs, fichier_sortie):
        """Enregistre les matchs, les licences et le détail des sets dans un fichier Excel."""
        workbook = Workbook()
        feuille = workbook.active
        feuille.title = "Matchs et scores"

        # Titres des colonnes
        feuille.append([
            "Poule",
            "Licence 1",
            "Joueur 1",
            "Score 1",
            "Score 2",
            "Joueur 2",
            "Licence 2",
            "Détail des sets"
        ])

        for match in matchs:
            # On rassemble les scores de chaque set dans une liste (ex: ["11-7", "9-11", ...])
            liste_sets = []
            for s in match.sets:
                liste_sets.append(f"{s.point1}-{s.point2}")

            # On colle les sets avec " / " entre chaque (reste vide si le match n'est pas joue)
            detail_sets = " / ".join(liste_sets)

            feuille.append([
                match.poule,
                match.joueur1.numero_de_licence,
                match.joueur1.nom_complet,
                match.score1,
                match.score2,
                match.joueur2.nom_complet,
                match.joueur2.numero_de_licence,
                detail_sets
            ])

        # Ajuste automatiquement la largeur des colonnes selon le texte le plus long
        for colonne in feuille.columns:
            largeur_max = 0
            for cell in colonne:
                if cell.value is not None:
                    longueur = len(str(cell.value))
                    if longueur > largeur_max:
                        largeur_max = longueur
            feuille.column_dimensions[colonne[0].column_letter].width = largeur_max + 3

        workbook.save(fichier_sortie)
        workbook.close()