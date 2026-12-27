import customtkinter as ctk
from interface import style
from libs.exceptions import AuthentificationError


class Connexion(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, fg_color="transparent")
        self.app = app
        self.creer_widgets()
        self.placer_widgets()

    def creer_widgets(self):
        self.cadre = ctk.CTkFrame(self, width=360, height=300)
        self.titre = ctk.CTkLabel(
            self.cadre,
            text="Connexion au Tournoi",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        self.champ_user = ctk.CTkEntry(self.cadre, placeholder_text="Identifiant", width=240)
        self.champ_mdp = ctk.CTkEntry(self.cadre, placeholder_text="Mot de passe", show="*", width=240)
        self.champ_mdp.bind("<Return>", self.se_connecter)
        self.label_erreur_login = ctk.CTkLabel(self.cadre, text="", text_color=style.ERREUR)
        self.btn_connexion = ctk.CTkButton(self.cadre, text="Se connecter", width=240, command=self.se_connecter)

    def placer_widgets(self):
        self.cadre.place(relx=0.5, rely=0.5, anchor="center")
        self.titre.pack(pady=(25, 15), padx=40)
        self.champ_user.pack(pady=8, padx=40)
        self.champ_mdp.pack(pady=8, padx=40)
        self.label_erreur_login.pack(pady=5)
        self.btn_connexion.pack(pady=(10, 25))

    def se_connecter(self, event=None):
        username = self.champ_user.get()
        mot_de_passe = self.champ_mdp.get()

        try:
            self.app.utilisateur = self.app.auth.authentifier(username, mot_de_passe)
            self.app.tournoi.definir_utilisateur(self.app.utilisateur)
            self.app.creer_interface()
        except AuthentificationError as erreur:
            self.label_erreur_login.configure(text=str(erreur))
