"""Create charts and docs/DATASET.md from the summary written by prepare_dataset.py."""

import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/data"
BLUE, GREY, INK, MUTED, GRID = "#257de0", "#b8b8b8", "#191919", "#666666", "#e6e6e6"
RARE = 1000  # classes with fewer training objects are flagged
plt.rcParams.update({"font.family": "sans-serif", "font.size": 10, "text.color": INK,
                     "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": INK})
REASONS = {"exact_copy_of_val_or_test": "identična kopija slike iz val/test",
           "near_copy_of_val_or_test": "skoro ista slika kao u val/test",
           "exact_duplicate_in_train": "identičan duplikat unutar traina",
           "no_valid_label": "prazna oznaka",
           "conflicting_duplicate_labels": "iste slike, a isti objekat ima različite klase",
           "missing_label_found_in_review": "neoznačen objekat, potvrđeno pregledom slike",
           "only_dropped_classes": "samo objekti izostavljenih klasa",
           "near_copy_of_warship_holdout": "skoro ista slika kao u skupu brodova"}
FIXES = {"polygon_converted_to_box": "poligon pretvoren u box", "zero_size_row_removed": "uklonjen box nulte veličine",
         "box_clipped_to_image": "box skraćen na ivicu slike", "repeated_row_removed": "uklonjen ponovljen red",
         "dropped_class_removed": "uklonjen box izostavljene klase",
         "wrong_column_count_row_removed": "uklonjen red s pogrešnim brojem kolona"}


def clean(ax):
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.tick_params(length=0)


def class_chart(classes, order):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.8), sharey=True, sharex=True)
    for ax, (key, title) in zip(axes, [("train_after", "Train (očišćen)"), ("val", "Val"), ("test", "Test")]):
        values = [classes[key][n]["objects"] for n in order]
        ax.barh(order, values, color=BLUE, height=0.6)
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlim(0, 200000)
        ax.set_xticks([1, 10, 100, 1000, 10000], ["1", "10", "100", "1.000", "10.000"])
        ax.grid(axis="x", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        for i, v in enumerate(values):
            ax.text(v * 1.15 if v else 0.15, i, f"{v:,}".replace(",", "."), va="center", fontsize=9)
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold")
        clean(ax)
    axes[0].invert_yaxis()
    fig.suptitle("Broj objekata po klasi (logaritamska skala)", x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "class_distribution.png", dpi=160)
    plt.close(fig)


def balance_chart(classes, order):
    shown = [n for n in order if classes["train_balanced"][n]["images"] > classes["train_after"][n]["images"] * 1.05]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for i, n in enumerate(shown):
        a, b = classes["train_after"][n]["images"], classes["train_balanced"][n]["images"]
        ax.plot([a, b], [i, i], color=GREY, linewidth=2, zorder=1)
        ax.scatter(a, i, s=64, color=GREY, zorder=2, label="prije ponavljanja" if not i else None)
        ax.scatter(b, i, s=64, color=BLUE, zorder=2, label="poslije ponavljanja" if not i else None)
        ax.text(b + 45, i, f"{a} → {b}", va="center", fontsize=9)
    ax.set_yticks(range(len(shown)), shown)
    ax.set_xlim(-20, max(classes["train_balanced"][n]["images"] for n in shown) * 1.2)
    ax.set_ylim(len(shown) - 0.5, -0.5)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    clean(ax)
    ax.set_xlabel("broj train slika s klasom", color=MUTED)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2)
    ax.set_title("Uticaj ponavljanja slika na rijetke klase", loc="left", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "rare_class_repetition.png", dpi=160)
    plt.close(fig)


def sizes(split):
    """Share of small/medium/large boxes (COCO limits, box area scaled to 640 x 640)."""
    bins = [0, 0, 0]
    for path in (ROOT / "data/military10" / split / "labels").glob("*.txt"):
        for line in path.read_text().splitlines():
            p = line.split()
            try:
                side = (float(p[3]) * float(p[4])) ** 0.5 * 640
            except (ValueError, IndexError):
                continue
            bins[0 if side < 32 else 1 if side < 96 else 2] += 1
    return [f"{100 * b / sum(bins):.0f}%" for b in bins]


def read_csv(name):
    with open(OUT / name, newline="") as f:
        return list(csv.DictReader(f))


def unlabelled(split):
    """Number and share of images without any box."""
    files = list((ROOT / "data/military10" / split / "labels").glob("*.txt"))
    empty = sum(not f.read_text().strip() for f in files)
    return f"{empty} od {len(files)} {split} slika ({percent(empty, len(files))})"


def percent(part, whole):
    return f"{100 * part / whole:.1f}%".replace(".", ",")


def main():
    s = json.loads((OUT / "summary.json").read_text())
    classes, images, p = s["classes"], s["images"], s["parameters"]
    order = sorted(classes["train_after"], key=lambda n: -classes["train_after"][n]["objects"])
    class_chart(classes, order)
    balance_chart(classes, order)
    rows = []
    for n in order:
        t, v, e = (classes[k][n] for k in ("train_after", "val", "test"))
        notes = (["**rijetka**"] if t["objects"] < RARE else []) + \
                (["nema u val"] if not v["objects"] else []) + (["nema u testu"] if not e["objects"] else [])
        rows.append(f"| {n} | {t['images']} / {t['objects']} | {v['images']} / {v['objects']} | "
                    f"{e['images']} / {e['objects']} | {s['repeat_factor'].get(n, 1)}x | {', '.join(notes)} |")
    removed = "\n".join(f"| {REASONS[k]} | {v} |" for k, v in s["removed_train_images"].items())
    fixes = "\n".join(f"| {FIXES[k]} | {v} |" for k, v in s["images_with_label_fixes"].items())
    size_rows = "\n".join(f"| {n} | " + " | ".join(sizes(n)) + " |" for n in ("train", "val", "test"))
    dropped = "\n".join(f"| {n} | {c['train']} | {c['val']} | {c['test']} |" for n, c in s["dropped_classes"].items())
    in_test = [n for n in order if classes["test"][n]["objects"]]
    objects = {n: classes["train_after"][n]["objects"] for n in order}
    top, low = order[0], order[-1]
    few = [n for n in order if 0 < classes["test"][n]["images"] < 50]
    shared = sum(r["split"] == "test" and r["issue"].startswith("exact_copy_of_val") for r in read_csv("val_test_issues.csv"))
    seen = Counter(r["content"] for r in read_csv("empty_val_review.csv"))
    text = f"""# Podaci

<!-- Generisano skriptom scripts/report_dataset.py. Ne mijenjati ručno. -->

## Izvor

- **Naziv:** Military Assets Dataset (12 Classes -Yolo8 Format). Kaggle trenutno nudi verziju 5, a broj slika se slaže s našom kopijom
- **Autor:** Ryan Madhuwala (RAW)
- **Link:** https://www.kaggle.com/datasets/rawsi18/military-assets-dataset-12-classes-yolo8-format
- **Licenca:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), potvrđeno na Kaggle stranici 23.12.2026. Podaci se smiju koristiti i mijenjati uz navođenje autora, licence i izmjena. Naše izmjene su opisane ispod.

Original se samo čita. Radna kopija je u `data/military10` i nije u repozitoriju.

## Kako ponoviti pripremu

```bash
python scripts/prepare_dataset.py --source /putanja/do/military_object_dataset
python scripts/report_dataset.py
```

## Izostavljene klase

Koristimo {len(order)} od 12 klasa. `civilian` i `trench` imaju premalo primjera i za učenje i za pouzdano mjerenje:

| Klasa | Train objekata | Val | Test |
|---|---:|---:|---:|
{dropped}

Odluka je donesena nakon kratkih poređenja, u kojima su obje klase imale AP 0 na validaciji. Brojevi su iz izvornih oznaka. Slike s drugim objektima ostaju, pa model i dalje vidi civile, ali ih ne prijavljuje.

## Broj slika / objekata po klasi

![Raspodjela klasa](../reports/data/class_distribution.png)

"Rijetka" znači manje od {RARE} objekata u očišćenom trainu.

| Klasa | Train | Val | Test | Ponavljanje | Napomena |
|---|---:|---:|---:|---:|---|
{chr(10).join(rows)}

Veličina objekata, skalirano na 640 x 640 (mali < 32 px, srednji < 96 px):

| Skup | Mali | Srednji | Veliki |
|---|---:|---:|---:|
{size_rows}

## Šta je promijenjeno

Train je smanjen s {images['train_before']} na {images['train_after']} slika. Dodatnih {images['warship_holdout']} je izdvojeno u dijagnostički skup brodova.

| Razlog uklanjanja iz traina | Slika |
|---|---:|
{removed}

| Popravka oznaka u trainu | Slika |
|---|---:|
{fixes}

Svaka izmjena je u [`changes.csv`](../reports/data/changes.csv).

**Pravila:**

- **Skoro iste slike:** razlika najviše {p['max_bits']} od 256 bita (dHash) i prosječna razlika umanjene slike najviše {p['max_diff']:g} od 255. Prag je izabran pregledom uzorka parova.
- **Provjera praga:** od 100 nasumičnih uklonjenih parova 96 prikazuje isti prizor, a 4 ne (4%, 95% interval od 1,6 do 9,8%). Parove je pregledao Haris Silajdžić uz pomoć AI alata, a popis je u [`pair_review.csv`](../reports/data/pair_review.csv). Sve četiri greške su noževi i mačevi na bijeloj pozadini. Dodatni pregled uklonjenih slika s bijelom pozadinom našao je ukupno 12 takvih slika klase `weapon`, naspram {classes['train_after']['weapon']['images']} zadržanih. Prag zato ostaje, a glavni trening nije ponavljan.
- **Duplikati u trainu:** ostaje kopija s najviše boxova. U {s['train_duplicate_groups_with_missing_boxes']} grupa ostalim kopijama su nedostajali neki boxovi.
- **Sukob oznaka:** u {s['train_duplicate_groups_removed_for_conflicting_labels']} grupa isti objekat je imao različite klase (uglavnom tenk i vojno vozilo), pa su uklonjene sve kopije.
- **Prazne oznake:** uklonjene su jer su pregledane slike uglavnom sadržavale vidljive, a neoznačene objekte.
- **Neoznačeni objekti:** probni model je predložio 132 train slike (`scripts/audit_labels.py`, vjerovatnoća od 0,7). Slike su pregledane jedna po jedna uz pomoć AI alata, pod nadzorom Harisa Silajdžića, a odluke su u [`label_review.csv`](../reports/data/label_review.csv). Pregled ne otkriva sve propuste, a kandidate je birao model, pa uzorak nije slučajan.
- **Ponavljanje:** faktor je `min({p['repeat_cap']:g}, sqrt({p['repeat_threshold']} / udio slika s klasom))`. U kratkom poređenju je ukupni rezultat na validaciji bio malo bolji s ponavljanjem.

![Ponavljanje rijetkih klasa](../reports/data/rare_class_repetition.png)

## Val i test

Slike su kopirane bajt po bajt. U oznakama su samo izostavljene dvije klase i promijenjeni brojevi klasa. Ostali problemi nisu popravljani, nego su popisani u [`val_test_issues.csv`](../reports/data/val_test_issues.csv).

## Ograničenja

- **Test ima {len(in_test)} od {len(order)} klasa.** Nedostaju `weapon` i `military_warship`, pa se mAP računa na {len(in_test)} klasa.
- **Rovovi i civili se ne prijavljuju.** Izostanak detekcije ne znači da ih na slici nema. Rezultat na 10 klasa nije uporediv s rezultatom na svih 12.
- **`military_warship` nema oznaka ni u val ni u testu.** Mjeri se samo na izdvojenom skupu od {images['warship_holdout']} slika, koji nije dio zvaničnog rezultata.
- **Dio slika nema nijednu oznaku:** {unlabelled('val')} i {unlabelled('test')}. Od {sum(seen.values())} nasumično izabranih takvih val slika {seen['ship']} prikazuje brod, {seen['camouflage_soldier']} kamuflirane vojnike, a za {seen['unclear']} nije jasno ima li objekta ([`empty_val_review.csv`](../reports/data/empty_val_review.csv), pregled Harisa Silajdžića uz pomoć AI alata). Brodovi dakle postoje u val, ali nisu označeni. Klasa bez oznaka ne ulazi u mAP, ali se tačno pronađen brod u matrici konfuzije vidi kao greška.
- **Klase su neravnomjerne.** `{top}` čini {percent(objects[top], sum(objects.values()))} objekata u trainu i ima ih {objects[top] / objects[low]:.0f} puta više nego `{low}`.
- **Neke klase imaju malo test slika:** {', '.join(f"`{n}` {classes['test'][n]['images']}" for n in few)}. Njihov AP zato može znatno varirati zbog samo nekoliko slika.
- **Val i test dijele {shared} istih slika** ({percent(shared, images['test'])} testa). To nismo mijenjali, a prag vjerovatnoće biran na val zato nije potpuno nezavisan od testa.
- **Rotirane verzije iste fotografije** ova provjera ne otkriva pouzdano, pa dio curenja može ostati.
"""
    (ROOT / "docs/DATASET.md").write_text(text)


if __name__ == "__main__":
    main()
