from ingest.compile import (
    card_control,
    card_document,
    card_hazard,
    card_legal,
    card_term,
    edge_cites,
    edge_controlled_by,
    edge_has_hazard,
    edge_mentions,
    edge_needs,
    edge_uses_term,
)


def test_cards_skip_none_and_are_nonempty():
    assert "None" not in card_document("Title", "Summary")
    assert card_term("CO", "poisonous gas").startswith("CO:")
    assert "Harm:" in card_hazard("Leak", "Poisoning")
    assert card_control("Use PPE") == "Use PPE"
    assert card_legal("SG-21", "Fuel gas").startswith("SG-21:")


def test_edge_texts_differ():
    pairs = [
        edge_has_hazard("Doc", "Leak", "Poison"),
        edge_controlled_by("Doc", "Leak", "Isolate"),
        edge_cites("Doc", "SG-21", "Handle fuel gas"),
        edge_uses_term("Doc", "CO", "monitored", "poisonous"),
        edge_mentions("Hazard card", "CO", "poisonous"),
        edge_needs("BFG", "CO", "poisonous"),
    ]
    for fwd, rev in pairs:
        assert fwd and rev
        assert fwd != rev
        assert "None" not in fwd and "None" not in rev
