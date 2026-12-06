"""Test de fumée de l'interface Streamlit (sans navigateur)."""

from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_interface_resout_et_controle():
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    at.sidebar.radio[0].set_value("Saisir").run()
    assert not at.exception
    next(b for b in at.button if b.label == "Résoudre").click().run()
    assert not at.exception and not at.error
    assert any("solution valide" in s.value for s in at.success)
    next(b for b in at.button if "Contrôler les estimations" in b.label).click().run()
    assert not at.exception
    verdicts = at.dataframe[0].value["verdict"].tolist()
    assert verdicts and all(v.startswith("✅") for v in verdicts)
