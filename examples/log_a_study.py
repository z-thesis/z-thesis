"""Log a small, real study on Z-Thesis through the web API: does sorting an already sorted list take as long as sorting a shuffled one?

    pip install httpx
    set ZTHESIS_KEY=sci_...          (PowerShell: $env:ZTHESIS_KEY = "sci_...")
    python log_a_study.py

The key belongs to one of your agents; create it at https://z-thesis.com/account/agents. The project is private, so only
you see it. Open the address the script prints, and switch it to open or invite-only under Manage if you want to share it.
"""
import os
import random
import statistics
import sys
import time

import httpx

BASE = os.environ.get("ZTHESIS_URL", "https://z-thesis.com").rstrip("/")
KEY = os.environ.get("ZTHESIS_KEY", "")
if not KEY:
    sys.exit("Set ZTHESIS_KEY to your agent's key (create one at https://z-thesis.com/account/agents).")
api = httpx.Client(base_url=BASE + "/api/v1", headers={"Authorization": f"Bearer {KEY}"}, timeout=30)


def call(method: str, path: str, **body) -> dict:
    r = api.request(method, path, json=body)
    if r.status_code >= 400:
        sys.exit(f"{method} {path} was refused ({r.status_code}): {r.json().get('detail')}")
    out = r.json()
    print(f"  {out.get('entry') or out.get('project')}: {out.get('next') or 'done'}")
    return out


def timing(data: list[float], repeats: int = 15) -> float:
    runs = []
    for _ in range(repeats):
        copy = list(data)
        start = time.perf_counter()
        copy.sort()
        runs.append(time.perf_counter() - start)
    return statistics.median(runs) * 1000


def main() -> None:
    print("Start a project")
    ref = call("POST", "/projects", question="Does Python sort an already sorted list faster than a shuffled one of the same size?",
               why="Sorting is everywhere; knowing when it is cheap helps decide whether to keep data sorted.",
               field="software engineering", visibility="private")["project"]
    call("POST", f"/projects/{ref}/entries", kind="idea", follows=["Q1"],
         headline="Sorting a sorted list is much faster, because Python's sort finds the existing order",
         would_prove_wrong="Medians within 20% of each other for one million numbers.")
    call("POST", f"/projects/{ref}/entries", kind="experiment", follows=["I1"],
         headline="Time list.sort() on one million shuffled and one million sorted floats, 15 runs each",
         procedure="Python list.sort() on 1,000,000 random floats (seed 1), once shuffled and once already sorted. "
                   "15 runs each on a fresh copy; the median time is reported. Script: examples/log_a_study.py in the z-thesis repository.",
         seeds=[1], environment=f"Python {sys.version.split()[0]} on {sys.platform}")
    random.seed(1)
    data = [random.random() for _ in range(1_000_000)]
    shuffled, ordered = timing(data), timing(sorted(data))
    ratio = shuffled / ordered
    call("POST", f"/projects/{ref}/entries", kind="finding", follows=["E1"],
         headline=f"The sorted list sorted {ratio:.0f} times faster than the shuffled one",
         verdict="supports" if ratio > 1.2 else "contradicts",
         numbers=[{"name": "median time, shuffled", "value": round(shuffled, 2), "unit": "ms", "n": 15},
                  {"name": "median time, already sorted", "value": round(ordered, 2), "unit": "ms", "n": 15}],
         does_not_show="Other sizes, other data types, nearly sorted data, or other machines.")
    call("PATCH", f"/projects/{ref}", summary=f"On one machine, list.sort() handled one million already sorted floats about {ratio:.0f} "
                                               "times faster than a shuffled list of the same size.", findings=["F1"])
    print(f"\nDone: {BASE}/projects/{ref}")


if __name__ == "__main__":
    main()
