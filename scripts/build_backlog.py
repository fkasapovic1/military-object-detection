"""Validate docs/tickets.yaml and write docs/TICKETS.md and docs/BACKLOG.md."""

from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from pathlib import Path

import yaml

DOCS = Path(__file__).resolve().parents[1] / "docs"
CRITERIA = {"P": "Problem, izvori i literatura", "K": "Kreativnost", "A": "Arhitektura, optimizacija i metrike",
            "D": "Kvalitet podataka", "C": "Čist kod i GitHub", "G": "Grafikoni", "S": "Poster",
            "Z": "Zaključci i budući koraci"}
STATUS = {"todo": "za uraditi", "in_progress": "u toku", "review": "na pregledu", "done": "završeno"}


def validate(tickets):
    by_id = {t["id"]: t for t in tickets}
    assert len(by_id) == len(tickets), "duplicate ticket id"
    list(TopologicalSorter({t["id"]: t["deps"] for t in tickets}).static_order())  # raises CycleError
    for t in tickets:
        assert t["owner"] != t["reviewer"], f"{t['id']}: owner reviews own work"
        assert 0 < t["hours"] <= 4, f"{t['id']}: more than 4 hours"
        assert t["status"] in STATUS and set(t["criteria"]) <= set(CRITERIA), t["id"]
        for d in t["deps"]:
            assert by_id[d]["due"] <= t["due"], f"{t['id']} is due before its dependency {d}"
    assert max(Counter(t["owner"] for t in tickets).values()) <= 6, "more than 6 tickets per member"
    assert {c for t in tickets for c in t["criteria"]} == set(CRITERIA), "criterion not covered"


def main():
    tickets = yaml.safe_load((DOCS / "tickets.yaml").read_text())
    validate(tickets)
    note = "<!-- Generisano iz docs/tickets.yaml skriptom scripts/build_backlog.py. -->\n"
    hours = defaultdict(int)
    out = ["# Ticketi\n", note, "Sati su aktivan rad, bez trajanja treninga.\n"]
    for owner in dict.fromkeys(t["owner"] for t in tickets):
        out.append(f"## {owner}\n")
        for t in (t for t in tickets if t["owner"] == owner):
            hours[owner] += t["hours"]
            out.append(f"### {t['id']} - {t['title']}\n\n{t['desc']}\n\n"
                       f"- **Prihvatanje:** {t['accept']}\n"
                       f"- **Reviewer (opcionalno):** {t['reviewer']} | **Prioritet:** {t['priority']} | **{t['scope']}**\n"
                       f"- **Sati:** {t['hours']} | **Rok:** {t['due']} | **Zavisi od:** {', '.join(t['deps']) or '-'}\n"
                       f"- **Kriteriji:** {', '.join(CRITERIA[c] for c in t['criteria'])}\n")
    out.append("## Ukupno\n\n| Član | Sati |\n|---|---:|\n" + "\n".join(f"| {o} | {h} |" for o, h in hours.items()))
    (DOCS / "TICKETS.md").write_text("\n".join(out) + "\n")
    rows = [f"| {t['id']} | {t['title']} | {t['owner']} | {t['phase']} | {t['priority']} | {t['due']} | "
            f"{'#' + str(t['issue']) if t.get('issue') else '-'} | {STATUS[t['status']]} |" for t in tickets]
    (DOCS / "BACKLOG.md").write_text("# Backlog\n\n" + note + "\nDetalji su u [TICKETS.md](TICKETS.md).\n\n"
        "| ID | Naslov | Odgovoran | Faza | Prioritet | Rok | Issue | Status |\n|---|---|---|---|---|---|---|---|\n"
        + "\n".join(rows) + "\n")
    print(f"{len(tickets)} tickets valid; hours: {dict(hours)}")


if __name__ == "__main__":
    main()
