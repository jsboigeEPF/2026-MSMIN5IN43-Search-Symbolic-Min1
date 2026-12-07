import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import plotly.express as px
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.decoders.llm_client import LLMClient
from src.decoders.pipeline import run_level
from src.tasks.task1_json import TASK1_DATASET, TASK1_SCHEMA
from src.tasks.task2_dsl import DSL_GRAMMAR, TASK2_DATASET
from src.tasks.task3_z3 import TASK3_DATASET, TASK3_SCHEMA

RESULTS_DIR = PROJECT_ROOT / "results"
TASKS = {
    "task1_json": ("Extraction JSON", TASK1_DATASET),
    "task2_dsl": ("Requête mini-DSL", TASK2_DATASET),
    "task3_z3": ("Planification Z3", TASK3_DATASET),
}
LEVEL_NAMES = {
    0: "Prompt baseline",
    1: "Structured output",
    2: "Formatage guidé",
    3: "Validation & réparation",
}

st.set_page_config(
    page_title="Décodage contraint | G1",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(145deg, #f8fafc 0%, #ffffff 100%);
        color: #111827 !important;
    }
    [data-testid="stAppViewContainer"], [data-testid="stSidebar"] {
        color: #111827 !important;
        background-color: #f8fafc;
    }
    [data-testid="stSidebar"] { background-color: #ffffff; }
    .block-container { padding-top: 2rem; padding-bottom: 3rem; }
    .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {
        color: #111827 !important;
    }
    .stApp p, .stApp label, .stApp [data-testid="stWidgetLabel"],
    .stApp [data-testid="stWidgetLabel"] *, .stApp [data-testid="stMarkdownContainer"],
    .stApp [data-testid="stMarkdownContainer"] *, .stApp [data-testid="stCaptionContainer"] {
        color: #374151 !important;
    }
    .stApp [data-testid="stAlert"] {
        background-color: #1e293b !important;
        border: 1px solid #38bdf8 !important;
        border-radius: 0.5rem;
    }
    .stApp [data-testid="stAlert"], .stApp [data-testid="stAlert"] * {
        color: #f8fafc !important;
    }
    .stApp [data-testid="stMarkdownContainer"] code:not(pre code) {
        background-color: #f8fafc !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 0.25rem;
        color: #0f172a !important;
        padding: 0.05rem 0.25rem;
    }
    .stApp [data-testid="stExpander"] {
        background-color: #f8fafc !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 0.5rem;
    }
    .stApp [data-testid="stExpander"] details,
    .stApp [data-testid="stExpander"] summary,
    .stApp [data-testid="stExpander"] summary *,
    .stApp [data-testid="stExpander"] summary:hover,
    .stApp [data-testid="stExpander"] summary:hover *,
    .stApp [data-testid="stExpander"] details[open] > summary,
    .stApp [data-testid="stExpander"] details[open] > summary *,
    .stApp [data-testid="stExpander"] [data-testid="stExpanderDetails"],
    .stApp [data-testid="stExpander"] [data-testid="stExpanderDetails"] * {
        background-color: #f8fafc !important;
        color: #0f172a !important;
    }
    .validation-badge {
        align-items: center;
        background: #065f46;
        border-radius: 0.6rem;
        color: #ffffff !important;
        display: flex;
        font-size: 0.9rem;
        font-weight: 600;
        justify-content: space-between;
        min-height: 2.6rem;
        padding: 0.55rem 0.75rem;
    }
    .stApp [data-testid="stMarkdownContainer"] .validation-badge,
    .stApp [data-testid="stMarkdownContainer"] .validation-badge * {
        color: #ffffff !important;
    }
    .validation-badge.invalid { background: #991b1b; }
    .unsat-explanation {
        background-color: #1e293b !important;
        border: 1px solid #475569;
        border-left: 5px solid #f59e0b;
        border-radius: 0.75rem;
        color: #f8fafc !important;
        padding: 1rem 1.15rem;
    }
    .stApp [data-testid="stMarkdownContainer"] .unsat-explanation,
    .stApp [data-testid="stMarkdownContainer"] .unsat-explanation * {
        color: #f8fafc !important;
    }
    [role="tab"], [role="tab"] * { color: #374151 !important; }
    [role="tab"][aria-selected="true"], [role="tab"][aria-selected="true"] * {
        color: #111827 !important;
    }
    .stApp input, .stApp textarea, .stApp [data-baseweb="select"] * {
        color: #111827 !important;
        background-color: #ffffff;
    }
    [data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #dbe4f0; border-radius: 14px;
        padding: 16px 18px; box-shadow: 0 4px 16px rgba(30, 58, 95, .05);
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] *,
    [data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * {
        color: #111827 !important;
    }
    .stApp [data-testid="stCode"],
    .stApp [data-testid="stCode"] pre,
    .stApp [data-testid="stCode"] pre *,
    .stApp [data-testid="stCode"] code,
    .stApp [data-testid="stCode"] code *,
    .stApp [data-testid="stJson"],
    .stApp [data-testid="stJson"] * {
        background-color: #f8fafc !important;
        color: #0f172a !important;
    }
    .stApp [data-testid="stCode"],
    .stApp [data-testid="stJson"] {
        border: 1px solid #cbd5e1 !important;
        border-radius: 0.5rem;
    }
    .stApp [data-testid="stCode"] pre,
    .stApp [data-testid="stCode"] code {
        white-space: pre-wrap !important;
        overflow-wrap: anywhere;
    }
    .stApp [data-testid="stJson"] svg {
        color: #0f172a !important;
        fill: #0f172a !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_benchmark(file_path: str, modified_ns: int) -> List[Dict[str, Any]]:
    del modified_ns
    with Path(file_path).open(encoding="utf-8") as benchmark_file:
        records = json.load(benchmark_file)
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        raise ValueError("Le benchmark doit contenir une liste d'objets JSON.")
    return records


def show_result(result: Dict[str, Any], compact: bool = False) -> None:
    heading = f"Niveau {result['level']} — {LEVEL_NAMES[result['level']]}"
    if compact:
        st.markdown(f"**{heading}**")
    else:
        st.subheader(heading)
    output = result.get("output") or "(aucune sortie)"
    language = None
    if result.get("task_type") in {"task1_json", "task3_z3"} and output != "(aucune sortie)":
        try:
            parsed_output = json.loads(output)
        except json.JSONDecodeError:
            pass
        else:
            output = json.dumps(parsed_output, ensure_ascii=False, indent=2)
            language = "json"
    if compact:
        st.code(output, language=language, wrap_lines=True, width="stretch", height="content")
    else:
        st.code(output, language=language, wrap_lines=True, width="stretch")

    status_columns = st.columns(2)
    for column, key, label in (
        (status_columns[0], "syntax_valid", "Syntaxe valide"),
        (status_columns[1], "constraint_valid", "Contraintes respectées"),
    ):
        is_valid = bool(result.get(key))
        badge_class = "valid" if is_valid else "invalid"
        badge_text = "Oui" if is_valid else "Non"
        column.markdown(
            f'<div class="validation-badge {badge_class}" role="status">'
            f"<span>{label}</span><strong>{badge_text}</strong></div>",
            unsafe_allow_html=True,
        )

    if compact:
        st.caption(
            f"Score : {result.get('semantic_score', 0):.0%} · "
            f"Tentatives : {result.get('attempts', 0)} · "
            f"Tokens : {result.get('total_tokens', 0)} · "
            f"Latence : {result.get('latency_ms', 0):,.0f} ms"
        )
    else:
        metric_columns = st.columns(4)
        metric_columns[0].metric("Score sémantique", f"{result.get('semantic_score', 0):.0%}")
        metric_columns[1].metric("Tentatives", result.get("attempts", 0))
        metric_columns[2].metric("Tokens", result.get("total_tokens", 0))
        metric_columns[3].metric("Latence", f"{result.get('latency_ms', 0):,.0f} ms")
    if result.get("error"):
        st.error(f"Détail de validation : {result['error']}")


def benchmark_tab() -> None:
    st.header("Analyse & visualisations du benchmark")
    benchmark_files = sorted(
        RESULTS_DIR.glob("benchmark_*.json"),
        key=lambda path: path.stat().st_mtime_ns,
        reverse=True,
    )
    if not benchmark_files:
        st.info(f"Aucun fichier `benchmark_*.json` trouvé dans `{RESULTS_DIR}`.")
        return

    selected_file = st.selectbox(
        "Benchmark à analyser",
        benchmark_files,
        index=0,
        format_func=lambda path: path.name,
    )
    try:
        records = load_benchmark(str(selected_file), selected_file.stat().st_mtime_ns)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        st.error(f"Impossible de charger {selected_file.name} : {exc}")
        return
    if not records:
        st.warning("Ce benchmark ne contient aucun résultat.")
        return

    frame = pd.DataFrame(records)
    required_columns = {
        "task_type", "item_id", "level", "syntax_valid", "constraint_valid",
        "semantic_score", "total_tokens", "latency_ms",
    }
    missing_columns = required_columns.difference(frame.columns)
    if missing_columns:
        st.error(f"Colonnes manquantes dans le benchmark : {', '.join(sorted(missing_columns))}")
        return

    numeric_columns = ["level", "semantic_score", "total_tokens", "latency_ms"]
    for column in numeric_columns:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    st.caption(f"{len(frame)} exécutions · fichier `{selected_file.name}`")
    kpi_columns = st.columns(5)
    kpi_columns[0].metric("Validité syntaxique", f"{frame['syntax_valid'].mean():.1%}")
    kpi_columns[1].metric("Contraintes respectées", f"{frame['constraint_valid'].mean():.1%}")
    kpi_columns[2].metric("Score sémantique moyen", f"{frame['semantic_score'].mean():.2f}")
    kpi_columns[3].metric("Tokens moyens", f"{frame['total_tokens'].mean():,.0f}")
    kpi_columns[4].metric("Latence moyenne", f"{frame['latency_ms'].mean():,.0f} ms")

    st.subheader("Comparaison par tâche et niveau")
    task_values = sorted(frame["task_type"].dropna().unique().tolist())
    level_values = sorted(int(level) for level in frame["level"].dropna().unique())
    filter_columns = st.columns(2)
    selected_tasks = filter_columns[0].multiselect("Tâches", task_values, default=task_values)
    selected_levels = filter_columns[1].multiselect("Niveaux", level_values, default=level_values)
    filtered = frame[
        frame["task_type"].isin(selected_tasks) & frame["level"].isin(selected_levels)
    ].copy()
    if filtered.empty:
        st.info("Aucune ligne ne correspond aux filtres sélectionnés.")
    else:
        filtered["level_label"] = filtered["level"].map(
            lambda level: f"Niveau {int(level)}"
        )
        validity = (
            filtered.groupby(["task_type", "level_label"], as_index=False)[
                ["syntax_valid", "constraint_valid"]
            ]
            .mean()
            .melt(
                id_vars=["task_type", "level_label"],
                var_name="Mesure",
                value_name="Taux",
            )
        )
        validity["Mesure"] = validity["Mesure"].map({
            "syntax_valid": "Syntaxe valide",
            "constraint_valid": "Contraintes respectées",
        })
        validity_chart = px.bar(
            validity,
            x="task_type",
            y="Taux",
            color="Mesure",
            barmode="group",
            facet_col="level_label",
            category_orders={"level_label": [f"Niveau {level}" for level in level_values]},
            title="Validité syntaxique et respect des contraintes",
            labels={"task_type": "Tâche", "Taux": "Taux de réussite"},
            range_y=[0, 1],
            color_discrete_sequence=["#2563eb", "#10b981"],
        )
        validity_chart.update_layout(legend_title_text="")
        st.plotly_chart(validity_chart, width="stretch")

        semantic = (
            filtered.groupby(["task_type", "level_label"], as_index=False)
            ["semantic_score"]
            .mean()
        )
        semantic_chart = px.bar(
            semantic,
            x="task_type",
            y="semantic_score",
            color="level_label",
            barmode="group",
            category_orders={"level_label": [f"Niveau {level}" for level in level_values]},
            title="Qualité sémantique moyenne",
            labels={
                "task_type": "Tâche",
                "semantic_score": "Score moyen",
                "level_label": "Niveau",
            },
            range_y=[0, 1],
            color_discrete_sequence=px.colors.sequential.Blues[2:6],
        )
        st.plotly_chart(semantic_chart, width="stretch")

        cost_columns = st.columns(2)
        for column, metric, title, color in (
            (cost_columns[0], "total_tokens", "Coût moyen en tokens", "#7c3aed"),
            (cost_columns[1], "latency_ms", "Latence moyenne (ms)", "#ea580c"),
        ):
            aggregate = (
                filtered.groupby(["task_type", "level_label"], as_index=False)[metric]
                .mean()
            )
            chart = px.bar(
                aggregate,
                x="task_type",
                y=metric,
                color="level_label",
                barmode="group",
                title=title,
                labels={
                    "task_type": "Tâche",
                    metric: title,
                    "level_label": "Niveau",
                },
                color_discrete_sequence=[color, "#64748b", "#94a3b8", "#cbd5e1"],
            )
            column.plotly_chart(chart, width="stretch")

    st.subheader("Cas contradictoire : `t3_02_unsat`")
    unsat_rows = frame[frame["item_id"].astype(str).str.contains("unsat", case=False)]
    if unsat_rows.empty:
        st.info("Ce fichier ne contient pas de résultat pour une instance UNSAT.")
    else:
        st.markdown(
            '<div class="unsat-explanation" role="note">'
            "<strong>Instance infaisable — pourquoi Z3 est nécessaire</strong><br>"
            "Trois réunions de 2 h demandent 6 h de salle, alors que la fenêtre 9 h–12 h "
            "n'offre que 3 h dans l'unique salle. Aucun planning ne peut satisfaire ces "
            "contraintes simultanément : Z3 rejette donc une sortie pourtant syntaxiquement "
            "valide. Un contrôle de syntaxe seul ne détecterait pas cette contradiction."
            "</div>",
            unsafe_allow_html=True,
        )
        st.dataframe(
            unsat_rows[
                [
                    column for column in (
                        "level", "attempts", "syntax_valid", "constraint_valid",
                        "semantic_score", "total_tokens", "latency_ms", "error",
                    )
                    if column in unsat_rows.columns
                ]
            ],
            width="stretch",
            hide_index=True,
        )

    st.subheader("Résultats bruts filtrables")
    st.dataframe(filtered, width="stretch", hide_index=True)


def architecture_tab() -> None:
    st.header("Architecture & spécifications")
    st.markdown(
        "Le pipeline compare quatre degrés de contrainte sur les mêmes tâches, "
        "puis mesure la sortie avec des validateurs indépendants."
    )
    level_columns = st.columns(4)
    descriptions = [
        "Prompt baseline : génération sans contrainte structurelle côté API.",
        "Structured output : demande de sortie JSON quand le backend le permet.",
        "Formatage guidé : nettoyage et mise en forme stricte selon la tâche.",
        "Validation symbolique : vérification et boucle de réparation, jusqu'à 2 reprises.",
    ]
    for level, (column, description) in enumerate(zip(level_columns, descriptions)):
        column.markdown(
            f"**Niveau {level}**  \n"
            f"### {LEVEL_NAMES[level]}  \n{description}"
        )

    st.subheader("Les trois tâches")
    task_columns = st.columns(3)
    task_columns[0].markdown(
        "**1 · Extraction JSON**  \n"
        "Extraire les champs d'un incident et contrôler leur conformité au schéma."
    )
    task_columns[1].markdown(
        "**2 · Mini-DSL**  \n"
        "Générer une requête de filtrage conforme à la grammaire et aux jetons attendus."
    )
    task_columns[2].markdown(
        "**3 · Planning Z3**  \n"
        "Vérifier horaires, salles, chevauchements et précédences. "
        "`t3_02_unsat` est impossible : 6 h de réunions dans une salle sur une fenêtre de 3 h."
    )

    st.subheader("Spécifications détaillées")
    with st.expander("Schéma JSON — extraction", expanded=False):
        st.json(TASK1_SCHEMA)
    with st.expander("Grammaire complète — mini-DSL", expanded=False):
        st.code(DSL_GRAMMAR, language="lark")
    with st.expander("Schéma JSON et contraintes — planning Z3", expanded=False):
        st.json(TASK3_SCHEMA)
        st.markdown("**Exemple satisfaisable : `t3_01`**")
        st.json(TASK3_DATASET[0]["constraints"])
        st.markdown("**Cas contradictoire : `t3_02_unsat`**")
        st.json(TASK3_DATASET[1]["constraints"])


st.title("Décodage contraint")
st.markdown(
    "**G1 · Forcer un LLM à produire des sorties valides**  \n"
    "Comparez le formatage, les contraintes métier et la validation symbolique."
)

with st.sidebar:
    st.header("Paramètres de la démo")
    backend = st.selectbox(
        "Backend LLM",
        ["openrouter", "mock"],
        index=0,
    )
    if backend == "mock":
        st.info("Mock est une simulation locale : aucun appel API réel n'est effectué.")
    task_type = st.selectbox(
        "Tâche",
        list(TASKS),
        format_func=lambda key: TASKS[key][0],
    )
    task_items = TASKS[task_type][1]
    selected_item = st.selectbox(
        "Item de référence",
        task_items,
        format_func=lambda item: f"{item['id']} — {item['prompt'][:72]}",
    )
    prompt_mode = st.radio("Entrée", ["Item du dataset", "Prompt personnalisé"])
    custom_prompt = ""
    if prompt_mode == "Prompt personnalisé":
        custom_prompt = st.text_area(
            "Votre prompt",
            value=selected_item["prompt"],
            height=130,
        )
        st.caption(
            "La validation sémantique reste comparée à l'item de référence sélectionné."
        )
    execution_mode = st.radio(
        "Mode d'exécution",
        ["Un niveau", "Comparer les 4 niveaux"],
    )
    selected_level = 0
    if execution_mode == "Un niveau":
        selected_level = st.selectbox(
            "Niveau",
            [0, 1, 2, 3],
            format_func=lambda level: f"{level} — {LEVEL_NAMES[level]}",
        )

demo_tab, analysis_tab, architecture = st.tabs(
    ["Démo interactive", "Analyse du benchmark", "Architecture & spécifications"]
)

with demo_tab:
    st.header("Démo interactive en direct")
    st.caption(
        "Sélection actuelle : "
        f"**{TASKS[task_type][0]}** · item **{selected_item['id']}** · backend **{backend}**"
    )
    if prompt_mode == "Prompt personnalisé":
        st.info(
            "Le prompt est personnalisé, mais les critères de validation restent ceux "
            "de l'item de référence choisi dans la barre latérale."
        )
    with st.expander("Prompt envoyé au modèle"):
        st.write(custom_prompt if prompt_mode == "Prompt personnalisé" else selected_item["prompt"])

    if st.button("Lancer la génération", type="primary"):
        prompt = custom_prompt.strip() if prompt_mode == "Prompt personnalisé" else selected_item["prompt"]
        if not prompt:
            st.warning("Saisissez un prompt avant de lancer la génération.")
        else:
            item = dict(selected_item)
            item["prompt"] = prompt
            try:
                client = LLMClient(backend=backend)
            except (RuntimeError, ValueError) as exc:
                st.error(f"Impossible d'initialiser le backend {backend} : {exc}")
            else:
                levels = range(4) if execution_mode == "Comparer les 4 niveaux" else [selected_level]
                results: List[tuple[int, Dict[str, Any] | None, str | None]] = []
                with st.spinner("Génération et validation en cours…"):
                    for level in levels:
                        try:
                            results.append((level, run_level(client, task_type, item, level), None))
                        except (RuntimeError, ValueError) as exc:
                            results.append((level, None, str(exc)))

                st.session_state["last_demo_run"] = {
                    "backend": client.backend,
                    "task_type": task_type,
                    "task_label": TASKS[task_type][0],
                    "item_id": selected_item["id"],
                    "compare_levels": execution_mode == "Comparer les 4 niveaux",
                    "results": results,
                }

    last_demo_run = st.session_state.get("last_demo_run")
    if last_demo_run:
        st.info(
            f"Dernier test réalisé — backend : **{last_demo_run['backend']}** · "
            f"tâche : **{last_demo_run['task_label']}** · "
            f"item : **{last_demo_run['item_id']}**"
        )
        results = last_demo_run["results"]
        if last_demo_run["compare_levels"]:
            for row_start in range(0, len(results), 2):
                columns = st.columns(2)
                for column, (level, result, error) in zip(
                    columns, results[row_start:row_start + 2]
                ):
                    with column:
                        with st.container(border=True):
                            if result is None:
                                st.markdown(
                                    f"**Niveau {level} — {LEVEL_NAMES[level]}**"
                                )
                                st.error(f"Échec du niveau {level} : {error}")
                            else:
                                show_result(result, compact=True)
        else:
            level, result, error = results[0]
            if result is None:
                st.error(f"Échec du niveau {level} : {error}")
            else:
                with st.container(border=True):
                    show_result(result)

with analysis_tab:
    benchmark_tab()

with architecture:
    architecture_tab()
