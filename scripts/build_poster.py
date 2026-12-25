"""Build the A1 poster (HTML and PDF) from the saved reports, so its numbers cannot differ from them.

python scripts/build_poster.py                 # needs Google Chrome for the PDF
python scripts/build_poster.py --html-only
"""

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS, OUT = ROOT / "reports", ROOT / "reports/poster"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def read(name):
    return json.loads((REPORTS / name).read_text())


def percent(value):
    return f"{100 * value:.1f}".replace(".", ",")


def number(value):
    return f"{value:.1f}".replace(".", ",")


def bars(initial, final):
    """AP50 per class on the test set: the initial model (grey) and the final one (blue)."""
    rows = []
    for name, c in sorted(final["classes"].items(), key=lambda item: -item[1]["AP50"]):
        both = (("old", initial["classes"][name]["AP50"]), ("new", c["AP50"]))
        rows.append(f"<div class='name'>{name}</div><div class='pair'>" + "".join(
            f"<div class='{kind}'><i style='width:{88 * v:.1f}%'></i>{percent(v)}</div>" for kind, v in both) + "</div>")
    return "\n".join(rows)


def robustness_rows():
    """mAP50 on validation for every disturbance and strength; darker means better."""
    results = read("robustness/main.json")
    names = {"dark": "Mrak", "fog": "Magla", "blur": "Zamućenje", "noise": "Šum"}
    rows = []
    for kind, label in names.items():
        found = [r for r in results["disturbed"] if r["kind"] == kind]  # saved from weak to strong
        cells = "".join(f"<td style='background:rgba(27,99,181,{r['mAP50']:.2f});color:{'#fff' if r['mAP50'] > .5 else '#191919'}'>"
                        f"{percent(r['mAP50'])}</td>" for r in found)
        rows.append(f"<tr><td>{label}</td>{cells}</tr>")
    return "\n".join(rows)


def phone_rows():
    """Speed on the phone and mAP50 on validation for the exported models, all with tracking."""
    rows = []
    for e in read("android/speed.json"):
        if e["tracking"]:
            model = read(f"export/main_{e['imgsz']}_{e['precision']}.json")
            best = " class='best'" if (e["imgsz"], e["precision"]) == (512, "fp32") else ""
            rows.append(f"<tr{best}><td>{e['imgsz']} px {e['precision'].upper()}</td><td>{number(model['file_mb'])}</td>"
                        f"<td>{e['median_ms']:.0f}</td><td>{number(e['fps'])}</td><td>{percent(model['mAP50'])}</td></tr>")
    return "\n".join(rows)


def values():
    """Every number on the poster that comes from a measurement."""
    initial, final = read("eval/baseline_3ep_test.json"), read("eval/main_test.json")
    gain = read("test/intervals.json")["metrics"]["mAP50"]["difference"]
    speed = next(e for e in read("android/speed.json")
                 if (e["imgsz"], e["precision"], e["tracking"]) == (512, "fp32", True))
    matrix = final["confusion_matrix"]
    missed = {k: v["missed"] / v["objects"] for k, v in read("errors/summary.json")["missed_by_size"].items()}
    column = [row[matrix["labels"].index("military_vehicle")] for row in matrix["values"]]
    return {"map50": percent(final["mAP50"]), "map50_0": percent(initial["mAP50"]),
            "map": percent(final["mAP50-95"]), "map0": percent(initial["mAP50-95"]),
            "precision": percent(final["precision"]), "recall": percent(final["recall"]),
            "gain": percent(gain["value"]),
            "gain_low": percent(gain["interval"][0]), "gain_high": percent(gain["interval"][1]),
            "fps": number(speed["fps"]), "ms": f"{speed['median_ms']:.0f}",
            "small": f"{100 * missed['small']:.0f}", "large": f"{100 * missed['large']:.0f}",
            "clean": percent(read("robustness/main.json")["clean"]["mAP50"]),
            "vehicles": sum(column), "vehicles_ok": column[matrix["labels"].index("military_vehicle")],
            "vehicles_tank": column[matrix["labels"].index("military_tank")],
            "bars": bars(initial, final), "robustness": robustness_rows(), "phone": phone_rows()}


PAGE = """<!DOCTYPE html>
<html lang="bs"><head><meta charset="utf-8"><title>Detekcija i praćenje vojnih i civilnih objekata</title>
<style>
@page {{ size: 594mm 841mm; margin: 0 }}
* {{ box-sizing: border-box; margin: 0 }}
body {{ width: 594mm; height: 841mm; background: #fff; color: #191919; overflow: hidden;
  font: 20.5pt/1.33 "Helvetica Neue", Arial, sans-serif; display: flex; flex-direction: column }}
header {{ background: #12335c; color: #fff; padding: 11mm 24mm 9mm; display: flex; justify-content: space-between; align-items: center; gap: 14mm }}
h1 {{ font-size: 58pt; line-height: 1.06; letter-spacing: -.02em; margin-bottom: 5mm }}
header p {{ font-size: 22pt; color: #d5e2f3 }}
header img {{ width: 47mm; flex: none }}
.body {{ flex: 1; padding: 7mm 24mm 3mm; display: flex; flex-direction: column; justify-content: space-between }}
.facts {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10mm }}
.facts b {{ display: block; font-size: 64pt; line-height: 1; letter-spacing: -.03em; color: #1b63b5 }}
.facts span {{ color: #555 }}
h2 {{ font-size: 28pt; color: #1b63b5; margin-bottom: 2.5mm; line-height: 1.15 }}
.two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16mm }}
.wide-left {{ grid-template-columns: 1.35fr 1fr }}
.screen {{ height: 76mm; object-fit: contain; object-position: left }}
.examples {{ width: 425mm; margin: 0 auto }}
ul, ol {{ padding-left: 9mm }} li {{ margin-bottom: 1.2mm }}
img {{ width: 100%; display: block }}
.note {{ font-size: 16.5pt; color: #555; margin-top: 1.5mm }}
.flow {{ flex: none; display: flex; gap: 11mm }}
.flow div {{ flex: 1; background: #eaf2fc; padding: 4.5mm 6mm; position: relative }}
.flow div:not(:last-child)::after {{ content: "→"; position: absolute; right: -9.2mm; top: 30%; color: #257de0; font-size: 32pt; line-height: 1 }}
.flow b {{ display: block; font-size: 24pt }} .flow span {{ font-size: 18pt; line-height: 1.25; display: block }}
table {{ width: 100%; border-collapse: collapse }}
td, th {{ padding: 1.4mm 0; border-bottom: .3mm solid #ccc; text-align: left; font-weight: normal }}
th {{ color: #555; font-size: 17pt }} td:last-child, th:last-child {{ text-align: right }}
tr.best td {{ font-weight: bold }}
.spec td {{ font-size: 18.5pt; line-height: 1.25; vertical-align: top }} .spec td:first-child {{ color: #555; width: 46mm }}
.spec td:last-child {{ text-align: left }}
.three {{ display: grid; grid-template-columns: 1fr 1.25fr .95fr; gap: 14mm }}
.num td, .num th {{ text-align: right }} .num td:first-child, .num th:first-child {{ text-align: left }}
.heat td:not(:first-child) {{ text-align: center; border: .6mm solid #fff; padding: 3mm 0 }}
.heat th:not(:first-child) {{ text-align: center }} .heat td {{ border: 0 }}
.bars {{ display: grid; grid-template-columns: 62mm 1fr; gap: 1.6mm 4mm; align-items: center }}
.name {{ text-align: right; font-size: 18pt }}
.pair div {{ display: flex; align-items: center; gap: 2.5mm; font-size: 15pt; line-height: 1; color: #555 }}
.pair i {{ height: 5.4mm; background: #a9a9a9; margin-bottom: .5mm }}
.pair .new {{ color: #191919; font-weight: bold }} .pair .new i {{ background: #257de0 }}
.key i {{ display: inline-block; width: 6mm; height: 4mm; margin-right: 2mm }}
footer {{ margin: 0 24mm; border-top: .5mm solid #ccc; padding: 4mm 0 8mm; font-size: 15.5pt; color: #555 }}
</style></head><body>
<header><div><h1>Detekcija i praćenje vojnih<br>i civilnih objekata na telefonu</h1>
<p>Faris Kasapović, Haris Silajdžić, Adil Tutun, Adnan Dervišević<br>
Metode i primjena vještačke inteligencije, decembar 2026.</p></div><img src="qr.svg" alt="QR kod repozitorija"></header>

<div class="body">
<section class="facts">
<div><b>{map50}%</b><span>mAP50 na testu</span></div>
<div><b>{precision}%</b><span>precision: tačne prijave</span></div>
<div><b>{recall}%</b><span>recall: pronađeni objekti</span></div>
<div><b>{fps}</b><span>slika u sekundi na Galaxy A54</span></div>
</section>

<section class="two">
<div><h2>Problem i pitanja</h2><p>Prepoznati i pratiti 10 klasa objekata uživo, na samom telefonu i bez interneta.</p>
<ol><li>Da li je konačni model bolji od početnog?</li><li>Održava li se rezultat na novim slikama?</li>
<li>Koje klase su najslabije i zašto?</li></ol></div>
<div><h2>Podaci</h2><p>Javni Kaggle dataset. Trening skup je očišćen s 21.978 na 18.056 slika: uklonjeni su duplikati,
kopije iz validacije i testa (dHash) i sporne oznake. Slike rijetkih klasa se u epohi ponavljaju,
po formuli iz rada LVIS, civilna vozila najviše (2,17 puta).</p>
<p>Validacija ima 2.941, a test 1.396 slika. Nisu čišćeni, a njihovi problemi su popisani.</p></div>
</section>

<section class="flow">
<div><b>Ulaz</b><span>kamera (CameraX), uklapanje u 512 × 512 × 3</span></div>
<div><b>Backbone</b><span>C3k2, SPPF i pažnja C2PSA izdvajaju osobine</span></div>
<div><b>Neck</b><span>spaja mape s korakom 8, 16 i 32 piksela</span></div>
<div><b>Glava</b><span>5.376 kandidata, prag 0,1 i NMS 0,6</span></div>
<div><b>ByteTrack</b><span>Kalmanov filter i mađarski algoritam daju ID</span></div></section>

<section class="two wide-left">
<div><h2>1. Konačni model je bolji za {gain} poena mAP50</h2>
<div class="bars">{bars}</div>
<p class="note key"><i style="background:#a9a9a9"></i>početni model (3 epohe) &nbsp; <i style="background:#257de0"></i>konačni model &nbsp; AP50 po klasi na testu (%)</p>
<p class="note">mAP50 raste sa {map50_0} na {map50}, a 95% interval razlike je od {gain_low} do {gain_high} (1000 bootstrap uzoraka).
Stroža metrika mAP50-95, glavna u planu testa, raste sa {map0} na {map}. Test je mjeren jednom.</p></div>
<div><h2>Model i trening</h2>
<table class="spec">
<tr><td>Mreža</td><td>YOLO26s, dotrenirana s COCO težina</td></tr>
<tr><td>Veličina</td><td>9,5 M parametara, 20,8 GFLOPs</td></tr>
<tr><td>Ulaz</td><td>640 px u treningu, 512 px na telefonu</td></tr>
<tr><td>Optimizator</td><td>MuSGD, momentum 0,9, batch 16</td></tr>
<tr><td>Learning rate</td><td>0,01, kosinusni pad, 3 epohe zagrijavanja</td></tr>
<tr><td>Greška</td><td>CIoU i L1 za box, BCE za klasu</td></tr>
<tr><td>Augmentacija</td><td>mosaic, MixUp 10%, okretanje, rotacija ±5°, veličina ±50%, boja</td></tr>
<tr><td>Izlaz</td><td>one-to-many grana s NMS-om, bolja od grane bez NMS-a</td></tr>
<tr><td>Trajanje</td><td>69 epoha, najbolja 49, rano zaustavljanje poslije 20 bez napretka</td></tr>
</table></div>
</section>

<section><h2>2. i 3. Rezultat se u prosjeku održao, ali vojna vozila i vojnici su slabi</h2>
<img class="examples" src="../examples/detections.jpg" alt="Četiri tačne i četiri pogrešne detekcije">
<p class="note">Ručno izabrani primjeri s validacije. Na testu je od {vehicles} vojnih vozila tačno prepoznato {vehicles_ok},
a {vehicles_tank} je nazvano tenkom. Na validaciji se propušta {small}% malih i {large}% velikih objekata.</p></section>

<section class="three">
<div><h2>Otpornost (mAP50)</h2><table class="heat"><tr><th></th><th>slabo</th><th>srednje</th><th>jako</th></tr>
{robustness}</table><p class="note">Validacija s dodanim smetnjama. Bez smetnji: {clean}.</p></div>
<div><h2>Mjerenje na telefonu</h2><table class="num"><tr><th>LiteRT, GPU</th><th>MB</th><th>ms</th><th>FPS</th><th>mAP50</th></tr>
{phone}</table><p class="note">S praćenjem, medijan tri mjerenja. mAP50 je na validaciji. Aplikacija koristi 512 px FP32.</p></div>
<div><h2>Aplikacija</h2><img class="screen" src="app_screen.jpg" alt="Aplikacija prati vojnike i oružje na slici">
<p class="note">Kamera gleda sliku iz dataseta.</p></div></section>

<section class="two">
<div><h2>Zaključci</h2><ul>
<li>Detekcija i praćenje rade na telefonu srednje klase, bez interneta.</li>
<li>512 px je kompromis brzine i tačnosti. INT8 je ovdje sporiji.</li>
<li>Glavno ograničenje su podaci: slične klase, malo primjera i oznake koje nedostaju.</li></ul></div>
<div><h2>Ograničenja i sljedeći koraci</h2><ul>
<li>Oružje i brodovi nemaju oznake u testu, a trening je urađen jednom.</li>
<li>Više slika vojnih vozila, artiljerije i udaljenih vojnika.</li>
<li>Trening sa zamućenim slikama i s više seedova.</li></ul></div></section>
</div>
<footer>Isključivo akademski projekat, bez geolociranja, navođenja i veze s oružjem.
Dataset: Military Assets Dataset, Ryan Madhuwala (Kaggle, CC BY 4.0, izmijenjen). Model: Ultralytics YOLO26 (AGPL-3.0).
Praćenje: ByteTrack (Zhang i saradnici, 2022). Izrađeno uz pomoć AI alata. github.com/fkasapovic1/military-object-detection</footer>
</body></html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--html-only", action="store_true")
    args = ap.parse_args()
    page = OUT / "poster.html"
    page.write_text(PAGE.format(**values()))
    if not args.html_only:
        subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                        f"--print-to-pdf={OUT / 'poster.pdf'}", page.as_uri()], check=True, capture_output=True)


if __name__ == "__main__":
    main()
