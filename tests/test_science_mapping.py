import numpy as np
import pandas as pd

from edgebib.dictionary import TERMS, tag
from edgebib.science_mapping import association, clean_terms, cooccurrence, thematic_map, thematic_evolution


def test_association_strength():
    terms, f, C = cooccurrence([["a", "b"], ["a", "b"], ["a", "c"]])
    S = association(C, f)
    i, j, k = terms.index("a"), terms.index("b"), terms.index("c")
    assert S[i, j] == 2 / (3 * 2) and S[i, k] == 1 / (3 * 1)
    assert np.all(np.diag(S) == 0)


def test_keyword_cleaning():
    syn = {"lstm": "rnn/lstm", "bidirectional lstm": "rnn/lstm"}
    assert clean_terms(["LSTM", "Bidirectional LSTM", "edge computing", "cnn"], {"edge computing"}, syn) == ["rnn/lstm", "cnn"]


def two_topic_docs(n=60):
    a = ["fl", "privacy", "clients", "aggregation"]
    b = ["ddos", "sdn", "flow rules", "mitigation"]
    docs = [a[: 2 + i % 3] for i in range(n)] + [b[: 2 + i % 3] for i in range(n)]
    docs += [["fl", "ddos"]] * 3
    return docs


def test_thematic_map_separates_topics():
    themes, words = thematic_map(two_topic_docs(), n=50, minfreq=5)
    assert len(themes) == 2
    groups = words.groupby("cluster").word.apply(set).tolist()
    assert {"fl", "privacy"} <= groups[0] or {"fl", "privacy"} <= groups[1]
    assert set(themes.quadrant) <= {"Motor", "Niche", "Basic", "Emerging or declining"}


def test_thematic_evolution_links_same_topic():
    early, late = two_topic_docs(40), two_topic_docs(40)
    df = pd.DataFrame({"PY": [2019] * len(early) + [2023] * len(late), "K": early + late})
    periods, themes, links = thematic_evolution(df, "K", [2020], n=50, minfreq=2)
    assert periods == ["2019-2019", "2023-2023"]
    strong = links[links.weighted_inclusion > 0.5]
    assert len(strong) >= 2


def test_dictionary():
    assert len(TERMS) == 71
    t = tag("A federated LSTM IDS evaluated on NSL-KDD and deployed on a Raspberry Pi with Kubernetes")
    for x in ("federated learning", "rnn/lstm/gru", "nsl-kdd", "raspberry pi/jetson", "containers/kubernetes"):
        assert x in t
    assert "kdd cup 99" not in t
