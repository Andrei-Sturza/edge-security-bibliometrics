import pandas as pd
import pytest

from edgebib.descriptive import bradford, cagr, g_index, h_index, life_cycle, lotka


def test_h_and_g_index():
    c = [10, 8, 5, 4, 3, 0]
    assert h_index(c) == 4
    assert g_index(c) == 5          # 30 >= 25, 30 < 36
    assert h_index([]) == 0


def test_cagr():
    assert cagr(12, 315, 7) == pytest.approx(59.48, abs=0.01)   # Assignment 3: 59.5 %


def test_bradford_zones_cover_thirds():
    df = pd.DataFrame({"SO": ["A"] * 30 + ["B"] * 20 + ["C"] * 10 + [f"S{i}" for i in range(30)]})
    z = bradford(df)
    assert list(z.SO[:1]) == ["A"]
    assert z.groupby("Zone").Freq.sum().loc["Zone 1"] <= len(df) / 3 + 1e-9
    assert set(z.Zone) == {"Zone 1", "Zone 2", "Zone 3"}


def test_lotka_exponent_of_inverse_square_data():
    authors = pd.DataFrame({"Articles": [1] * 400 + [2] * 100 + [3] * 44 + [4] * 25})
    tab, par = lotka(authors)
    assert par["beta"] == pytest.approx(2.0, abs=0.1)
    assert tab.Freq.sum() == pytest.approx(1.0)


def test_life_cycle_recovers_logistic_growth():
    import math
    K, tm, dt = 1000, 8, 6
    years = list(range(2015, 2025))
    t = [y - 2014 for y in years]
    n = [K * (math.log(81) / dt) * math.exp(-(math.log(81) / dt) * (x - tm)) /
         (1 + math.exp(-(math.log(81) / dt) * (x - tm))) ** 2 for x in t]
    params, _ = life_cycle(pd.DataFrame({"PY": years, "Articles": n}))
    assert params["R2 (annual)"] > 0.99
    assert params["peak year"] == pytest.approx(2014 + tm, abs=0.5)
