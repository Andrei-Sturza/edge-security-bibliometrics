from edgebib.screening import apply_rules, needs_abstract_check, suggest_ec2, suggest_ec3, doc_type


def rec(pid, title, types=None, venue="", cites=0, journal=None, ext=None):
    return {"paperId": pid, "title": title, "publicationTypes": types, "venue": venue,
            "publicationVenue": {"name": venue} if venue else None, "journal": journal,
            "citationCount": cites, "year": 2022, "externalIds": ext or {}}


def test_rules_r1_r2_r3():
    recs = [
        rec("a", "Federated intrusion detection at the edge", ["JournalArticle"], "IEEE Access", 10),
        rec("b", "Federated Intrusion Detection at the Edge.", ["JournalArticle"], "Sensors", 3),  # duplicate
        rec("c", "A book on edge security", ["Book"], ""),                                          # R1
        rec("d", "An arXiv-only preprint on IDS", None, "arXiv.org"),                                 # R2
        rec("e", "Untyped paper with a venue", None, "Computer Networks"),                            # kept by venue
    ]
    df, flow = apply_rules(recs)
    d = dict(zip(df.paperId, df.reason))
    assert d["c"].startswith("R1") and d["d"].startswith("R2") and d["b"].startswith("R3")
    assert d["e"] == "kept by venue rule (untyped)"
    assert d["a"] == ""                       # the most cited duplicate is kept
    assert flow == {"identified": 5, "after_R1": 4, "after_R2": 3, "after_R3": 2}


def test_screening_flags():
    assert needs_abstract_check("Video anomaly detection for smart cities")
    assert needs_abstract_check("Context-aware data operation strategies in edge systems")
    assert not needs_abstract_check("DDoS attack detection in fog computing")
    assert suggest_ec2("Guest Editorial: Edge Security") and suggest_ec2("RETRACTED ARTICLE: x")
    assert suggest_ec3("КОНЦЕПЦІЯ ЗАСТОСУВАННЯ РОЗПОДІЛЕНИХ СИСТЕМ")
    assert not suggest_ec3("Intrusion detection in Edge-of-Things computing")


def test_doc_type():
    assert doc_type({"publicationTypes": ["Review", "JournalArticle"]}) == "Review"
    assert doc_type({"publicationTypes": ["Conference"]}) == "Conference Paper"
    assert doc_type({"publicationTypes": None, "publicationVenue": {"type": "conference"}}) == "Conference Paper"
