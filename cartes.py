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
    
    
    def actualiser(self, poule):
        # Mise à jour de la carte: seuls les joueurs sont recrées et seulement s'ils ont changé
        self.poule = poule
        self.titre.configure(text=poule.nom + "  (" + str(len(poule.joueurs)) + " joueurs)")
        
        signature = self._calculer_signature(poule)
        
        if signature == self._signature:
            return 
        self._signature = signature
        
        
        for bloc in self._blocs_joueurs:
            # on ne detruit que le bloc dans lequel on se trouve
            bloc.destroy()
        self._blocs_joueurs = []
        
        est_orga = self.app.utilisateur.est_organisateur()
        abandons = poule.joueurs_abandonnes

        for joueur in poule.joueurs:
            suffixe = " [Abandon]" if joueur.numero_licence in abandons else ""
            
            bloc = ctk.CTkLabel(
                self.zone_joueurs,
                text=joueur.nom_complet + suffixe + "\n" + str(joueur.club) + " - " + str(joueur.classement),
                corner_radius=6, fg_color=self.app.COULEUR_JOUEUR,
                padx=8, pady=6, justify="left", anchor="w", wraplength=190
            )
            bloc.pack(pady=3, padx=8, fill="x")
            
            if est_orga:
                bloc.bind("<Button-3>", lambda e, j = joueur: self.app.menu_deplacer(e, j))
                bloc.bind("<Button-2>", lambda e, j = joueur: self.app.menu_deplacer(e, j))
            self._blocs_joueurs.append(bloc)