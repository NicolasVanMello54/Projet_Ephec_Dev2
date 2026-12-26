"""
Reprise uniquement des fonctions liées à Excel :
- lire_joueurs() (anciennement dans libs/gestion_donnees.py)
- enregistrer_excel() (anciennement dans libs/gestion_matchs.py)
Sert uniquement à l'import des joueurs au début et à l'export final des résultats.
"""



import os
from openpyxl import load_workbook, Workbook
from libs.joueur import Joueur
from libs.exceptions import AllErrors, DatasheetError


class GestionExcel:
    @staticmethod
    def _ajuster_colonnes(feuille):
        for colonne in feuille.columns:
            largeur_max = 0
            for cell in colonne:
                if cell.value is not None:
                    longueur = len(str(cell.value))
                    if longueur > largeur_max:
                        largeur_max = longueur
            feuille.column_dimensions[colonne[0].column_letter].width = largeur_max + 3

    @staticmethod
    def lire_joueurs(chemin_fichier: str) -> dict:
        """Lit la liste des joueurs dans le fichier Excel d'inscription

        PRE : aucune.
        POST : renvoie un dictionnaire {numéro de licence: Joueur}, un joueur par ligne remplie
               (les lignes entièrement vides sont ignorées). Le fichier Excel n'est pas modifié.
        Exceptions :
            FileNotFoundError si le fichier n'existe pas ;
            DatasheetError si une ligne n'a pas les 6 premières colonnes remplies
                (nom, prénom, licence, club, classement, date de naissance) ;
            ValueError si une date de naissance n'est pas au format AAAA-MM-JJ.
        """
        if not os.path.exists(chemin_fichier):
            raise FileNotFoundError(f"Le fichier '{chemin_fichier}' est introuvable.")

        wb = load_workbook(filename=chemin_fichier)
        feuille = wb.active
        joueurs = {}

        for numero_ligne, ligne in enumerate(feuille.iter_rows(min_row=2), start=2):
            valeurs = [cellule.value for cellule in ligne[:6]]
            if all(valeur is None for valeur in valeurs):
                continue        # ligne entièrement vide
            if any(valeur is None or str(valeur).strip() == "" for valeur in valeurs):
                wb.close()
                raise DatasheetError(f"Ligne {numero_ligne} incomplète : les 6 premières colonnes sont obligatoires.")

            nom = ligne[0].value
            prenom = ligne[1].value
            numero_de_licence = ligne[2].value
            club = ligne[3].value
            classement = ligne[4].value
            date_naissance = ligne[5].value
            tableau_demande = ligne[6].value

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
        workbook = Workbook()
        feuille = workbook.active
        feuille.title = "Matchs et scores"

        feuille.append([
            "Phase",
            "Poule",
            "Statut",
            "Licence 1",
            "Joueur 1",
            "Score 1",
            "Score 2",
            "Joueur 2",
            "Licence 2",
            "Détail des sets"
        ])

        for match in matchs:
            liste_sets = []
            for s in match.sets:
                liste_sets.append(f"{s.point1}-{s.point2}")
            detail_sets = " / ".join(liste_sets)

            feuille.append([
                match.phase,
                match.poule,
                match.statut,
                match.joueur1.numero_de_licence,
                match.joueur1.nom_complet,
                match.score1,
                match.score2,
                match.joueur2.nom_complet,
                match.joueur2.numero_de_licence,
                detail_sets
            ])

        GestionExcel._ajuster_colonnes(feuille)
        workbook.save(fichier_sortie)
        workbook.close()

    @staticmethod
    def generer_feuilles_match(matchs, fichier_sortie):
        workbook = Workbook()
        feuille = workbook.active
        feuille.title = "Feuilles de match"

        feuille.append([
            "ID Match",
            "Phase",
            "Poule / Tour",
            "Joueur 1",
            "Joueur 2",
            "Set 1",
            "Set 2",
            "Set 3",
            "Set 4",
            "Set 5",
            "Vainqueur",
            "Signatures"
        ])

        for match in matchs:
            feuille.append([
                match.identifiant,
                match.phase,
                match.poule,
                f"{match.joueur1.nom_complet} ({match.joueur1.club})",
                f"{match.joueur2.nom_complet} ({match.joueur2.club})",
                "", "", "", "", "", "", ""
            ])

        GestionExcel._ajuster_colonnes(feuille)
        workbook.save(fichier_sortie)
        workbook.close()