import os
import tkinter as tk
import customtkinter as ctk
from interface import style
from tkinter import filedialog, messagebox, ttk
from libs.gestion_accueil import GestionAccueil
from libs.gestion_excel import GestionExcel
from libs.exceptions import JoueurIntrouvable, PermissionRefuseeError


class Joueurs(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, fg_color="transparent")
        self.app = app
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        est_orga = self.app.utilisateur.est_organisateur()

        # Barre de menus : les actions moins fréquentes sont rangées dans des menus déroulants
        self.barre_menus = ctk.CTkFrame(self, height=36)
        self.btn_menu_fichier, self.menu_fichier = self.creer_menu("Fichier")
        self.menu_fichier.add_command(label="Charger les joueurs", command=self.charger_joueurs)
        self.menu_fichier.add_command(label="Changer de fichier...", command=self.choisir_fichier)
        self.menu_fichier.add_separator()
        self.menu_fichier.add_command(label="Restaurer une sauvegarde...", command=self.ouvrir_fenetre_restauration)
        self.btn_menu_inscriptions, self.menu_inscriptions = self.creer_menu("Inscriptions")
        self.menu_inscriptions.add_command(label="Clôturer les inscriptions de ce tableau", command=self.basculer_cloture)
        self.btn_menu_affichage, self.menu_affichage = self.creer_menu("Affichage")
        self.filtre_presence = tk.StringVar(value=GestionAccueil.FILTRES_PRESENCE[0])
        for filtre in GestionAccueil.FILTRES_PRESENCE:
            self.menu_affichage.add_radiobutton(label=filtre, variable=self.filtre_presence, value=filtre,
                                                command=self.actualiser)
        if not est_orga:
            for index in (0, 1, 3):
                self.menu_fichier.entryconfig(index, state="disabled")
            self.menu_inscriptions.entryconfig(0, state="disabled")
        self.label_fichier = ctk.CTkLabel(self.barre_menus, text="Fichier : " + self.app.fichier_joueurs, text_color="gray70")

        # Barre d'accueil : ce qu'on utilise tout le temps le jour J
        self.barre_accueil = ctk.CTkFrame(self)
        self.label_licence = ctk.CTkLabel(self.barre_accueil, text="Licence :")
        self.champ_licence_paiement = ctk.CTkEntry(self.barre_accueil, width=120, placeholder_text="Ex : 67890")
        self.btn_paiement = ctk.CTkButton(self.barre_accueil, text="Valider paiement", width=130,
                                          command=self.valider_paiement_joueur)
        self.btn_presence = ctk.CTkButton(self.barre_accueil, text="Présent / Absent", width=130, fg_color=style.SECONDAIRE,
                                          command=self.basculer_presence)
        self.btn_effacer = ctk.CTkButton(self.barre_accueil, text="Effacer", width=70, fg_color=style.SECONDAIRE,
                                         command=self.effacer_recherche)
        self.champ_recherche = ctk.CTkEntry(self.barre_accueil, width=240, placeholder_text="Rechercher : nom, prénom ou licence")
        self.champ_recherche.bind("<KeyRelease>", self.actualiser)
        self.resume = ctk.CTkLabel(self, text="", anchor="w")
        self.cadre_tableau = ctk.CTkFrame(self, fg_color="transparent")

        # Une colonne par information du joueur, avec sa largeur en pixels.
        colonnes = {"Nom": 115, "Prénom": 105, "Licence": 85, "Club": 140, "Tableaux": 180,
                    "Classement": 105, "Âge": 55, "Paiement": 145, "Présence": 95}

        theme = ttk.Style(self)
        theme.theme_use("clam")
        theme.configure("Joueurs.Treeview", background="#202020", fieldbackground="#202020",
                        foreground="white", rowheight=30, borderwidth=0)
        theme.configure("Joueurs.Treeview.Heading", background="#343e49", foreground="white",
                        font=("Segoe UI", 10, "bold"), padding=6)
        theme.map("Joueurs.Treeview.Heading", background=[("active", "#405369")])
        theme.map("Joueurs.Treeview", background=[("selected", "#1f6aa5")])

        self.zone_joueurs = ttk.Treeview(self.cadre_tableau, columns=list(colonnes), show="headings",
                                         style="Joueurs.Treeview", selectmode="browse")
        for nom, largeur in colonnes.items():
            self.zone_joueurs.heading(nom, text=nom)
            self.zone_joueurs.column(nom, width=largeur, minwidth=largeur, anchor="center")
        self.zone_joueurs.tag_configure("paire", background="#2b2b2b")

        self.vertical = ctk.CTkScrollbar(self.cadre_tableau, command=self.zone_joueurs.yview)
        self.horizontal = ctk.CTkScrollbar(self.cadre_tableau, orientation="horizontal",
                                           command=self.zone_joueurs.xview)
        self.zone_joueurs.configure(yscrollcommand=self.vertical.set, xscrollcommand=self.horizontal.set)

    def creer_menu(self, titre):
        """Un bouton de la barre de menus qui ouvre un menu déroulant juste en dessous de lui."""
        sombre = ctk.get_appearance_mode() == "Dark"
        bouton = ctk.CTkButton(self.barre_menus, text=f"{titre}  ▾", width=100, height=28, corner_radius=6,
                               fg_color="transparent", hover_color=style.COULEUR_JOUEUR,
                               text_color=("gray10", "gray90"))
        menu = tk.Menu(self, tearoff=0, bd=0, relief="flat", font=("Segoe UI", 11),
                       bg="#2b2b2b" if sombre else "#f2f2f2", fg="white" if sombre else "black",
                       activebackground="#1f6aa5", activeforeground="white",
                       selectcolor="white" if sombre else "black")
        bouton.configure(command=lambda: menu.tk_popup(bouton.winfo_rootx(), bouton.winfo_rooty() + bouton.winfo_height()))
        return bouton, menu

    def placer_widgets(self):
        self.barre_menus.pack(fill="x", padx=style.MARGE, pady=(style.MARGE, 6))
        for bouton in (self.btn_menu_fichier, self.btn_menu_inscriptions, self.btn_menu_affichage):
            bouton.pack(side="left", padx=(6, 0), pady=4)
        self.label_fichier.pack(side="right", padx=10)
        self.barre_accueil.pack(fill="x", padx=style.MARGE, pady=(0, 6))
        self.label_licence.pack(side="left", padx=(10, 4), pady=8)
        self.champ_licence_paiement.pack(side="left", padx=4, pady=8)
        self.btn_paiement.pack(side="left", padx=4, pady=8)
        self.btn_presence.pack(side="left", padx=4, pady=8)
        self.btn_effacer.pack(side="right", padx=(4, 10), pady=8)
        self.champ_recherche.pack(side="right", padx=4, pady=8)
        self.resume.pack(fill="x", padx=style.MARGE)
        self.cadre_tableau.pack(fill="both", expand=True, padx=style.MARGE, pady=(0, style.MARGE))
        self.vertical.pack(side="right", fill="y")
        self.horizontal.pack(side="bottom", fill="x")
        self.zone_joueurs.pack(fill="both", expand=True)

    def actualiser(self, event=None):
        "liste des joueurs triée par nom et recherche par nom, prénom ou numéro de licence"
        tableau = self.app.tableau_actif()
        inscrits = tableau.recup_joueurs_inscrits()
        total_tournoi = len(self.app.tournoi.recup_tous_les_joueurs())
        self.menu_inscriptions.entryconfig(0, label="Rouvrir les inscriptions de ce tableau" if tableau.inscriptions_closes
                                           else "Clôturer les inscriptions de ce tableau")

        # Tri par ordre alphabétique : nom, puis prénom
        inscrits = sorted(inscrits, key=lambda joueur: (joueur.nom.lower(), joueur.prenom.lower()))

        # Recherche : on garde les joueurs dont le nom, le prénom ou la licence contient le texte tapé
        recherche = self.champ_recherche.get().strip().lower()
        if recherche != "":
            inscrits = [j for j in inscrits if self._correspond_a_recherche(j, recherche)]

        # Présence : tous, absents en premier, seulement les absents ou seulement les présents
        filtre = self.filtre_presence.get()
        self.btn_menu_affichage.configure(text="Affichage  ▾" if filtre == "Tous" else f"Affichage : {filtre.lower()}  ▾")
        nb_absents = len([j for j in inscrits if not j.present])
        inscrits = GestionAccueil.trier_par_presence(inscrits, filtre)

        if total_tournoi == 0:
            texte = "Aucun joueur chargé. Cliquez sur « Charger les joueurs »."
        elif recherche != "" and len(inscrits) == 0:
            texte = f"Aucun joueur ne correspond à « {recherche} » dans le tableau {tableau.nom}."
        elif len(inscrits) == 0 and filtre != "Tous":
            texte = f"Aucun joueur pour « {filtre} » dans le tableau {tableau.nom}."
        elif len(inscrits) == 0:
            texte = f"Aucun joueur inscrit dans le tableau {tableau.nom}."
        else:
            absents = f" — {nb_absents} absent(s)" if filtre == "Tous" else f" — affichage : {filtre.lower()}"
            if recherche != "":
                texte = f"Tableau {tableau.nom} — {len(inscrits)} joueur(s) trouvé(s) pour « {recherche} »{absents} "
            else:
                texte = f"Tableau {tableau.nom} — {len(inscrits)} joueur(s) inscrit(s){absents} "

        self.resume.configure(text=texte)
        self.zone_joueurs.delete(*self.zone_joueurs.get_children())
        for numero, j in enumerate(inscrits):
            paiement = f"{j.statut_financier} ({j.montant_inscription} €)"
            presence = "Présent" if j.present else "Absent"
            ligne = (j.nom, j.prenom, j.numero_de_licence, j.club, j.tableau_demande,
                     j.classement, j.age, paiement, presence)
            couleur = "paire" if numero % 2 == 0 else "impaire"
            self.zone_joueurs.insert("", "end", values=ligne, tags=(couleur,))

    @staticmethod
    def _correspond_a_recherche(joueur, recherche):
        """Vrai si le texte cherché est dans le nom, le prénom, « prénom nom », « nom prénom » ou la licence."""
        textes = (
            joueur.nom.lower(),
            joueur.prenom.lower(),
            joueur.nom_complet.lower(),
            f"{joueur.nom} {joueur.prenom}".lower(),
            str(joueur.numero_de_licence),
        )
        for texte in textes:
            if recherche in texte:
                return True
        return False

    def effacer_recherche(self):
        self.champ_recherche.delete(0, "end")
        self.actualiser()

    def choisir_fichier(self):
        nouveau = filedialog.askopenfilename(filetypes=[("Fichiers Excel", "*.xlsx")])
        if nouveau != "":
            self.charger_joueurs(nouveau)

    def charger_joueurs(self, chemin=None):
        chemin = chemin or self.app.fichier_joueurs
        try:
            joueurs_dico = GestionExcel.lire_joueurs(chemin)
            if not joueurs_dico:
                raise ValueError("Le fichier ne contient aucun joueur.")
            if len(self.app.tournoi.recup_tous_les_joueurs()) == 0:
                self.app.accueil.recommencer(joueurs_dico)
            else:
                choix = messagebox.askyesnocancel(
                    "Charger les joueurs",
                    "Un tournoi est en cours.\n\n"
                    "Oui : ajouter seulement les nouveaux joueurs (paiements, poules et scores sont gardés).\n"
                    "Non : recommencer avec ce fichier (l'ancien tournoi est archivé).\n"
                    "Annuler : ne rien faire.")
                if choix is None:
                    return
                if choix:
                    nouveaux = self.app.accueil.ajouter_nouveaux_joueurs(joueurs_dico)
                    messagebox.showinfo("Charger les joueurs", f"{len(nouveaux)} nouveau(x) joueur(s) ajouté(s).")
                else:
                    self.app.sauvegardes.archiver("avant_nouveau_fichier", "Avant de recommencer avec un nouveau fichier Excel")
                    self.app.accueil.recommencer(joueurs_dico)
                    self.app.tirages_manuels = {}
            self.app.fichier_joueurs = chemin
            self.label_fichier.configure(text="Fichier : " + chemin)
            self.app.sauvegarder_donnees()
            self.app.rafraichir_vues()

            if len(self.app.tournoi.erreurs_import) > 0:
                resume = "\n".join(self.app.tournoi.erreurs_import[:10])
                if len(self.app.tournoi.erreurs_import) > 10:
                    resume += f"\n... et {len(self.app.tournoi.erreurs_import) - 10} autre(s)."
                messagebox.showwarning("Inscriptions ignorées", resume)
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def valider_paiement_joueur(self):
        licence = self.champ_licence_paiement.get().strip()
        if licence == "":
            messagebox.showwarning("Attention", "Entrez un numéro de licence.")
            return

        try:
            joueur = self.app.tournoi.recup_joueur_licence(licence)
            joueur.valider_paiement()
            self.champ_licence_paiement.delete(0, "end")
            if not self.app.sauvegarder_donnees():
                return
            self.app.rafraichir_vues()
            messagebox.showinfo(
                "Paiement validé",
                f"{joueur.nom_complet} est maintenant 'Payé' ({joueur.montant_inscription} €)."
            )
        except Exception as erreur:
            messagebox.showerror("Erreur", str(erreur))

    def basculer_presence(self):
        licence = self.champ_licence_paiement.get().strip()
        if licence == "":
            messagebox.showwarning("Attention", "Entrez un numéro de licence.")
            return
        try:
            joueur = self.app.accueil.changer_presence(licence)
        except (JoueurIntrouvable, PermissionRefuseeError, ValueError) as erreur:
            messagebox.showerror("Erreur", str(erreur))
            return
        self.champ_licence_paiement.delete(0, "end")
        if not self.app.sauvegarder_donnees():
            return
        self.app.rafraichir_vues()
        etat = "présent" if joueur.present else "ABSENT : il ne sera pas placé dans les poules"
        messagebox.showinfo("Présence", f"{joueur.nom_complet} est {etat}.")

    def basculer_cloture(self):
        try:
            self.app.accueil.changer_cloture(self.app.nom_tableau_actif)
        except PermissionRefuseeError as erreur:
            messagebox.showerror("Accès refusé", str(erreur))
            return
        self.app.sauvegarder_donnees()
        self.app.rafraichir_vues()

    def ouvrir_fenetre_restauration(self):
        sauvegardes = self.app.sauvegardes
        choix = []
        if os.path.exists(sauvegardes.chemin_precedent):
            choix.append(("Juste avant la dernière action", sauvegardes.resumer(sauvegardes.chemin_precedent)))
        for resume in sauvegardes.lister_archives():
            choix.append(("Archive", resume))
        if len(choix) == 0:
            messagebox.showinfo("Restaurer une sauvegarde", "Aucune sauvegarde pour le moment.")
            return

        fenetre = ctk.CTkToplevel(self)
        fenetre.title("Restaurer une sauvegarde")
        fenetre.geometry("680x480")
        fenetre.transient(self.app)
        fenetre.after(50, lambda: fenetre.winfo_exists() and fenetre.grab_set())
        ctk.CTkLabel(fenetre, text="Le tournoi actuel est archivé avant la restauration : rien n'est perdu."
                     ).pack(anchor="w", padx=15, pady=(15, 8))
        liste = ctk.CTkScrollableFrame(fenetre)
        liste.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        for titre, resume in choix:
            ligne = ctk.CTkFrame(liste)
            ligne.pack(fill="x", pady=4)
            texte = f"{titre} — {resume['date']}"
            if resume["raison"]:
                texte += f"  ({resume['raison']})"
            texte += f"\n{resume['nb_joueurs']} joueur(s)"
            for ligne_etat in resume["etat"]:
                texte += f"\n   • {ligne_etat}"
            ctk.CTkLabel(ligne, text=texte, justify="left", anchor="w").pack(side="left", padx=10, pady=6)
            ctk.CTkButton(ligne, text="Restaurer", width=90, state="normal" if resume["lisible"] else "disabled",
                          command=lambda chemin=resume["chemin"]: self._restaurer(chemin, fenetre)).pack(side="right", padx=10)

    def _restaurer(self, chemin, fenetre):
        if not messagebox.askyesno("Restaurer", "Recharger cette sauvegarde ?", parent=fenetre):
            return
        try:
            tournoi, tirages, fichier = self.app.sauvegardes.charger(chemin)
            self.app.sauvegardes.archiver("avant_restauration", "Avant la restauration d'une autre sauvegarde")
        except (ValueError, OSError) as erreur:
            messagebox.showerror("Restaurer", str(erreur), parent=fenetre)
            return
        fenetre.destroy()
        self.app.remplacer_tournoi(tournoi, tirages, fichier)
        if not self.app.sauvegarder_donnees():
            return
        messagebox.showinfo("Restaurer", "La sauvegarde a été rechargée.")
