import argparse
import random
import sys
import customtkinter as ctk
from tkinter import messagebox
import openpyxl
from libs.gestion_matchs import creer_matchs
from openpyxl import Workbook
from libs.exceptions import AllErrors
from libs.gestion_donnees import TableauJoueurs

"""
    _____________________________________________________________________________________________________
    
                            Debut de la generation de generated_groups
                            
                            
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
          
    ____________________________________________________________________________________________________
    
"""
def generate_groups(input_file, output_file_path, group_length=4):
    try:
      
        AllErrors.verify_if_file_exists(input_file)
        gestionnaire = TableauJoueurs(input_file)
        players = gestionnaire.recup_tous_les_joueurs()

        if not players:
            print("Erreur : Le fichier ne contient aucun joueur valide.")
            sys.exit(1)

        if not isinstance(group_length, int) or group_length <= 0:
            print("Erreur : La taille d'une poule doit être un entier strictement positif.")
            sys.exit(1) 

        random.shuffle(players)

        #calcul du nbre total de poules en prenant uniquement la partie entière
        num_groups = (len(players) + group_length - 1) // group_length

     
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
        
"""
    _____________________________________________________________________________________________________
    
                            Fin de la generation de generated_groups
    ____________________________________________________________________________________________________
    
"""




"""
    Initialiser le GUI en mémoire
    J'evite ici de mettre les valeurs par defaut directement dans la fonction pour avoir un affichage plus lisible
    
"""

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
drag_data = {"joueur": None, "poule_src": None, "fantome": None}  # données lorsqu'on deplacera chaque joueur



# Mes variables globales seront modifiées lorsque je modifierai le classement
def initialiser_poules(app, entree_taille, cadre_zone_poules, f_joueurs, f_poules, func_afficher_matchs):
    global fenetre, champ_taille, zone_poules, fichier_joueurs, fichier_poules, afficher_matchs
    
    # initialisation de chaque leemnt de la fenetre
    fenetre = app
    champ_taille = entree_taille
    zone_poules = cadre_zone_poules
    fichier_joueurs = f_joueurs
    fichier_poules = f_poules
    afficher_matchs = func_afficher_matchs
    
    

"""
    _____________________________________________________________________________________________________
    
                           Verification des poules seules
                           
        Verifier les poules ne contenant qu'un seul joueur

        PRE :
            aucune

        POST :
            - Renvoi un message Warning lorsqu'on a un seul joueur dans une poule ou zero 
            - Cree la liste des poules contenant moins de 2 joueurs
            - Renvoi une nouvelle poule seule après modification lorsqu'il etait superieur à 2 avant
            - poules_seules_actuelles = {"Poule 1", "Poule 3"} (les deux n'ont qu'1 joueur)
            poules_deja_seules = {"Poule 1"}
            nouvelles_poules_seules = {"Poule 1", "Poule 3"} - {"Poule 1"}
            Retour: {"Poule 3"}    
    ____________________________________________________________________________________________________
    
"""
def verifier_poules_seules():
    global poules_deja_seules 
    
    poules_seules_actuelles = set()

    for nom_poule in poules:
        joueurs = poules[nom_poule]
        if len(joueurs) == 1:
            poules_seules_actuelles.add(nom_poule)
            
    nouvelles_poules_seules = poules_seules_actuelles - poules_deja_seules

    if nouvelles_poules_seules:
        liste_txt = ", ".join(str(p) for p in sorted(nouvelles_poules_seules))
        messagebox.showwarning(
            "Joueur seul dans une poule",
            f"Attention : il n'y a qu'un seul joueur dans {liste_txt}.\nIl ne peut pas jouer seul !"
        )
        poules_deja_seules.update(nouvelles_poules_seules)

    poules_deja_seules.intersection_update(poules_seules_actuelles)
    
"""
    _____________________________________________________________________________________________________
    
                            Fin de fonction
    ____________________________________________________________________________________________________
    
"""





"""
    _____________________________________________________________________________________________________
    
                            Dessinner les poules
        PRE : 
            "zone_poules" est un widget graphique valide.
            "poules" est un dictionnaire {nom_poule: liste_joueurs} 
        POST : 
            Réinitialise l'affichage de `zone_poules` et de `cadres_poules`
            Affiche chaque poule et ses joueurs déplaçables à la souris.
   
    ____________________________________________________________________________________________________
    
"""

def dessiner_poules():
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

            lbl.bind("<ButtonPress-1>", lambda e, j=joueur, p=nom_poule: debut_drag(e, j, p))
            lbl.bind("<B1-Motion>", pendant_drag)
            lbl.bind("<ButtonRelease-1>", fin_drag)
            

"""
    _____________________________________________________________________________________________________
    
                            Fin de dessin des poules
    ____________________________________________________________________________________________________
    
"""




"""
    _____________________________________________________________________________________________________
    
                           Debuter le Drag and Drop
    ____________________________________________________________________________________________________
    
"""
def debut_drag(event, joueur, poule_src):
    drag_data["joueur"] = joueur
    drag_data["poule_src"] = poule_src

    fantome = ctk.CTkLabel(
        fenetre,
        text=str(joueur),
        fg_color="#1f6aa5",
        corner_radius=6,
        padx=12,
        pady=6
    )
    fantome.place(
        x=event.x_root - fenetre.winfo_rootx() + 10,
        y=event.y_root - fenetre.winfo_rooty() + 10
    )
    drag_data["fantome"] = fantome
    
"""
    _____________________________________________________________________________________________________
    
                            Fin du Drag and Drop
    ____________________________________________________________________________________________________
    
"""



"""
    _____________________________________________________________________________________________________
    
                            ce qui se passe pendant le drag
    ____________________________________________________________________________________________________
    
"""
def pendant_drag(event):
    if drag_data["fantome"]:
        drag_data["fantome"].place(
            x=event.x_root - fenetre.winfo_rootx() + 10,
            y=event.y_root - fenetre.winfo_rooty() + 10
        )
        
"""
    _____________________________________________________________________________________________________
    
                             Fin de l'evennement
    ____________________________________________________________________________________________________
    
"""





"""
    _____________________________________________________________________________________________________
    
                            Depot de l'element qu'on a porté
    ____________________________________________________________________________________________________
    
"""



def fin_drag(event):
    global liste_matchs, poules
    try:
        if drag_data["fantome"]:
            drag_data["fantome"].destroy()
            drag_data["fantome"] = None

        joueur = drag_data["joueur"]
        poule_src = drag_data["poule_src"]
        drag_data["joueur"] = None
        drag_data["poule_src"] = None

        if not joueur or not poule_src or joueur not in poules.get(poule_src, []):
            return

        poule_cible = None
        for nom_poule, cadre in cadres_poules.items():
            x1 = cadre.winfo_rootx()
            y1 = cadre.winfo_rooty()
            x2 = x1 + cadre.winfo_width()
            y2 = y1 + cadre.winfo_height()
            if x1 <= event.x_root <= x2 and y1 <= event.y_root <= y2:
                poule_cible = nom_poule
                break

        if not poule_cible or poule_cible == poule_src:
            return

        """Deplacer le joueur dans le dictionnaire de poules"""
        poules[poule_src].remove(joueur)
        poules[poule_cible].append(joueur)

        """Reecriture du fichier Excel avec les nouvelles poules vu qu'on a modifié le classement"""
        wb = openpyxl.load_workbook(fichier_poules)
        ws = wb.active
        ws.delete_rows(1, ws.max_row)

        noms_poules = list(poules.keys())
        ws.append(noms_poules)

        max_joueurs = max((len(j) for j in poules.values()), default=0)
        for i in range(max_joueurs):
            ligne = [poules[p][i] if i < len(poules[p]) else None for p in noms_poules]
            ws.append(ligne)

        wb.save(fichier_poules)

        # 3. Recréer les matchs et rafraîchir l'interface
        liste_matchs = creer_matchs(fichier_poules)

        dessiner_poules()
        afficher_matchs()
        verifier_poules_seules()

    except Exception as erreur:
        import traceback
        traceback.print_exc()
        messagebox.showerror("Erreur déplacement", str(erreur))
        
        
"""
    _____________________________________________________________________________________________________
    
                            Fin de l'element porté
    ____________________________________________________________________________________________________
    
"""


def generer_poules():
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

        generate_groups(fichier_joueurs, fichier_poules, group_length=taille)

        liste_matchs = creer_matchs(fichier_poules)

        poules = {}
        for match in liste_matchs:
            if match.poule not in poules:
                poules[match.poule] = []
            if match.joueur1 not in poules[match.poule]:
                poules[match.poule].append(match.joueur1)
            if match.joueur2 not in poules[match.poule]:
                poules[match.poule].append(match.joueur2)

        dessiner_poules()

        afficher_matchs()
        verifier_poules_seules()
        messagebox.showinfo("Succès", "Les poules et les matchs sont prêts !")

    except Exception as erreur:
        messagebox.showerror("Erreur", str(erreur))
        
        
        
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
