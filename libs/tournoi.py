"""
Reprise de :
- La classe TableauJoueurs et ses recherches (anciennement dans libs/gestion_donnees.py)
- La génération aléatoire des groupes (anciennement dans libs/gestion_groupes.py)
Centralise les joueurs, les poules et le classement global sans passer par des fichiers Excel intermédiaires.
"""




import argparse
import random
from tkinter import messagebox
import customtkinter as ctk
import sys

import openpyxl

import openpyxl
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
    
    
    def generated_groups(self, taille_poule=4):
        try:
            self._verifier_organisateur()
            if not isinstance(taille_poule, int) or taille_poule < 2 or taille_poule > len(self.joueurs):
                raise ValueError("La taille d'une poule doit être un entier supérieur ou égal à 2 ou ne dépasser le nombre de joueurs.")

            players = self.recup_tous_les_joueurs()
            if len(players) == 0:
                raise ValueError("Aucun joueur chargé pour créer les poules.")

            random.shuffle(players)

            groups = [players[i:i + taille_poule] for i in range(0, len(players), taille_poule)]
            groups = [
                [f"{player.prenom} {player.nom}" for player in group]
                for group in groups
            ]



            # 1. On stocke les poules dans le dictionnaire attendu par dessiner_poules
            global poules
            self.poules = {f"Poule {i + 1}": group for i, group in enumerate(groups)}
            poules = self.poules

            # 2. On dessine les poules dans l'interface graphique !
            self.dessiner_poules(self.poules)
            self.verifier_poules_seules(self.poules)

        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    def exporter_poules(self, output_file="data/generated_groups.xlsx"):
        """Crée le fichier Excel uniquement au moment de l'export"""
        if not self.poules:
            messagebox.showwarning("Attention", "Aucune poule à exporter. Générez-les d'abord.")
            return

        wb_out = Workbook()
        sheet_out = wb_out.active
        sheet_out.title = "Groups"

        noms_poules = list(self.poules.keys())
        listes_joueurs = list(self.poules.values())

        for col_idx, nom_poule in enumerate(noms_poules, start=1):
            sheet_out.cell(row=1, column=col_idx, value=nom_poule)

        max_rows = max(len(group) for group in listes_joueurs)
        for row_idx in range(max_rows):
            for col_idx, group in enumerate(listes_joueurs):
                cell_value = group[row_idx] if row_idx < len(group) else ""
                sheet_out.cell(row=row_idx + 2, column=col_idx + 1, value=cell_value)


        wb_out.save(output_file)
        messagebox.showinfo("Succès", f"Fichier Excel généré : {output_file}")

            
    
    fenetre = None
    champ_taille = None
    zone_poules = None
    fichier_joueurs = ""
    fichier_poules = ""
    afficher_matchs = None

    """
        - liste contenant tous les matchs, dictionnaire pour toutes les poules vu que'on aura - - des chaines de caractères et des listes
        - affichage: Poule1 : ["Alice", "Bob"]
    """

    liste_matchs = []
    poules = {}
    cadres_poules = {}
    poules_deja_seules = set()  #garder les listes des poules deja seules et eviter les doublons
    # drag_data = {"joueur": None, "poule_src": None, "fantome": None}  # données lorsqu'on deplacera chaque joueur
    
    def initialiser_poules(self, app, entree_taille, cadre_zone_poules, f_joueurs, f_poules, func_afficher_matchs):
        global fenetre, champ_taille, zone_poules, fichier_joueurs, fichier_poules, afficher_matchs
        
        # initialisation de chaque leemnt de la fenetre
        fenetre = app
        champ_taille = entree_taille
        zone_poules = cadre_zone_poules
        fichier_joueurs = f_joueurs
        fichier_poules = f_poules
        afficher_matchs = func_afficher_matchs
        
        
    def verifier_poules_seules(self, poules):
        poules_seules_actuelles = set()

        for nom_poule, joueurs in poules.items():
            if len(joueurs) == 1:
                poules_seules_actuelles.add(nom_poule)

        nouvelles_poules_seules = poules_seules_actuelles - self.poules_deja_seules

        if nouvelles_poules_seules:
            liste_txt = ", ".join(str(p) for p in sorted(nouvelles_poules_seules))
            messagebox.showwarning(
                "Joueur seul dans une poule",
                f"Attention : il n'y a qu'un seul joueur dans {liste_txt}.\nIl ne peut pas jouer seul !"
            )
            self.poules_deja_seules.update(nouvelles_poules_seules)

        self.poules_deja_seules.intersection_update(poules_seules_actuelles)

    def dessiner_poules(self, poules):
        global cadres_poules
        cadres_poules = {}

        for widget in zone_poules.winfo_children():
            widget.destroy()

        for idx, (nom_poule, joueurs) in enumerate(poules.items()):
            cadre = ctk.CTkScrollableFrame(zone_poules, corner_radius=8, width=180, height=640)
            cadre.grid(row=0, column=idx, padx=8, pady=8, sticky="ns")
            cadres_poules[nom_poule] = cadre

            ctk.CTkLabel(
                cadre,
                text=str(nom_poule),
                font=ctk.CTkFont(size=15, weight="bold")
            ).pack(pady=(5, 8), padx=10)

            for joueur in joueurs:
                lbl = ctk.CTkLabel(
                    cadre,
                    text=str(joueur),
                    corner_radius=6,
                    padx=10,
                    pady=6,
                    cursor="hand2",
                    wraplength=150
                )
                lbl.pack(pady=4, padx=6, fill="x")

                # lbl.bind("<ButtonPress-1>", lambda e, j=joueur, p=nom_poule: self.debut_drag(e, j, p))
                # lbl.bind("<B1-Motion>", self.pendant_drag)
                # lbl.bind("<ButtonRelease-1>", self.fin_drag)
    

    def generer_poules(self, fichier_joueurs, fichier_poules, taille):
        global liste_matchs, poules, poules_deja_seules

        if poules:
            confirmation = messagebox.askyesno(
                "Confirmation",
                "Des poules existent déjà.\nVoulez-vous vraiment régénérer les poules et écraser les modifications actuelles ?"
            )
            if not confirmation:
                return

        try:
            taille = int(champ_taille.get())
            if taille < 2:
                messagebox.showerror("Erreur", "Il faut au moins 2 joueurs par poule.")
                return

            poules_deja_seules.clear()

            self.generate_groups(fichier_joueurs, fichier_poules, group_length=taille)

            liste_matchs = self.creer_matchs(fichier_poules)

            poules = {}
            for match in liste_matchs:
                if match.poule not in poules:
                    poules[match.poule] = []
                if match.joueur1 not in poules[match.poule]:
                    poules[match.poule].append(match.joueur1)
                if match.joueur2 not in poules[match.poule]:
                    poules[match.poule].append(match.joueur2)

            self.dessiner_poules()

            self.afficher_matchs()
            self.verifier_poules_seules()
            messagebox.showinfo("Succès", "Les poules et les matchs sont prêts !")

        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))
            
            
                
                        

                    
            


                






        
        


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
    mon_tournoi.generated_groups(args.input, args.output, args.taille)

if __name__ == "__main__":
    main()
