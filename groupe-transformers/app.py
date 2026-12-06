"""Laboratoire Rush Hour — interface Streamlit.

    streamlit run app.py
"""

from __future__ import annotations

import random
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))

from rushhour import generateur  # noqa: E402
from rushhour.arbitre import verifier  # noqa: E402
from rushhour.benchmark import CONFIGURATIONS  # noqa: E402
from rushhour.estimations import ESTIMATIONS, controler_admissibilite  # noqa: E402
from rushhour.generateur import par_composante  # noqa: E402
from rushhour.jeu import LimiteDepassee, Puzzle  # noqa: E402
from rushhour.solveurs import ALGORITHMES, resoudre  # noqa: E402

st.set_page_config(page_title="Rush Hour — laboratoire", page_icon="🚗", layout="wide")

ROUGE = "#D62828"
PALETTE = ["#4C78A8", "#F58518", "#54A24B", "#B279A2", "#EECA3B", "#72B7B2", "#9D755D",
           "#FF9DA6", "#79706E", "#2F4B7C", "#BAB0AC", "#A05195", "#665191", "#D45087",
           "#F95D6A", "#FF7C43", "#FFA600", "#003F5C", "#58508D", "#BC5090"]
NOMS_ESTIMATIONS = {k: f"{k} — {v[0]}" for k, v in ESTIMATIONS.items()}
GRILLE_EXEMPLE = """KK..E.
...IE.
CAAIE.
CH.I..
GHBJJF
G.BDDF"""


# ------------------------------------------------------------------ dessin

def svg_grille(puzzle: Puzzle, etat, surbrillance: int | None = None, case: int = 54) -> str:
    """Dessine la grille en SVG (voiture rouge, sortie, murs)."""
    n, m = puzzle.taille, 10
    larg = n * case + 2 * m + 18
    haut = n * case + 2 * m
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{haut}" '
         f'viewBox="0 0 {larg} {haut}" style="max-width:100%">',
         f'<rect x="0" y="0" width="{n * case + 2 * m}" height="{haut}" rx="14" fill="#2B2D42"/>']
    for ligne in range(n):
        for col in range(n):
            x, y = m + col * case, m + ligne * case
            remplissage = "#3A3D5C" if (ligne, col) not in puzzle.murs else "#111"
            p.append(f'<rect x="{x + 2}" y="{y + 2}" width="{case - 4}" height="{case - 4}" '
                     f'rx="6" fill="{remplissage}"/>')
    ys = m + puzzle.ligne_sortie * case
    xs = m + n * case
    p.append(f'<rect x="{xs - 4}" y="{ys + 6}" width="10" height="{case - 12}" fill="#3A3D5C"/>')
    p.append(f'<polygon points="{xs + 6},{ys + case / 2 - 9} {xs + 17},{ys + case / 2} '
             f'{xs + 6},{ys + case / 2 + 9}" fill="{ROUGE}"/>')
    for i, (v, pos) in enumerate(zip(puzzle.vehicules, etat)):
        cases = v.cases(pos)
        l0, c0 = cases[0]
        w = (v.longueur if v.horizontal else 1) * case
        h = (1 if v.horizontal else v.longueur) * case
        x, y = m + c0 * case + 5, m + l0 * case + 5
        couleur = ROUGE if i == 0 else PALETTE[(i - 1) % len(PALETTE)]
        trait = ' stroke="#FFFFFF" stroke-width="4"' if i == surbrillance else ""
        p.append(f'<rect x="{x}" y="{y}" width="{w - 10}" height="{h - 10}" rx="10" '
                 f'fill="{couleur}"{trait}/>')
        p.append(f'<text x="{x + (w - 10) / 2}" y="{y + (h - 10) / 2 + 7}" text-anchor="middle" '
                 f'font-family="sans-serif" font-size="20" font-weight="bold" fill="white">'
                 f'{v.lettre}</text>')
    p.append("</svg>")
    return "".join(p)


def afficher_grille(zone, puzzle, etat, surbrillance=None):
    zone.markdown(svg_grille(puzzle, etat, surbrillance), unsafe_allow_html=True)


# ------------------------------------------------------------------ données

@st.cache_data
def charger_instances():
    chemin = ICI / "data" / "instances.json"
    return generateur.charger(chemin) if chemin.exists() else []


@st.cache_data
def charger_benchmark():
    chemin = ICI / "resultats" / "benchmark.csv"
    return pd.read_csv(chemin) if chemin.exists() else None


def nom_config(algo, est):
    return ALGORITHMES[algo] + (f" + {est}" if est else "")


# ------------------------------------------------------------------ barre latérale

with st.sidebar:
    st.title("🚗 Rush Hour")
    st.caption("Laboratoire des solveurs — sujet A1")
    source = st.radio("Grille", ["Jeu d'instances", "Générer", "Saisir"], horizontal=True)
    texte = None
    longueur_connue = None  # longueur optimale, si on la connaît déjà
    if source == "Jeu d'instances":
        liste = charger_instances()
        if not liste:
            st.warning("Aucun fichier data/instances.json : lancez "
                       "`python -m rushhour.generateur`.")
        else:
            options = {f"{i.nom} · {i.longueur_optimale} coups": i for i in liste}
            defaut = next((k for k, i in enumerate(liste) if i.nom.startswith("6x6-difficile")),
                          len(liste) // 2)
            choix = st.selectbox("Instance", list(options), index=defaut)
            texte = options[choix].texte
            longueur_connue = options[choix].longueur_optimale
    elif source == "Générer":
        taille = st.select_slider("Taille", [6, 7], 6)
        nb = st.slider("Nombre de véhicules", 3, 16, 11)
        cible = st.slider("Difficulté visée (coups optimaux)", 1, 45, 15)
        graine = st.number_input("Graine aléatoire", 0, 10**6, 42)
        if st.button("Générer", width="stretch"):
            with st.spinner("Recherche d'une grille à la bonne distance…"):
                r = par_composante(random.Random(int(graine)), taille, nb, cible=cible, essais=80)
            if r is None:
                st.error("Aucune grille trouvée : baissez la difficulté ou changez de graine.")
            else:
                st.session_state["genere"] = r[0].texte(r[1])
                st.session_state["genere_longueur"] = r[2]
        texte = st.session_state.get("genere")
        longueur_connue = st.session_state.get("genere_longueur")
    else:
        saisie = st.text_area("Une ligne par rangée · `.` vide · `A` voiture rouge · "
                              "lettres = véhicules · `x` mur", GRILLE_EXEMPLE, height=170)
        texte = saisie

    st.divider()
    limite_temps = st.slider("Temps maximal par résolution (s)", 1, 60, 15)

if not texte:
    st.info("Choisissez ou générez une grille dans la barre latérale.")
    st.stop()

try:
    PUZZLE, DEPART = Puzzle.depuis_texte(texte)
    PUZZLE.valider(DEPART)
except ValueError as e:
    st.error(f"Grille invalide : {e}")
    st.stop()

with st.sidebar:
    st.markdown(svg_grille(PUZZLE, DEPART, case=34), unsafe_allow_html=True)
    st.caption(f"{PUZZLE.taille}×{PUZZLE.taille} · {len(PUZZLE.vehicules)} véhicules")

CLE = PUZZLE.texte(DEPART)  # les résultats mémorisés ne valent que pour cette grille


def memo(nom):
    d = st.session_state.get(nom)
    return d["valeur"] if d and d["cle"] == CLE else None


def memoriser(nom, valeur):
    st.session_state[nom] = {"cle": CLE, "valeur": valeur}


onglets = st.tabs(["🎬 Résoudre", "🏁 Course des solveurs", "✅ Tests et preuves",
                   "📊 Benchmark"])

# ================================================================== Résoudre
with onglets[0]:
    c1, c2, c3 = st.columns([1.2, 1.2, 1])
    algo = c1.selectbox("Algorithme", list(ALGORITHMES), format_func=ALGORITHMES.get, index=1)
    est = None
    if algo != "bfs":
        est = c2.selectbox("Estimation", list(ESTIMATIONS), format_func=NOMS_ESTIMATIONS.get,
                           index=3)
    c3.write("")
    if c3.button("Résoudre", type="primary", width="stretch"):
        with st.spinner("Recherche…"):
            r = resoudre(PUZZLE, DEPART, algo, est, limite_temps=limite_temps)
        memoriser("resultat", r)

    r = memo("resultat")
    if r is None:
        gauche, droite = st.columns([1, 1.3])
        afficher_grille(gauche, PUZZLE, DEPART)
        droite.markdown(
            "**Règles.** Un coup = glisser un véhicule d'autant de cases qu'on veut. "
            "On gagne quand la voiture rouge **A** touche la sortie à droite.\n\n"
            "Choisissez un algorithme et une estimation, puis **Résoudre**.")
    elif not r.trouve:
        explorees = f"{r.noeuds_developpes:,}".replace(",", " ")
        if r.statut == "temps dépassé":
            st.error(f"❌ **Échec : {r.nom} n'a pas trouvé de solution.** Temps maximal "
                     f"atteint ({limite_temps} s) après {explorees} positions explorées.")
        elif r.statut == "abandon":
            st.error(f"❌ **Échec : {r.nom} a abandonné.** Il a essayé tous les écarts "
                     f"autorisés sans atteindre la sortie ({explorees} positions explorées).")
        else:
            st.warning(f"🚫 **Cette grille n'a aucune solution.** {r.nom} a exploré toutes "
                       f"les positions atteignables ({explorees}) sans trouver la sortie.")
        if r.statut != "insoluble":
            st.info(f"Ce n'est pas la grille qui est impossible : elle se résout en "
                    f"**{longueur_connue} coups**. C'est l'algorithme qui n'y arrive pas. "
                    "Essayez A* + h2 sur la même grille." if longueur_connue else
                    "Cela ne prouve pas que la grille est impossible. BFS et A* "
                    "garantissent de trouver une solution s'il en existe une.")
        gauche, _ = st.columns([1, 1.3])
        afficher_grille(gauche, PUZZLE, DEPART)
    else:
        verdict = verifier(CLE, [PUZZLE.coup_en_lettres(c) for c in r.solution])
        m = st.columns(5)
        m[0].metric("Coups", r.longueur)
        m[1].metric("Positions explorées", f"{r.noeuds_developpes:,}".replace(",", " "))
        m[2].metric("Mémoire (positions)", f"{r.memoire_max:,}".replace(",", " "))
        m[3].metric("Temps de recherche", f"{r.temps * 1000:.0f} ms")
        m[4].metric("Précalcul", f"{r.temps_precalcul * 1000:.0f} ms")
        if verdict.valide:
            st.success(f"🧑‍⚖️ Arbitre indépendant : {verdict.message}."
                       + (" Solution optimale garantie." if r.optimal_garanti else
                          " (cet algorithme ne garantit pas l'optimalité)"))
        else:
            st.error(f"🧑‍⚖️ Arbitre : {verdict.message}")

        positions = PUZZLE.rejouer(DEPART, r.solution)
        gauche, droite = st.columns([1, 1.3])
        zone = gauche.empty()
        etape = (droite.slider("Étape", 0, len(r.solution), 0, key=f"etape-{id(r)}")
                 if r.solution else 0)
        b1, b2 = droite.columns(2)
        vitesse = b2.select_slider("Vitesse", ["lente", "normale", "rapide"], "normale")
        animer = b1.button("▶ Animer la solution", width="stretch")
        coups_txt = [PUZZLE.decrire_coup(c) for c in r.solution]
        droite.markdown("**Solution :** " + " · ".join(
            f"**{c}**" if k == etape - 1 else c for k, c in enumerate(coups_txt)))
        if animer:
            pause = {"lente": 0.9, "normale": 0.5, "rapide": 0.2}[vitesse]
            for k, pos in enumerate(positions):
                afficher_grille(zone, PUZZLE, pos, r.solution[k - 1][0] if k else None)
                time.sleep(pause)
        else:
            afficher_grille(zone, PUZZLE, positions[etape],
                            r.solution[etape - 1][0] if etape else None)

# ================================================================== Course
with onglets[1]:
    st.markdown("La **même grille** est donnée à chaque solveur. On compare le nombre de "
                "positions explorées, le temps, la mémoire et la longueur de la solution. "
                "Chaque solution est contrôlée par l'arbitre.")
    noms = {nom_config(a, e): (a, e) for a, e in CONFIGURATIONS}
    choisis = st.multiselect("Solveurs", list(noms), default=list(noms))
    if st.button("🏁 Lancer la course", type="primary"):
        lignes, barre = [], st.progress(0.0)
        for k, nom in enumerate(choisis):
            a, e = noms[nom]
            barre.progress(k / len(choisis), text=f"{nom}…")
            res = resoudre(PUZZLE, DEPART, a, e, limite_temps=limite_temps)
            v = verifier(CLE, [PUZZLE.coup_en_lettres(c) for c in res.solution])
            lignes.append({
                "solveur": nom,
                "coups": res.longueur if res.trouve else None,
                "positions explorées": res.noeuds_developpes,
                "mémoire": res.memoire_max,
                "temps (ms)": round((res.temps + res.temps_precalcul) * 1000, 1),
                "dont précalcul (ms)": round(res.temps_precalcul * 1000, 1),
                "résultat": (("✅ résolu" if v.valide else "⚠️ refusé par l'arbitre")
                             if res.trouve else
                             {"temps dépassé": f"❌ échec : temps dépassé ({limite_temps} s)",
                              "abandon": "❌ échec : abandon (écarts épuisés)",
                              "insoluble": "🚫 insoluble"}[res.statut]),
                "optimal garanti": "oui" if res.optimal_garanti else "non",
                "issue": ("échec" if not res.trouve else
                          "résolu, optimal garanti" if res.optimal_garanti else
                          "résolu, non garanti"),
            })
        barre.empty()
        memoriser("course", pd.DataFrame(lignes))

    df = memo("course")
    if df is not None:
        st.dataframe(df.drop(columns="issue"), hide_index=True)
        echecs = df[df["issue"] == "échec"]
        if len(echecs):
            st.error(f"❌ **{len(echecs)} solveur(s) sur {len(df)} n'ont pas trouvé de solution** : "
                     + " ; ".join(f"**{n}** → {x.removeprefix('❌ échec : ')}"
                                  for n, x in zip(echecs["solveur"], echecs["résultat"]))
                     + (f". La grille se résout pourtant en {longueur_connue} coups."
                        if longueur_connue else "."))
        ordre = df.sort_values("positions explorées")["solveur"].tolist()
        c1, c2 = st.columns(2)
        for col, champ, titre in [(c1, "positions explorées", "Positions explorées (échelle log)"),
                                  (c2, "temps (ms)", "Temps total, précalcul compris (log)")]:
            graphe = alt.Chart(df).mark_bar().encode(
                x=alt.X(f"{champ}:Q", scale=alt.Scale(type="log"), title=champ),
                y=alt.Y("solveur:N", sort=ordre, title=None),
                color=alt.Color("issue:N", title=None, legend=alt.Legend(orient="bottom"),
                                scale=alt.Scale(
                    domain=["résolu, optimal garanti", "résolu, non garanti", "échec"],
                    range=["#4C78A8", "#F58518", "#C8312B"])),
                tooltip=[c for c in df.columns if c != "issue"],
            ).properties(title=titre, height=280)
            col.altair_chart(graphe)
        meilleur = df.dropna(subset=["coups"])
        if len(meilleur):
            gagnant = meilleur.sort_values("positions explorées").iloc[0]
            st.info(f"🏆 Le moins d'exploration : **{gagnant['solveur']}** avec "
                    f"{int(gagnant['positions explorées'])} positions.")

# ================================================================== Tests
with onglets[2]:
    st.markdown("### 1. Suite de tests automatiques")
    if st.button("▶ Lancer tous les tests (pytest)", type="primary"):
        rapport = Path(tempfile.gettempdir()) / "rushhour_tests.xml"
        with st.spinner("pytest en cours…"):
            t0 = time.perf_counter()
            sortie = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                     f"--junitxml={rapport}"], cwd=ICI, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace")
            duree = time.perf_counter() - t0
        lignes = []
        if rapport.exists():
            for cas in ET.parse(rapport).getroot().iter("testcase"):
                echec = cas.find("failure")
                if echec is None:
                    echec = cas.find("error")
                saute = cas.find("skipped")
                lignes.append({
                    "fichier": cas.get("classname", "").replace("tests.", ""),
                    "test": cas.get("name"),
                    "statut": "❌" if echec is not None else ("⏭️" if saute is not None else "✅"),
                    "durée (s)": round(float(cas.get("time", 0)), 3),
                    "détail": (echec.get("message", "") if echec is not None else ""),
                })
        memoriser_tests = {"lignes": lignes, "sortie": sortie.stdout + sortie.stderr,
                           "duree": duree}
        st.session_state["tests"] = memoriser_tests

    tests = st.session_state.get("tests")
    if tests:
        df = pd.DataFrame(tests["lignes"])
        if df.empty:
            st.error("Impossible de lire le rapport de pytest.")
            st.code(tests["sortie"])
        else:
            ok, ko = (df["statut"] == "✅").sum(), (df["statut"] == "❌").sum()
            c = st.columns(3)
            c[0].metric("Réussis", int(ok))
            c[1].metric("Échoués", int(ko))
            c[2].metric("Durée", f"{tests['duree']:.1f} s")
            (st.success if ko == 0 else st.error)(
                "Tous les tests passent." if ko == 0 else f"{ko} test(s) en échec.")
            for fichier, groupe in df.groupby("fichier", sort=False):
                bilan = "✅" if (groupe["statut"] != "❌").all() else "❌"
                with st.expander(f"{bilan} {fichier} — {len(groupe)} tests"):
                    st.dataframe(groupe.drop(columns="fichier"), hide_index=True)
            with st.expander("Sortie brute de pytest"):
                st.code(tests["sortie"])

    st.markdown("### 2. Règle d'or : une estimation ne surestime jamais")
    st.caption("On calcule la vraie distance à la victoire de TOUTES les positions atteignables "
               "depuis la grille courante, puis on la compare à chaque estimation.")
    if st.button("🔬 Contrôler les estimations sur cette grille"):
        try:
            with st.spinner("Calcul des distances exactes…"):
                bilans, dist = controler_admissibilite(PUZZLE, DEPART, ("h1", "h2", "pdb"),
                                                       limite=300_000)
            memoriser("admissibilite", (bilans, dist))
        except LimiteDepassee:
            st.error("Grille trop grande pour tout énumérer (plus de 300 000 positions).")

    adm = memo("admissibilite")
    if adm is not None:
        bilans, dist = adm
        if not dist:
            st.warning("Grille insoluble : aucune distance à comparer.")
        else:
            st.dataframe(pd.DataFrame([{
                "estimation": NOMS_ESTIMATIONS[b.estimation],
                "positions contrôlées": b.nb_positions,
                "surestimations": b.violations,
                "verdict": "✅ admissible" if b.admissible else "❌ SURESTIME",
                "h / h* moyen": round(b.ratio_moyen, 3),
                "part exacte": f"{b.part_exacte:.0%}",
            } for b in bilans]), hide_index=True)
            from rushhour.estimations import fabriquer

            echantillon = random.Random(0).sample(sorted(dist), min(1500, len(dist)))
            points = []
            for b in bilans:
                h, _ = fabriquer(b.estimation, PUZZLE, DEPART)
                for s in echantillon:
                    points.append({"estimation": b.estimation, "vraie distance h*": dist[s],
                                   "estimation h": h(s)})
            pts = pd.DataFrame(points)
            diag = pd.DataFrame({"x": [0, max(dist.values())], "y": [0, max(dist.values())]})
            base = alt.Chart(diag).mark_line(color="black", strokeDash=[4, 4]).encode(x="x", y="y")
            nuage = alt.Chart(pts).mark_circle(size=40, opacity=0.35).encode(
                x="vraie distance h*:Q", y="estimation h:Q", color="estimation:N",
                tooltip=["estimation", "vraie distance h*", "estimation h"])
            st.altair_chart((base + nuage).properties(
                height=360, title="Tous les points doivent rester sous la diagonale (h ≤ h*)"))

    st.markdown("### 3. L'arbitre détecte les fausses solutions")
    r = memo("resultat")
    if r is None or not r.trouve or not r.solution:
        st.caption("Résolvez d'abord la grille dans l'onglet 🎬 pour tester l'arbitre.")
    else:
        bonne = [PUZZLE.coup_en_lettres(c) for c in r.solution]
        sabotages = {
            "solution du solveur (non modifiée)": bonne,
            "dernier coup supprimé": bonne[:-1],
            "premier coup doublé": [(bonne[0][0], bonne[0][1] * 2)] + bonne[1:],
            "deux premiers coups inversés": (bonne[1:2] + bonne[:1] + bonne[2:])
            if len(bonne) > 1 else bonne,
            "véhicule inexistant": [("Z", 1)] + bonne,
        }
        st.dataframe(pd.DataFrame([{
            "solution soumise": nom,
            "verdict": "✅ acceptée" if (v := verifier(CLE, coups)).valide else "❌ refusée",
            "raison": v.message,
        } for nom, coups in sabotages.items()]), hide_index=True)

# ================================================================== Benchmark
with onglets[3]:
    df = charger_benchmark()
    if df is None:
        st.info("Pas encore de résultats : lancez `python -m rushhour.benchmark` "
                "(ou `--rapide`).")
    else:
        st.markdown(f"**{df['instance'].nunique()} grilles × {df['solveur'].nunique()} "
                    f"solveurs**, chaque solution vérifiée par l'arbitre.")
        resume = []
        for nom, g in df.groupby("solveur", sort=False):
            t = g[g["trouve"] == True]  # noqa: E712
            resume.append({
                "solveur": nom, "résolues": f"{len(t)}/{len(g)}",
                "validées par l'arbitre": int((t["arbitre_ok"] == True).sum()),  # noqa: E712
                "optimales": int((t["optimal_ok"] == True).sum()),  # noqa: E712
                "positions explorées (médiane)": int(g["noeuds_developpes"].median()),
                "temps médian (ms)": round(g["temps_total"].median() * 1000, 1),
            })
        st.dataframe(pd.DataFrame(resume), hide_index=True)
        ok = df[df["trouve"] == True]  # noqa: E712
        choix = st.radio("Mesure", ["noeuds_developpes", "temps_total", "memoire_max"],
                         horizontal=True, format_func={"noeuds_developpes": "positions explorées",
                                                       "temps_total": "temps total (s)",
                                                       "memoire_max": "mémoire"}.get)
        moy = ok.groupby(["solveur", "longueur_optimale"], as_index=False)[choix].mean()
        st.altair_chart(alt.Chart(moy).mark_line(point=True).encode(
            x=alt.X("longueur_optimale:Q", title="difficulté (coups optimaux)"),
            y=alt.Y(f"{choix}:Q", scale=alt.Scale(type="log")),
            color="solveur:N", tooltip=["solveur", "longueur_optimale", choix],
        ).properties(height=420))
        images = sorted((ICI / "resultats").glob("*.png"))
        if images:
            with st.expander("Graphes du rapport (PNG)"):
                for img in images:
                    st.image(str(img), caption=img.name)
