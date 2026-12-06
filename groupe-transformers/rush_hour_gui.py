"""
Rush Hour - interface graphique (Tkinter)

Lancer :   python rush_hour_gui.py
(rush_hour.py doit être dans le même dossier)

Un coup = 3 listes déroulantes (voiture, direction, longueur) + bouton Valider.
  - changer la voiture remet les deux autres listes à zéro ;
  - changer la direction remet la longueur à zéro ;
  - Valider avec une liste vide affiche un message d'erreur.
"""

import tkinter as tk
from tkinter import ttk

from rush_hour import DEPLACEMENTS, GAGNE, TAILLE, exemple

# ------------------------------------------------------------------ apparence
CASE = 84            # taille d'une case en pixels
MARGE = 26           # marge autour du plateau
MARGE_SORTIE = 96    # place à droite pour la sortie
POLICE = "Segoe UI"

FOND = "#161826"
PLATEAU = "#232740"
CASE_A = "#2b3050"
CASE_B = "#262a47"
BORD = "#3b4170"
TEXTE = "#eceefc"
DISCRET = "#8d93b8"
ROUGE = "#ff4d5e"
VERT = "#5fd38d"
ERREUR = "#ff7b7b"
COULEURS = ["#4cc9f0", "#f9c74f", "#90be6d", "#b388eb",
            "#f8961e", "#43aa8b", "#ff8fab", "#8d99ae"]

# ------------------------------------------------------------------ listes
CHAMPS = ("voiture", "direction", "longueur")
TITRES = {"voiture": "VOITURE", "direction": "DIRECTION", "longueur": "LONGUEUR"}
VIDE = {                                   # texte affiché quand rien n'est choisi
    "voiture": "Choisir une voiture",
    "direction": "Choisir une direction",
    "longueur": "Choisir une longueur",
}
A_CHOISIR = {"voiture": "la voiture", "direction": "la direction", "longueur": "la longueur"}
NOMS_DIRECTIONS = {"H": "H - Haut", "B": "B - Bas", "G": "G - Gauche", "D": "D - Droite"}
ORDRE_DIRECTIONS = "HBGD"


# ------------------------------------------------------------------ fonctions utiles
def directions_possibles(jeu, nom):
    """Directions où la voiture peut vraiment bouger (les autres sont enlevées)."""
    dispo = {c.direction for c in jeu.coups() if c.voiture == nom}
    return [d for d in ORDRE_DIRECTIONS if d in dispo]


def longueurs_possibles(jeu, nom, direction):
    """[(longueur, etat), ...] pour cette voiture et cette direction."""
    return [(c.longueur, c.etat) for c in jeu.coups()
            if c.voiture == nom and c.direction == direction]


def champs_manquants(valeurs):
    """Liste des listes déroulantes non sélectionnées."""
    return [champ for champ in CHAMPS if valeurs[champ] in ("", VIDE[champ])]


def assombrir(couleur, facteur=0.62):
    r, g, b = (int(couleur[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02x}{:02x}{:02x}".format(int(r * facteur), int(g * facteur), int(b * facteur))


def rect_arrondi(canvas, x1, y1, x2, y2, r, **options):
    """Rectangle aux coins arrondis (polygone lissé)."""
    points = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
              x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
              x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(points, smooth=True, **options)


# ------------------------------------------------------------------ application
class Application:
    def __init__(self, racine):
        self.racine = racine
        self.depart = exemple()
        self.jeu = self.depart
        self.historique = []        # pile des positions précédentes (bouton Annuler)
        self.nb_coups = 0
        self.dernier_coup = None
        self.anime = False
        self.couleurs = {
            v.nom: ROUGE if i == 0 else COULEURS[(i - 1) % len(COULEURS)]
            for i, v in enumerate(self.jeu.voitures)
        }

        racine.title("Rush Hour")
        racine.configure(bg=FOND)
        racine.resizable(False, False)
        self._styles()
        self._construire()
        self.reinitialiser_choix()
        self.maj_infos()
        self.dessiner()
        racine.bind("<Return>", lambda _evenement: self.valider())

    # ---------- construction de la fenêtre
    def _styles(self):
        style = ttk.Style(self.racine)
        style.theme_use("clam")
        style.configure("TCombobox", fieldbackground=PLATEAU, background=CASE_A,
                        foreground=TEXTE, arrowcolor=TEXTE, bordercolor=BORD,
                        lightcolor=PLATEAU, darkcolor=PLATEAU, padding=6)
        style.map("TCombobox",
                  fieldbackground=[("readonly", PLATEAU)],
                  foreground=[("readonly", TEXTE)],
                  selectbackground=[("readonly", PLATEAU)],
                  selectforeground=[("readonly", TEXTE)],
                  background=[("active", "#3a4070")])
        for nom, fond, survol in (("Valider.TButton", ROUGE, "#ff6a78"),
                                  ("Doux.TButton", CASE_A, "#3a4070")):
            style.configure(nom, background=fond, foreground="white",
                            font=(POLICE, 11, "bold"), padding=(14, 9), borderwidth=0)
            style.map(nom, background=[("disabled", "#2f3350"), ("active", survol)],
                      foreground=[("disabled", "#7b80a3")])
        self.racine.option_add("*TCombobox*Listbox.background", PLATEAU)
        self.racine.option_add("*TCombobox*Listbox.foreground", TEXTE)
        self.racine.option_add("*TCombobox*Listbox.selectBackground", ROUGE)
        self.racine.option_add("*TCombobox*Listbox.selectForeground", "white")
        self.racine.option_add("*TCombobox*Listbox.font", (POLICE, 11))

    def _construire(self):
        largeur = 2 * MARGE + TAILLE * CASE + MARGE_SORTIE
        hauteur = 2 * MARGE + TAILLE * CASE
        self.canvas = tk.Canvas(self.racine, width=largeur, height=hauteur,
                                bg=FOND, highlightthickness=0)
        self.canvas.grid(row=0, column=0, padx=(20, 10), pady=20)

        panneau = tk.Frame(self.racine, bg=FOND)
        panneau.grid(row=0, column=1, sticky="n", padx=(10, 24), pady=20)

        tk.Label(panneau, text="RUSH HOUR", font=(POLICE, 24, "bold"),
                 fg=TEXTE, bg=FOND).pack(anchor="w")
        tk.Label(panneau, text="Fais sortir la voiture rouge (V0)",
                 font=(POLICE, 11), fg=DISCRET, bg=FOND).pack(anchor="w", pady=(0, 14))

        self.vars = {}
        self.listes = {}
        for champ in CHAMPS:
            tk.Label(panneau, text=TITRES[champ], font=(POLICE, 9, "bold"),
                     fg=DISCRET, bg=FOND).pack(anchor="w", pady=(10, 3))
            var = tk.StringVar()
            liste = ttk.Combobox(panneau, textvariable=var, state="readonly",
                                 width=26, font=(POLICE, 11))
            liste.pack(anchor="w")
            liste.bind("<<ComboboxSelected>>", lambda _e, c=champ: self.choix_change(c))
            self.vars[champ] = var
            self.listes[champ] = liste

        self.btn_valider = ttk.Button(panneau, text="Valider", style="Valider.TButton",
                                      command=self.valider)
        self.btn_valider.pack(fill="x", pady=(20, 8))

        rangee = tk.Frame(panneau, bg=FOND)
        rangee.pack(fill="x")
        self.btn_annuler = ttk.Button(rangee, text="Annuler le coup",
                                      style="Doux.TButton", command=self.annuler)
        self.btn_annuler.pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(rangee, text="Recommencer", style="Doux.TButton",
                   command=self.recommencer).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.texte_message = tk.StringVar()
        self.label_message = tk.Label(panneau, textvariable=self.texte_message,
                                      font=(POLICE, 11, "bold"), fg=DISCRET, bg=FOND,
                                      wraplength=300, justify="left", anchor="w", height=3)
        self.label_message.pack(anchor="w", fill="x", pady=(16, 6))

        self.texte_coups = tk.StringVar()
        self.texte_dernier = tk.StringVar()
        tk.Label(panneau, textvariable=self.texte_coups, font=(POLICE, 12, "bold"),
                 fg=TEXTE, bg=FOND).pack(anchor="w")
        tk.Label(panneau, textvariable=self.texte_dernier, font=("Consolas", 10),
                 fg=DISCRET, bg=FOND, wraplength=300, justify="left").pack(anchor="w", pady=(2, 0))

    # ---------- messages et infos
    def message(self, texte, couleur=DISCRET):
        self.texte_message.set(texte)
        self.label_message.configure(fg=couleur)

    def maj_infos(self):
        self.texte_coups.set(f"Coups joués : {self.nb_coups}")
        c = self.dernier_coup
        if c:
            self.texte_dernier.set(f"Dernier coup : ({c.voiture}, {c.direction}, {c.longueur}, {c.etat})")
        else:
            self.texte_dernier.set("Dernier coup : -")
        self.btn_valider.state(["disabled"] if self.jeu.gagne else ["!disabled"])
        self.btn_annuler.state(["!disabled"] if self.historique else ["disabled"])

    # ---------- les trois listes déroulantes
    def reinitialiser_choix(self):
        """Remet les trois listes à l'état de base."""
        for champ in CHAMPS:
            self.vars[champ].set(VIDE[champ])
        self.listes["voiture"]["values"] = [v.nom for v in self.jeu.voitures]
        self.listes["direction"]["values"] = []
        self.listes["longueur"]["values"] = []

    def choix_change(self, champ):
        """Appelé quand l'utilisateur choisit une valeur dans une liste."""
        self.message("")
        if champ == "voiture":
            nom = self.vars["voiture"].get()
            self.vars["direction"].set(VIDE["direction"])
            self.vars["longueur"].set(VIDE["longueur"])
            directions = directions_possibles(self.jeu, nom)
            self.listes["direction"]["values"] = [NOMS_DIRECTIONS[d] for d in directions]
            self.listes["longueur"]["values"] = []
            if not directions:
                self.message(f"{nom} est bloquée : choisis une autre voiture.", ERREUR)
        elif champ == "direction":
            nom = self.vars["voiture"].get()
            direction = self.vars["direction"].get()[0]
            self.vars["longueur"].set(VIDE["longueur"])
            self.listes["longueur"]["values"] = [
                str(n) + ("  (sortie !)" if etat == GAGNE else "")
                for n, etat in longueurs_possibles(self.jeu, nom, direction)
            ]
        self.dessiner()

    def coup_choisi(self):
        """(voiture, direction, longueur) si les 3 listes sont remplies, sinon None."""
        valeurs = {c: self.vars[c].get() for c in CHAMPS}
        if champs_manquants(valeurs):
            return None
        return (valeurs["voiture"], valeurs["direction"][0],
                int(valeurs["longueur"].split()[0]))

    # ---------- les boutons
    def valider(self):
        if self.anime or self.jeu.gagne:
            return
        valeurs = {c: self.vars[c].get() for c in CHAMPS}
        manquants = champs_manquants(valeurs)
        if manquants:
            self.message("Choisis encore : " + ", ".join(A_CHOISIR[c] for c in manquants) + ".",
                         ERREUR)
            return
        nom, direction, longueur = self.coup_choisi()
        try:
            nouveau = self.jeu.jouer(nom, direction, longueur)
        except ValueError as erreur:
            self.message(str(erreur), ERREUR)
            return
        coup = next(c for c in self.jeu.coups() if c[:3] == (nom, direction, longueur))
        self.historique.append((self.jeu, self.nb_coups, self.dernier_coup))
        dl, dc = DEPLACEMENTS[direction]

        def fin():
            self.jeu = nouveau
            self.nb_coups += 1
            self.dernier_coup = coup
            self.anime = False
            self.reinitialiser_choix()
            self.maj_infos()
            self.dessiner()
            if self.jeu.gagne:
                self.message(f"Gagné en {self.nb_coups} coup(s) !", VERT)
            else:
                self.message("")

        self.anime = True
        self.message("")
        self.dessiner()                       # enlève l'aperçu pendant l'animation
        self.animer(f"voiture_{nom}", dc * longueur * CASE, dl * longueur * CASE, fin)

    def annuler(self):
        if self.anime or not self.historique:
            return
        self.jeu, self.nb_coups, self.dernier_coup = self.historique.pop()
        self.reinitialiser_choix()
        self.message("")
        self.maj_infos()
        self.dessiner()

    def recommencer(self):
        if self.anime:
            return
        self.jeu = self.depart
        self.historique = []
        self.nb_coups = 0
        self.dernier_coup = None
        self.reinitialiser_choix()
        self.message("")
        self.maj_infos()
        self.dessiner()

    # ---------- animation
    def animer(self, tag, dx, dy, fin, etapes=14):
        etat = {"i": 0, "fait": (0.0, 0.0)}

        def pas():
            etat["i"] += 1
            t = etat["i"] / etapes
            e = 1 - (1 - t) ** 3              # démarre vite, freine à la fin
            cible = (dx * e, dy * e)
            self.canvas.move(tag, cible[0] - etat["fait"][0], cible[1] - etat["fait"][1])
            etat["fait"] = cible
            if etat["i"] < etapes:
                self.racine.after(16, pas)
            else:
                fin()

        pas()

    # ---------- dessin
    def boite(self, v):
        """Rectangle (en pixels) occupé par une voiture."""
        cases = v.cases()
        lignes = [l for l, _ in cases]
        colonnes = [c for _, c in cases]
        return (MARGE + min(colonnes) * CASE + 6, MARGE + min(lignes) * CASE + 6,
                MARGE + (max(colonnes) + 1) * CASE - 6, MARGE + (max(lignes) + 1) * CASE - 6)

    def dessiner(self):
        c = self.canvas
        c.delete("all")
        cote = TAILLE * CASE
        rect_arrondi(c, MARGE - 12, MARGE - 12, MARGE + cote + 12, MARGE + cote + 12, 20,
                     fill=PLATEAU, outline=BORD, width=2)
        for l in range(TAILLE):
            for col in range(TAILLE):
                x, y = MARGE + col * CASE, MARGE + l * CASE
                c.create_rectangle(x + 2, y + 2, x + CASE - 2, y + CASE - 2,
                                   fill=CASE_A if (l + col) % 2 == 0 else CASE_B, outline="")
        self._dessiner_sortie()

        selection = self.vars["voiture"].get()
        for v in self.jeu.voitures:
            self._dessiner_voiture(v, v.nom == selection)

        choix = self.coup_choisi()
        if choix and not self.anime and not self.jeu.gagne:       # aperçu du coup
            nom, direction, longueur = choix
            v = self.jeu.voitures[int(nom[1:])].deplacee(direction, longueur)
            x1, y1, x2, y2 = self.boite(v)
            rect_arrondi(c, x1, y1, x2, y2, 16, fill="", outline="#ffffff",
                         width=2, dash=(6, 4))

        if self.jeu.gagne:
            c.create_rectangle(MARGE - 12, MARGE - 12, MARGE + cote + 12, MARGE + cote + 12,
                               fill="#000000", stipple="gray50", outline="")
            c.create_text(MARGE + cote / 2, MARGE + cote / 2 - 20, text="GAGNÉ !",
                          fill=VERT, font=(POLICE, 42, "bold"))
            s = "s" if self.nb_coups > 1 else ""
            c.create_text(MARGE + cote / 2, MARGE + cote / 2 + 30,
                          text=f"en {self.nb_coups} coup{s}", fill=TEXTE, font=(POLICE, 18))

    def _dessiner_sortie(self):
        c = self.canvas
        ligne = self.jeu.voitures[0].ligne
        x = MARGE + TAILLE * CASE
        y1 = MARGE + ligne * CASE + 8
        y2 = MARGE + (ligne + 1) * CASE - 8
        c.create_rectangle(x - 2, y1, x + 16, y2, fill=FOND, outline="")     # trou dans le bord
        cy = (y1 + y2) / 2
        c.create_polygon(x + 30, cy - 14, x + 54, cy, x + 30, cy + 14, fill=ROUGE, outline="")
        c.create_text(x + 42, cy + 30, text="SORTIE", fill=ROUGE, font=(POLICE, 9, "bold"))

    def _dessiner_voiture(self, v, selectionnee):
        c = self.canvas
        x1, y1, x2, y2 = self.boite(v)
        tag = f"voiture_{v.nom}"
        couleur = self.couleurs[v.nom]
        fonce = assombrir(couleur)
        rect_arrondi(c, x1 + 3, y1 + 5, x2 + 3, y2 + 5, 16, fill="#0b0c14", outline="", tags=tag)
        rect_arrondi(c, x1, y1, x2, y2, 16, fill=couleur,
                     outline="#ffffff" if selectionnee else fonce,
                     width=4 if selectionnee else 2, tags=tag)
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        c.create_text(cx, cy, text=v.nom, fill="#12131f", font=(POLICE, 15, "bold"), tags=tag)
        # la "double flèche" : la voiture ne bouge que dans son axe
        fleche = dict(fill=fonce, width=3, arrowshape=(11, 13, 5), tags=tag)
        if v.horizontale:
            c.create_line(cx - 24, cy, x1 + 16, cy, arrow=tk.LAST, **fleche)
            c.create_line(cx + 24, cy, x2 - 16, cy, arrow=tk.LAST, **fleche)
        else:
            c.create_line(cx, cy - 22, cx, y1 + 16, arrow=tk.LAST, **fleche)
            c.create_line(cx, cy + 22, cx, y2 - 16, arrow=tk.LAST, **fleche)


def main():
    racine = tk.Tk()
    Application(racine)
    racine.mainloop()


if __name__ == "__main__":
    main()
