"""Démo interactive : streamlit run app.py (depuis le dossier du groupe)."""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import matplotlib

matplotlib.use("Agg")
import networkx as nx
import streamlit as st
from matplotlib.figure import Figure

from cartago.baselines import dsatur, num_colors
from cartago.chromatic import STRATEGIES, chromatic_number
from cartago.exact import exact_dsatur
from cartago.generators import gnp, mycielski_k, petersen, queen, radio_interference_graph
from cartago.graph import parse_dimacs
from cartago.verifier import verify_coloring
from cartago.z3_models import ENCODINGS, SYMMETRIES

MAX_N = 500


@st.cache_resource
def z3_lock() -> threading.Lock:
    """Z3 n'est pas sûr entre threads : une seule résolution à la fois."""
    return threading.Lock()


def choose_graph():
    source = st.sidebar.selectbox(
        "Type de graphe", ["Émetteurs radio", "Aléatoire G(n,p)", "Graphe connu", "Fichier DIMACS (.col)"]
    )
    if source == "Émetteurs radio":
        n = st.sidebar.slider("Nombre d'émetteurs", 10, 200, 60)
        seed = st.sidebar.number_input("Graine", 0, 9999, 13)
        clusters = st.sidebar.slider("Zones denses (0 = répartition uniforme)", 0, 8, 0)
        shadowing = st.sidebar.slider("Ombrage (dB)", 0.0, 12.0, 8.0, 1.0)
        return radio_interference_graph(n, seed=int(seed), clusters=clusters, shadowing_db=shadowing)
    if source == "Aléatoire G(n,p)":
        n = st.sidebar.slider("Nombre de sommets", 5, 100, 30)
        p = st.sidebar.slider("Probabilité d'une arête", 0.05, 0.95, 0.5, 0.05)
        seed = st.sidebar.number_input("Graine", 0, 9999, 1)
        return gnp(n, p, int(seed))
    if source == "Graphe connu":
        known = {
            "Petersen (χ = 3)": petersen,
            "Mycielski M5 (χ = 5)": lambda: mycielski_k(5),
            "Mycielski M6 (χ = 6)": lambda: mycielski_k(6),
            "Reines 5×5 (χ = 5)": lambda: queen(5),
            "Reines 6×6 (χ = 7)": lambda: queen(6),
        }
        return known[st.sidebar.selectbox("Graphe", list(known))]()
    upload = st.sidebar.file_uploader("Fichier .col", type=["col"])
    if upload is None:
        st.info("Choisissez un fichier .col dans la barre latérale.")
        st.stop()
    try:
        g = parse_dimacs(upload.getvalue().decode("utf-8", errors="replace"), name=upload.name)
    except (ValueError, IndexError) as exc:
        st.error(f"Fichier illisible : {exc}")
        st.stop()
    if g.n > MAX_N:
        st.error(f"Graphe trop grand pour la démo ({g.n} sommets, maximum {MAX_N}).")
        st.stop()
    return g


def draw(g, pos, colors, title: str) -> Figure:
    fig = Figure(figsize=(6, 6))
    ax = fig.subplots()
    nxg = nx.Graph()
    nxg.add_nodes_from(range(g.n))
    nxg.add_edges_from(g.edges)
    nx.draw_networkx_edges(nxg, pos, ax=ax, edge_color="#999999", alpha=0.35, width=0.7)
    palette = matplotlib.colormaps["tab20"].colors
    # indices pairs puis impairs : les 10 premières couleurs sont bien distinctes
    palette = palette[0::2] + palette[1::2]
    nx.draw_networkx_nodes(
        nxg, pos, ax=ax, node_size=170 if g.n <= 80 else 60,
        node_color=[palette[c % len(palette)] for c in colors],
    )
    if g.n <= 80:  # numéro de fréquence : lisible même sans distinguer les couleurs
        nx.draw_networkx_labels(nxg, pos, {v: colors[v] + 1 for v in range(g.n)}, ax=ax, font_size=7)
    ax.set_title(title)
    ax.set_axis_off()
    return fig


st.set_page_config(page_title="cartago : allocation de fréquences", layout="wide")
st.title("Combien de fréquences au minimum ?")
st.caption("Chaque point est un émetteur, chaque trait un brouillage possible, chaque couleur une fréquence.")

st.sidebar.header("1. Le problème")
g = choose_graph()
st.sidebar.header("2. Le solveur")
strategy = st.sidebar.selectbox("Stratégie de recherche", STRATEGIES, index=STRATEGIES.index("dichotomy"))
encoding = st.sidebar.selectbox("Encodage Z3", ENCODINGS, index=ENCODINGS.index("onehot"))
symmetry = st.sidebar.selectbox("Coupe de symétrie", SYMMETRIES, index=SYMMETRIES.index("clique_prec"))
if strategy == "optimize":
    st.sidebar.caption("`optimize` utilise toujours l'encodage entier avec clique fixée.")
timeout_s = st.sidebar.slider("Temps maximum par solveur (s)", 1, 60, 20)

st.write(f"**Graphe** : {g.n} sommets, {g.m} arêtes.")

if not st.button("Résoudre", type="primary"):
    st.stop()

with st.spinner("Résolution en cours…"):
    t0 = time.perf_counter()
    heuristic = dsatur(g)
    t_heuristic = time.perf_counter() - t0
    with z3_lock():
        res = chromatic_number(g, strategy, encoding, symmetry, timeout_s=timeout_s)
    exact = exact_dsatur(g, time_limit=timeout_s)

if res.optimal:
    st.success(f"Optimum prouvé : il faut exactement **{res.upper}** fréquences.")
else:
    st.warning(
        f"Temps écoulé sans preuve : le minimum est entre **{res.lower}** et **{res.upper}** fréquences."
    )

c1, c2, c3 = st.columns(3)
c1.metric("DSATUR (heuristique)", f"{num_colors(heuristic)} fréquences")
c2.metric("Borne inférieure prouvée", res.lower)
c3.metric("Meilleure solution Z3", f"{res.upper} fréquences")

if g.n:
    pts = g.meta.get("pts")
    if pts:
        pos = dict(enumerate(pts))
    else:
        nxg = nx.Graph(list(g.edges))
        nxg.add_nodes_from(range(g.n))
        pos = nx.spring_layout(nxg, seed=0)
    left, right = st.columns(2)
    left.pyplot(draw(g, pos, heuristic, f"DSATUR : {num_colors(heuristic)} fréquences"))
    right.pyplot(draw(g, pos, res.colors, f"Z3 : {res.upper} fréquences"))

st.subheader("Comment la preuve est construite")
st.write(
    f"Au départ : une clique de **{len(res.clique)}** émetteurs tous en conflit donne le minimum, "
    f"et DSATUR donne **{num_colors(heuristic)}** comme maximum."
)
meaning = {
    "sat": "possible (SAT) : solution trouvée",
    "unsat": "impossible (UNSAT) : le minimum monte",
    "unknown": "pas de réponse à temps",
    "optimize-sat": "minimum trouvé par Z3 Optimize",
    "optimize-unknown": "pas de réponse à temps",
}
if res.calls:
    st.table(
        [
            {"Question posée à Z3": f"Possible avec {k} fréquences ?" if k >= 0 else "Minimiser",
             "Réponse": meaning[status], "Temps (s)": f"{seconds:.3f}"}
            for k, status, seconds in res.calls
        ]
    )
else:
    st.write("La clique et DSATUR donnent la même valeur : aucune question à poser à Z3.")

st.subheader("Comparaison et vérification")
rows = []
for method, colors, proven, seconds in (
    ("DSATUR", heuristic, False, t_heuristic),
    ("Branch & bound (sans Z3)", exact.colors, exact.optimal, exact.seconds),
    (f"Z3 ({'int, clique' if strategy == 'optimize' else f'{encoding}, {symmetry}'})",
     res.colors, res.optimal, res.seconds),
):
    rows.append(
        {"Méthode": method, "Fréquences": num_colors(colors), "Optimum prouvé": "oui" if proven else "non",
         "Temps (s)": f"{seconds:.3f}",
         "Vérificateur indépendant": "valide" if verify_coloring(g.n, g.edges, colors).valid else "INVALIDE"}
    )
st.table(rows)
