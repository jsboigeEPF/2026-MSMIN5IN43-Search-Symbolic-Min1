from factcheck.export_web import build


def test_claim_without_result_is_not_verified():
    claims = [{"id": "A", "texte": "a"}, {"id": "B", "texte": "b"}]
    rows = build(claims, {"B": {"verdict": "confirme"}})
    assert [row["verdict"] for row in rows] == ["non_verifie", "confirme"]
