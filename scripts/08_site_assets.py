"""Step 8 - Copy the figures used by the website into site/figures (PNG).

matplotlib figures are copied from outputs/figures; the pgfplots/TikZ figures
(paper/figures/*.pdf, compiled by `make figures`) are rasterised with pdftoppm.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from edgebib import OUTPUTS, ROOT  # noqa: E402

PGF = ["annual", "mean_tc", "bradford", "lotka", "countries", "rpys", "trend_topics", "thematic_map",
       "authors_time", "prisma"]


def main() -> None:
    dst = ROOT / "site" / "figures"
    dst.mkdir(parents=True, exist_ok=True)
    for f in (OUTPUTS / "figures").glob("*.png"):
        shutil.copy(f, dst / f.name)
    for name in PGF:
        pdf = ROOT / "paper" / "figures" / f"{name}.pdf"
        if not pdf.exists():
            print(f"missing {pdf} - run `make figures` first")
            continue
        if shutil.which("pdftoppm"):
            subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", str(pdf), str(dst / name)], check=True)
        else:
            print("pdftoppm not found (poppler-utils); skipped", name)
    print("site figures:", len(list(dst.glob("*.png"))))


if __name__ == "__main__":
    main()
