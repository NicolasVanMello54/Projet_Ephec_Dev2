# fichier pour l'actualisation des cartes des poules
#chaque poule est créé une seule fois et est actualisé après quand on y ajoute des modifications


import customtkinter as ctk

class CartePoule(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(parent, corner_radius=10, fg_color=app.COULEUR_CARTE, border_width=2, border_color=app.COULEUR_CARTE)
        
        #initialisation des variables
        self.app = app
        self.poule = None
        self._signature = None
        self._blocs_joueurs = []
        
        self.titre = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=15, weight="bold"))
        self.titre.pack(pady=(10, 6), padx=10)
        self.zone_joueurs = ctk.CTkFrame(self, fg_color="transparent")
        self.zone_joueurs.pack(fill="x", pady=(0, 6))
        
    def _calculer_signature(self, poule):
        # si rien ne change dans la poule, on ne refait pas l'affichage
        
        abandons = poule.joueurs_abandonnes
        joueurs = tuple(
            (
                id(j),
                j.numero_de_licence in abandons,
                j.club, 
                j.classement
            ) 
            for j in poule.joueurs
        )
        
        return joueurs, self.app.utilisateur.est_organisateur()