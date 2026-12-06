"""Tests du vérificateur : il accepte le jeu d'exemple et refuse chaque corruption, pour la bonne raison."""
import ast
import json
from pathlib import Path

import pytest

from provenance import verify as v
from provenance.claims import claim, read_jsonl

FIXTURES = Path(__file__).parent / "fixtures"
MINI_TTL, MINI_JSONL = FIXTURES / "mini.ttl", FIXTURES / "mini.jsonl"
EXPECTED = json.loads((FIXTURES / "mini_expected.json").read_text(encoding="utf-8"))
CLAIMS = read_jsonl(MINI_JSONL)
DATE = "2026-12-07T10:00:00Z"

# Une affirmation de mini.ttl, cible des corruptions
TARGET = """<< imdb:tt6751668 ex:runtime 132 ~ ex:claim_omdb_tt6751668_runtime_132_20261207T101000Z >>
    prov:wasDerivedFrom ex:OMDb ;
    prov:generatedAtTime "2026-12-07T10:10:00Z"^^xsd:dateTime ;
    ex:method "structured_field" ;
    ex:confidence 0.8 .
"""


def errors_after(tmp_path, old, new):
    """Erreurs du vérificateur quand on remplace `old` par `new` dans l'affirmation cible."""
    text = MINI_TTL.read_text(encoding="utf-8")
    assert TARGET in text and old in TARGET
    path = tmp_path / "graphe.ttl"
    path.write_text(text.replace(TARGET, TARGET.replace(old, new)), encoding="utf-8")
    return v.verify(v.load_graph(path), CLAIMS)


def rows():
    return [{"entity_id": e, "property": p, "value": value, "score": str(round(score, 4)), "strategy": "accu"}
            for (e, p), (value, score) in v.accu(CLAIMS).items()]


# --- Recalcul ---

def test_retrouve_les_reponses_attendues():
    assert v.mono_source(CLAIMS) == EXPECTED["mono_source"]
    assert v.contradictions(CLAIMS) == EXPECTED["contradictions"]
    assert v.changes(CLAIMS) == EXPECTED["changed"]


def test_accu_retrouve_l_exemple_du_readme():
    result = v.accu(CLAIMS)
    assert result["tt6751668", "runtime"] == ("132", pytest.approx(7.172, abs=1e-3))
    assert result["tt15398776", "oscarsWon"][0] == "7"
    assert result["tt0375679", "releaseYear"][0] == "2004"
    assert result["tt6155172", "oscarsWon"][0] == "2"


def test_accu_s_abstient_en_cas_d_egalite():
    tie = [claim("tt0000001", "runtime", n, "omdb", "structured_field", DATE) for n in (100, 101)]
    assert v.accu(tie) == {}
    assert v.contradictions(tie)  # contradiction interne à une source


def test_accu_compte_une_source_une_seule_fois():
    twice = [claim("tt0000001", "oscarsWon", 3, "wikipedia", m, DATE) for m in ("table_parsing", "infobox_field")]
    assert v.accu(twice) == v.accu(twice[1:])  # la plus grande confiance est gardée


# --- Graphe des affirmations ---

def test_accepte_le_jeu_d_exemple():
    assert v.verify(v.load_graph(MINI_TTL), CLAIMS) == []


@pytest.mark.parametrize("old, new, error", [
    ("    prov:wasDerivedFrom ex:OMDb ;\n", "", "source : 0 au lieu de 1"),
    ("ex:OMDb ;", "ex:OMDb, ex:Wikidata ;", "source : 2 au lieu de 1"),
    ("ex:OMDb ;", "ex:Inconnue ;", "source invalide"),
    ("ex:OMDb ;", "ex:Wikidata ;", "affirmation modifiée"),
    ('    prov:generatedAtTime "2026-12-07T10:10:00Z"^^xsd:dateTime ;\n', "", "date : 0 au lieu de 1"),
    ("^^xsd:dateTime", "", "date invalide"),
    ("2026-12-07T10:10:00Z", "2026-12-08T10:10:00Z", "affirmation modifiée"),
    ('"structured_field"', '"au_hasard"', "méthode invalide"),
    ("0.8 .", "1.5 .", "confiance invalide"),
    ("0.8 .", "0.7 .", "affirmation modifiée"),
    ("ex:runtime 132", "ex:runtime 133", "affirmation modifiée"),
    (TARGET, "", "affirmation absente"),
    ("claim_omdb_tt6751668_runtime_132", "claim_inventee", "affirmation en trop"),
    (TARGET, TARGET + "imdb:tt6751668 ex:runtime 132 .\n", "fait asserté à tort"),
])
def test_refuse_un_graphe_corrompu(tmp_path, old, new, error):
    assert any(e.startswith(error) for e in errors_after(tmp_path, old, new))


def test_refuse_une_source_du_contrat_non_declaree(tmp_path):
    path = tmp_path / "graphe.ttl"
    path.write_text(MINI_TTL.read_text(encoding="utf-8").replace("ex:OMDb a ex:Source ;", "ex:OMDb"), encoding="utf-8")
    errors = v.check_structure(v.load_graph(path))
    assert "source non déclarée : http://example.org/OMDb" in errors


def test_accepte_une_autre_ecriture_de_la_meme_confiance(tmp_path):
    assert errors_after(tmp_path, "0.8 .", "0.80 .") == []


# --- Graphe final et resolved.csv ---

def final_graph():
    facts = {(v.NamedNode(v.film(e)), v.NamedNode(v.EX + p), v.value_term(p, value))
             for e, p, value in v.retained(CLAIMS)}
    return v.load_graph(MINI_TTL) | facts


def test_accepte_le_graphe_final():
    assert v.verify(final_graph(), CLAIMS, rows()) == []


def test_refuse_un_graphe_final_sans_les_valeurs_retenues():
    errors = v.verify(v.load_graph(MINI_TTL), CLAIMS, rows())
    assert errors and all(e.startswith("fait retenu mais non asserté") for e in errors)


@pytest.mark.parametrize("change, error", [
    (lambda r: r[0].update(value="999"), "valeur 999 au lieu de"),
    (lambda r: r[0].update(score="1.0"), "score 1.0 au lieu de"),
    (lambda r: r[0].update(entity_id="tt9999999"), "abstention attendue"),
    (lambda r: r.pop(), "ligne accu absente"),
    (lambda r: r.append(dict(r[0])), "2 lignes accu"),
])
def test_refuse_un_resolved_csv_faux(change, error):
    changed = rows()
    change(changed)
    assert any(error in e for e in v.check_resolved(changed, CLAIMS))


# --- Commande et indépendance ---

def test_commande(tmp_path, capsys):
    assert v.main([str(MINI_TTL), str(MINI_JSONL)]) == 0
    assert "39 affirmations, 6 faits mono-source, 4 contradictions, 1 changements" in capsys.readouterr().out
    broken = tmp_path / "graphe.ttl"
    broken.write_text("ceci n'est pas du Turtle")
    assert v.main([str(broken), str(MINI_JSONL)]) == 1


def test_independant_du_pipeline_et_sans_sparql():
    imports = set()
    for node in ast.walk(ast.parse(Path(v.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            imports |= {f"{node.module}.{alias.name}" for alias in node.names}
        elif isinstance(node, ast.Import):
            imports |= {alias.name for alias in node.names}
    assert all(i.startswith("provenance.claims.") for i in imports if i.startswith("provenance"))
    assert "pyoxigraph.Store" not in imports  # pas de Store, donc pas de requête SPARQL
