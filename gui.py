import random
import libs.gestion_groupes
from tkinter import filedialog, messagebox
import customtkinter as ctk
from libs.gestion_donnees import TableauJoueurs
from libs.gestion_groupes import generate_groups
from libs.gestion_matchs import creer_matchs, enregistrer_excel
from libs.gestion_classements import lire_matchs_excel, determiner_vainqueurs_poules

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# VARIABLES GLOBALES 
fichier_joueurs = "data/joueurs.xlsx"
fichier_poules = "libs/generated_groups.xlsx"
fichier_resultats = "libs/resultats_tournoi.xlsx"

liste_matchs = []
cases_scores = []



# LES FONCTIONS DES BOUTONS


def choisir_fichier():
    global fichier_joueurs
    nouveau = filedialog.askopenfilename(filetypes=[("Fichiers Excel", "*.xlsx")])
    if nouveau != "":
        fichier_joueurs = nouveau
        label_fichier.configure(text="Fichier : " + nouveau)
        charger_joueurs()


def charger_joueurs():
    try:
        # On utilise TableauJoueurs de gestion_donnees.py
        gestionnaire = TableauJoueurs(fichier_joueurs)
        joueurs = gestionnaire.recup_tous_les_joueurs()

        zone_joueurs.delete("1.0", "end")
        zone_joueurs.insert("end", str(len(joueurs)) + " joueur(s) inscrit(s) :\n\n")

        for j in joueurs:
            ligne = "- " + j.prenom + " " + j.nom + " | Licence : " + str(j.numero_de_licence) + " | Club : " + str(j.club) + " | Classement : " + str(j.classement) + "\n"
            zone_joueurs.insert("end", ligne)

    except Exception as erreur:
        messagebox.showerror("Erreur", str(erreur))


def afficher_matchs():
    global cases_scores
    global liste_matchs
    liste_matchs = libs.gestion_groupes.liste_matchs
    
    for widget in zone_matchs.winfo_children():
        widget.destroy()
    cases_scores = []

    for match in liste_matchs:
        ligne = ctk.CTkFrame(zone_matchs)
        ligne.pack(fill="x", pady=4, padx=5)

        ctk.CTkLabel(ligne, text="[" + str(match.poule) + "]", width=80).pack(side="left", padx=5)
        ctk.CTkLabel(ligne, text=match.joueur1, width=170, anchor="e").pack(side="left", padx=5)

        case_1 = ctk.CTkEntry(ligne, width=45, justify="center")
        case_1.insert(0, "0")
        case_1.pack(side="left", padx=5)

        ctk.CTkLabel(ligne, text="-").pack(side="left")

        case_2 = ctk.CTkEntry(ligne, width=45, justify="center")
        case_2.insert(0, "0")
        case_2.pack(side="left", padx=5)

        ctk.CTkLabel(ligne, text=match.joueur2, width=170, anchor="w").pack(side="left", padx=5)

        cases_scores.append((match, case_1, case_2))


def remplir_scores_test():
    if len(cases_scores) == 0:
        messagebox.showwarning("Attention", "Générez d'abord les poules dans l'onglet 2.")
        return

    scores_possibles = [(3, 0), (3, 1), (3, 2), (0, 3), (1, 3), (2, 3)]
    for match, case_1, case_2 in cases_scores:
        choix = random.choice(scores_possibles)
        case_1.delete(0, "end")
        case_1.insert(0, str(choix[0]))
        case_2.delete(0, "end")
        case_2.insert(0, str(choix[1]))


def sauvegarder_scores():
    if len(liste_matchs) == 0:
        messagebox.showwarning("Attention", "Générez d'abord les poules.")
        return

    try:
        for match, case_1, case_2 in cases_scores:
            s1 = int(case_1.get())
            s2 = int(case_2.get())

            if s1 < 0 or s2 < 0 or ((s1 != 0 or s2 != 0) and s1 == s2):
                messagebox.showerror("Erreur", "Score invalide pour " + match.joueur1 + " vs " + match.joueur2)
                return

            match.score1 = s1
            match.score2 = s2

        # On utilise enregistrer_excel de gestion_matchs.py
        enregistrer_excel(liste_matchs, fichier_resultats)
        afficher_classement()
        messagebox.showinfo("Succès", "Scores enregistrés et classement mis à jour !")

    except ValueError:
        messagebox.showerror("Erreur", "Entrez uniquement des nombres entiers.")


def afficher_classement():
    try:
        # On utilise directement les fonctions de gestion_classements.py
        matchs = lire_matchs_excel(fichier_resultats)
        resultat = determiner_vainqueurs_poules(matchs)

        zone_classement.delete("1.0", "end")
        zone_classement.insert("end", resultat)

    except Exception as erreur:
        messagebox.showerror("Erreur", "Impossible d'afficher le classement : " + str(erreur))


def exporter_excel():
    if len(liste_matchs) == 0:
        messagebox.showerror("Erreur", "Générez les poules et enregistrez d'abord les scores.")
        return

    destination = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Fichier Excel", "*.xlsx")],
        initialfile="export_tournoi.xlsx"
    )
    if destination != "":
        # On réutilise directement enregistrer_excel de gestion_matchs.py
        enregistrer_excel(liste_matchs, destination)
        messagebox.showinfo("Export réussi", "Fichier sauvegardé sous :\n" + destination)


# CREATION DE LA FENETRE ET DES BOUTONS


fenetre = ctk.CTk()
fenetre.title("TTC Les Raquettes du Bois - Gestion de Tournoi")
fenetre.geometry("850x600")

barre_haut = ctk.CTkFrame(fenetre, fg_color="transparent")
barre_haut.pack(fill="x", padx=20, pady=15)

ctk.CTkLabel(barre_haut, text="Gestionnaire de Tournoi - Tennis de Table", font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")
ctk.CTkButton(barre_haut, text="Exporter en Excel...", fg_color="green", command=exporter_excel).pack(side="right")

onglets = ctk.CTkTabview(fenetre)
onglets.pack(padx=20, pady=10, fill="both", expand=True)

onglet_1 = onglets.add("1. Joueurs")
onglet_2 = onglets.add("2. Poules")
onglet_3 = onglets.add("3. Matchs & Scores")
onglet_4 = onglets.add("4. Classement")

onglet_2.configure(fg_color="#2B2B2B")

#  Onglet 1 
barre_1 = ctk.CTkFrame(onglet_1)
barre_1.pack(fill="x", padx=10, pady=10)
ctk.CTkButton(barre_1, text="Charger les joueurs", command=charger_joueurs).pack(side="left", padx=10, pady=10)
ctk.CTkButton(barre_1, text="Changer de fichier", fg_color="gray", command=choisir_fichier).pack(side="left", padx=5, pady=10)
label_fichier = ctk.CTkLabel(barre_1, text="Fichier : " + fichier_joueurs)
label_fichier.pack(side="right", padx=10)

zone_joueurs = ctk.CTkTextbox(onglet_1, font=ctk.CTkFont(family="Consolas", size=13))
zone_joueurs.pack(fill="both", expand=True, padx=10, pady=10)




"""

    Onglet 2 Depuis l'import de Generation_poules
    Debut
    
"""

barre_2 = ctk.CTkFrame(onglet_2, fg_color="#333333")
barre_2.pack(fill="x", padx=10, pady=10)
ctk.CTkLabel(barre_2, text="Joueurs par poule :", text_color="white").pack(side="left", padx=10, pady=10)
champ_taille = ctk.CTkEntry(barre_2, width=50, fg_color="#3B3B3B", text_color="white")
champ_taille.insert(0, "3")
champ_taille.pack(side="left", padx=5, pady=10)
ctk.CTkButton(barre_2, text="Générer les poules", command=libs.gestion_groupes.generer_poules).pack(side="left", padx=15, pady=10)
ctk.CTkLabel(barre_2, text="(Glissez-déposez un joueur vers une autre poule)", text_color="gray70").pack(side="right", padx=10)

zone_poules = ctk.CTkScrollableFrame(onglet_2, orientation="horizontal")
zone_poules.pack(fill="both", expand=True, padx=10, pady=10)

libs.gestion_groupes.initialiser_poules(
    fenetre,
    champ_taille,
    zone_poules,
    fichier_joueurs,
    fichier_poules,
    afficher_matchs
)

"""

    Fin

"""

#  Onglet 3 
barre_3 = ctk.CTkFrame(onglet_3)
barre_3.pack(fill="x", padx=10, pady=10)
ctk.CTkLabel(barre_3, text="Entrez les scores puis cliquez sur Enregistrer :").pack(side="left", padx=10, pady=10)
ctk.CTkButton(barre_3, text="Enregistrer les scores", command=sauvegarder_scores).pack(side="right", padx=10, pady=10)
ctk.CTkButton(barre_3, text="Scores aléatoires (Test)", fg_color="gray", command=remplir_scores_test).pack(side="right", padx=5, pady=10)

zone_matchs = ctk.CTkScrollableFrame(onglet_3)
zone_matchs.pack(fill="both", expand=True, padx=10, pady=10)

#  Onglet 4 
barre_4 = ctk.CTkFrame(onglet_4)
barre_4.pack(fill="x", padx=10, pady=10)
ctk.CTkButton(barre_4, text="Actualiser le classement", command=afficher_classement).pack(side="left", padx=10, pady=10)

zone_classement = ctk.CTkTextbox(onglet_4, font=ctk.CTkFont(family="Consolas", size=13))
zone_classement.pack(fill="both", expand=True, padx=10, pady=10)



fenetre.mainloop()
