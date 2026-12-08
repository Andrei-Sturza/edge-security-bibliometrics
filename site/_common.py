"""Helpers shared by the pages: load the pipeline's tables and print them as Markdown."""
import json
import sys
from pathlib import Path

import pandas as pd
from IPython.display import Markdown

ROOT = Path.cwd().parent if Path.cwd().name == "site" else Path.cwd()
T = ROOT / "outputs" / "tables"
sys.path.insert(0, str(ROOT / "src"))


def table(name: str) -> pd.DataFrame:
    return pd.read_csv(T / f"{name}.csv")


def summary() -> dict:
    return json.loads((T / "summary.json").read_text())


def prisma() -> dict:
    return json.loads((T / "prisma_counts.json").read_text())


def md(df: pd.DataFrame, floatfmt=".2f") -> Markdown:
    return Markdown(df.to_markdown(index=False, floatfmt=floatfmt))


def n(x) -> str:
    return f"{int(x):,}"
