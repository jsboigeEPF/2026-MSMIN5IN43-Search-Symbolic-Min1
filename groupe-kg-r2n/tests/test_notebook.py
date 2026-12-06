"""Le notebook d'analyse s'exécute de bout en bout sans erreur (T42), sur le jeu d'exemple et sans réseau.
Un jeu de référence fictif fait aussi tourner les sections « exactitude » et « typologie »."""
from pathlib import Path

import nbformat
from nbclient import NotebookClient

NOTEBOOK = Path(__file__).parents[1] / "notebooks" / "analyse.ipynb"
FICTIONAL_GOLD = """entity_id,property,true_value,type
tt6751668,runtime,132,erreur
tt15398776,oscarsWon,7,erreur
tt0375679,releaseYear,2004,date
tt6155172,oscarsWon,3,erreur
"""


def test_notebook_s_execute_de_bout_en_bout(tmp_path, monkeypatch):
    gold = tmp_path / "gold.csv"
    gold.write_text(FICTIONAL_GOLD, encoding="utf-8")
    monkeypatch.setenv("PROVENANCE_DEMO", "1")
    monkeypatch.setenv("PROVENANCE_GOLD", str(gold))
    monkeypatch.delenv("PROVENANCE_GRAPH", raising=False)
    monkeypatch.setenv("PROVENANCE_OUTPUTS", str(tmp_path))
    notebook = nbformat.read(NOTEBOOK, as_version=4)
    NotebookClient(notebook, timeout=120, kernel_name="python3",
                   resources={"metadata": {"path": str(NOTEBOOK.parent)}}).execute()
    outputs = "".join(o.get("text", "") for cell in notebook.cells for o in cell.get("outputs", []))
    assert "JEU D'EXEMPLE" in outputs
    assert "4 contradictions sur 9" in outputs
    images = sum("image/png" in o.get("data", {}) for cell in notebook.cells for o in cell.get("outputs", []))
    assert images == 4  # fiabilité apprise, exactitude, typologie, encodages
