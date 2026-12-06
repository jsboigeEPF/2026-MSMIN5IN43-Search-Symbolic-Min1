"""Banc d'essai : fait passer chaque grille à chaque solveur, vérifie chaque
solution avec l'arbitre, écrit un CSV et trace les courbes.

    python -m rushhour.benchmark                     # jeu complet
    python -m rushhour.benchmark --rapide            # quelques grilles seulement
"""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

from . import generateur
from .arbitre import verifier
from .estimations import fabrique_base_de_motifs
from .solveurs import astar, resoudre

CONFIGURATIONS = [
    ("bfs", None),
    ("astar", "h0"),
    ("astar", "h1"),
    ("astar", "h2"),
    ("astar", "pdb"),
    ("idastar", "h2"),
    ("idastar", "pdb"),
    ("lds", "h2"),
]


def lancer(instances, configurations=CONFIGURATIONS, limite_temps=20.0, limite_noeuds=None,
           progression=None) -> list[dict]:
    lignes = []
    total = len(instances) * len(configurations)
    for k, inst in enumerate(instances):
        puzzle, depart = inst.charger()
        for j, (algo, est) in enumerate(configurations):
            r = resoudre(puzzle, depart, algo, est, limite_temps=limite_temps,
                         limite_noeuds=limite_noeuds)
            verdict = verifier(inst.texte, [puzzle.coup_en_lettres(c) for c in r.solution])
            lignes.append({
                "instance": inst.nom,
                "taille": inst.taille,
                "nb_vehicules": inst.nb_vehicules,
                "methode": inst.methode,
                "niveau": inst.niveau,
                "longueur_optimale": inst.longueur_optimale,
                "solveur": r.nom,
                "algorithme": r.algorithme,
                "estimation": r.estimation or "",
                "trouve": r.trouve,
                "interrompu": r.interrompu,
                "longueur": r.longueur if r.trouve else "",
                "ecart_optimal": (r.longueur - inst.longueur_optimale) if r.trouve else "",
                "noeuds_developpes": r.noeuds_developpes,
                "noeuds_generes": r.noeuds_generes,
                "memoire_max": r.memoire_max,
                "temps": round(r.temps, 5),
                "temps_precalcul": round(r.temps_precalcul, 5),
                "temps_total": round(r.temps + r.temps_precalcul, 5),
                "arbitre_ok": bool(verdict) if r.trouve else "",
                "optimal_ok": (r.longueur == inst.longueur_optimale) if r.trouve else "",
                "optimal_garanti": r.optimal_garanti,
            })
            if progression:
                progression(k * len(configurations) + j + 1, total, inst.nom, r.nom)
    return lignes


def ecrire_csv(lignes: list[dict], chemin) -> None:
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)


def resume(lignes: list[dict]) -> str:
    """Tableau texte : une ligne par solveur."""
    import pandas as pd

    df = pd.DataFrame(lignes)
    out = []
    for nom, g in df.groupby("solveur", sort=False):
        trouves = g[g["trouve"] == True]  # noqa: E712
        out.append({
            "solveur": nom,
            "résolues": f"{len(trouves)}/{len(g)}",
            "arbitre OK": int((trouves["arbitre_ok"] == True).sum()),  # noqa: E712
            "optimales": int((trouves["optimal_ok"] == True).sum()),  # noqa: E712
            "nœuds moyens": round(g["noeuds_developpes"].mean()),
            "temps moyen (s)": round(g["temps_total"].mean(), 3),
        })
    return pd.DataFrame(out).to_string(index=False)


def graphes(lignes: list[dict], dossier) -> list[Path]:
    """Trace les courbes principales en PNG et renvoie leurs chemins."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd

    df = pd.DataFrame(lignes)
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    fichiers = []
    ok = df[df["trouve"] == True]  # noqa: E712

    for colonne, titre, nom, etiquette in [
        ("noeuds_developpes", "Positions explorées selon la difficulté", "noeuds_vs_difficulte.png",
         "positions explorées"),
        ("temps_total", "Temps (précalcul compris) selon la difficulté", "temps_vs_difficulte.png",
         "temps total (s)"),
        ("memoire_max", "Mémoire (positions stockées) selon la difficulté",
         "memoire_vs_difficulte.png", "positions gardées en mémoire"),
    ]:
        fig, ax = plt.subplots(figsize=(9, 5.5))
        for solveur, g in ok.groupby("solveur", sort=False):
            m = g.groupby("longueur_optimale")[colonne].mean()
            ax.plot(m.index, m.values, marker="o", ms=3, label=solveur)
        ax.set_yscale("log")
        ax.set_xlabel("difficulté = longueur de la solution optimale (coups)")
        ax.set_ylabel(etiquette + " (échelle log)")
        ax.set_title(titre)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(dossier / nom, dpi=130)
        plt.close(fig)
        fichiers.append(dossier / nom)

    # gain par rapport au BFS, sur les grilles résolues par les deux
    base = ok[ok["algorithme"] == "BFS"].set_index("instance")["noeuds_developpes"]
    gains = {}
    for solveur, g in ok.groupby("solveur", sort=False):
        g = g.set_index("instance")
        commun = g.index.intersection(base.index)
        if len(commun):
            gains[solveur] = (base[commun] / g.loc[commun, "noeuds_developpes"].clip(lower=1)).median()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh(list(gains), list(gains.values()), color="#4C78A8")
    ax.axvline(1, color="black", lw=0.8)
    ax.set_xlabel("réduction médiane du nombre de positions explorées vs BFS (×), "
                  "sur les grilles résolues")
    ax.set_title("Combien de fois moins de positions que le BFS ?")
    ax.invert_yaxis()
    fig.tight_layout()
    fig.savefig(dossier / "gain_vs_bfs.png", dpi=130)
    plt.close(fig)
    fichiers.append(dossier / "gain_vs_bfs.png")

    # qualité des solutions non optimales
    approx = ok[ok["optimal_garanti"] == False]  # noqa: E712
    if len(approx):
        fig, ax = plt.subplots(figsize=(9, 4.5))
        for solveur, g in approx.groupby("solveur", sort=False):
            ax.scatter(g["longueur_optimale"], g["longueur"], label=solveur, s=18)
        m = ok["longueur_optimale"].max()
        ax.plot([0, m], [0, m], color="black", lw=0.8, label="optimal")
        ax.set_xlabel("longueur optimale")
        ax.set_ylabel("longueur trouvée")
        ax.set_title("Qualité des solveurs qui renoncent à l'optimalité")
        ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(dossier / "qualite_non_optimaux.png", dpi=130)
        plt.close(fig)
        fichiers.append(dossier / "qualite_non_optimaux.png")
    return fichiers


def etude_motifs(instances, tailles=(3, 4, 5, 6, 7, 8, 9, 10), dossier=None) -> list[dict]:
    """Effet de la taille du motif : précalcul plus long, recherche plus courte."""
    lignes = []
    for inst in instances:
        puzzle, depart = inst.charger()
        for k in tailles:
            if k > len(puzzle.vehicules):
                continue
            h = fabrique_base_de_motifs(puzzle, depart, taille_motif=k)
            t0 = time.perf_counter()
            r = astar(puzzle, depart, h, nom_estimation=f"pdb{k}")
            lignes.append({
                "instance": inst.nom, "longueur_optimale": inst.longueur_optimale,
                "taille_motif": len(h.infos.vehicules), "positions_table": h.infos.nb_positions,
                "temps_precalcul": h.infos.temps_precalcul, "temps_recherche": time.perf_counter() - t0,
                "noeuds_developpes": r.noeuds_developpes,
            })
    if dossier and lignes:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import pandas as pd

        df = pd.DataFrame(lignes).groupby("taille_motif").mean(numeric_only=True)
        fig, ax1 = plt.subplots(figsize=(8, 4.5))
        ax1.plot(df.index, df["noeuds_developpes"], marker="o", color="#4C78A8",
                 label="positions explorées par A*")
        ax1.set_yscale("log")
        ax1.set_xlabel("nombre de véhicules gardés dans le motif")
        ax1.set_ylabel("positions explorées (log)", color="#4C78A8")
        ax2 = ax1.twinx()
        ax2.plot(df.index, df["temps_precalcul"], marker="s", color="#E45756",
                 label="temps de précalcul")
        ax2.set_ylabel("précalcul (s)", color="#E45756")
        ax1.set_title("Base de motifs : plus le motif est gros, moins on explore… mais plus on précalcule")
        fig.tight_layout()
        Path(dossier).mkdir(parents=True, exist_ok=True)
        fig.savefig(Path(dossier) / "etude_motifs.png", dpi=130)
        plt.close(fig)
    return lignes


def etude_ida(instances, limite_temps=10.0) -> list[dict]:
    """IDA* pur (sans table) vs IDA* avec table de transposition vs A*, avec h2,
    sur les grilles de 7 à 14 coups : mémoire contre positions développées."""
    from .estimations import fabriquer
    from .solveurs import ida_star

    lignes = []
    for inst in instances:
        if not 7 <= inst.longueur_optimale <= 14 or inst.methode == "marche":
            continue
        puzzle, depart = inst.charger()
        h, _ = fabriquer("h2", puzzle, depart)
        for nom, r in [("A*", astar(puzzle, depart, h, nom_estimation="h2")),
                       ("IDA* + table", ida_star(puzzle, depart, h, table_max=50_000,
                                                 limite_temps=limite_temps)),
                       ("IDA* pur", ida_star(puzzle, depart, h, table_max=0,
                                             limite_temps=limite_temps))]:
            lignes.append({"instance": inst.nom, "longueur_optimale": inst.longueur_optimale,
                           "solveur": nom, "trouve": r.trouve, "memoire_max": r.memoire_max,
                           "noeuds_developpes": r.noeuds_developpes, "temps": round(r.temps, 4)})
    return lignes


def controle_global(instances, noms=("h1", "h2", "pdb"), limite=1_000_000) -> list[dict]:
    """Règle d'or sur tout le jeu : pour chaque grille, compare chaque
    estimation à la vraie distance sur TOUTES les positions atteignables."""
    from .estimations import controler_admissibilite
    from .jeu import LimiteDepassee

    lignes, vues = [], set()
    for inst in instances:
        puzzle, depart = inst.charger()
        try:
            bilans, dist = controler_admissibilite(puzzle, depart, noms, limite=limite)
        except LimiteDepassee:
            print(f"  {inst.nom} : plus de {limite} positions, contrôle sauté")
            continue
        cle = frozenset(dist)  # plusieurs instances peuvent partager une composante
        doublon = cle in vues
        vues.add(cle)
        for b in bilans:
            lignes.append({"instance": inst.nom, "composante_deja_vue": doublon,
                           "estimation": b.estimation, "positions": b.nb_positions,
                           "surestimations": b.violations, "pire_exces": b.pire_exces,
                           "ratio_moyen": round(b.ratio_moyen, 4),
                           "part_exacte": round(b.part_exacte, 4)})
    return lignes


def main(argv=None):
    import argparse

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Benchmark des solveurs Rush Hour.")
    p.add_argument("--instances", default="data/instances.json")
    p.add_argument("--sortie", default="resultats")
    p.add_argument("--limite-temps", type=float, default=20.0, help="secondes par résolution")
    p.add_argument("--rapide", action="store_true", help="une grille sur quatre seulement")
    a = p.parse_args(argv)

    instances = generateur.charger(a.instances)
    if a.rapide:
        instances = instances[::4]

    def progression(fait, total, inst, solveur):
        print(f"\r[{fait}/{total}] {inst:30s} {solveur:28s}", end="", flush=True)

    t0 = time.perf_counter()
    lignes = lancer(instances, limite_temps=a.limite_temps, progression=progression)
    print(f"\nTerminé en {time.perf_counter() - t0:.0f} s\n")
    ecrire_csv(lignes, Path(a.sortie) / "benchmark.csv")
    print(resume(lignes))
    for f in graphes(lignes, a.sortie):
        print("graphe :", f)
    plus_dures = sorted((i for i in instances if i.taille == 6),
                        key=lambda i: i.longueur_optimale)[-8:]
    motifs = etude_motifs(plus_dures, dossier=a.sortie)
    if motifs:
        ecrire_csv(motifs, Path(a.sortie) / "etude_motifs.csv")
        print("graphe :", Path(a.sortie) / "etude_motifs.png")
    ida = etude_ida(instances, a.limite_temps)
    if ida:
        ecrire_csv(ida, Path(a.sortie) / "etude_ida.csv")
        print("étude IDA* :", Path(a.sortie) / "etude_ida.csv")
    controle = controle_global(instances)
    ecrire_csv(controle, Path(a.sortie) / "admissibilite.csv")
    print(f"\nAdmissibilité : {sum(c['surestimations'] for c in controle)} surestimation(s) "
          f"sur {sum(c['positions'] for c in controle if not c['composante_deja_vue'])} "
          f"positions distinctes × {len({c['estimation'] for c in controle})} estimations")


if __name__ == "__main__":
    main()
