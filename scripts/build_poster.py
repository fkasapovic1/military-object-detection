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


def values():
    """Every number on the poster that comes from a measurement."""
    initial, final = read("eval/baseline_3ep_test.json"), read("eval/main_test.json")
    gain = read("test/intervals.json")["metrics"]["mAP50-95"]["difference"]
    speed = next(e for e in read("android/speed.json")
                 if (e["imgsz"], e["precision"], e["tracking"]) == (512, "fp32", True))
    matrix = final["confusion_matrix"]
    short = read("pilot/model_size/comparison.json")
    earlier = read("earlier_model/comparison.json")["models"]
    missed = {k: v["missed"] / v["objects"] for k, v in read("errors/summary.json")["missed_by_size"].items()}
    column = [row[matrix["labels"].index("military_vehicle")] for row in matrix["values"]]
    return {"map50": percent(final["mAP50"]), "map": percent(final["mAP50-95"]),
            "precision": percent(final["precision"]), "recall": percent(final["recall"]),
            "map0": percent(initial["mAP50-95"]), "gain": percent(gain["value"]),
            "gain_low": percent(gain["interval"][0]), "gain_high": percent(gain["interval"][1]),
            "fps": number(speed["fps"]), "ms": f"{speed['median_ms']:.0f}",
            "v8s": percent(short["yolov8s_musgd_3ep"]["mAP50-95"]), "n26": percent(short["yolo26n_musgd_3ep"]["mAP50-95"]),
            "s26": percent(short["balanced_musgd_3ep"]["mAP50-95"]),
            "early": percent(earlier["earlier_yolov8m"]["mAP50-95"]), "early_final": percent(earlier["main"]["mAP50-95"]),
            "small": f"{100 * missed['small']:.0f}", "large": f"{100 * missed['large']:.0f}",
            "clean": percent(read("robustness/main.json")["clean"]["mAP50-95"]),
            "vehicles": sum(column), "vehicles_ok": column[matrix["labels"].index("military_vehicle")],
            "vehicles_tank": column[matrix["labels"].index("military_tank")],
            **{f"ap_{n}": percent(c["AP50"]) for n, c in final["classes"].items()}}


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
.screen {{ height: 98mm; object-fit: contain; object-position: left }}
.examples {{ width: 455mm; margin: 0 auto }}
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
footer {{ margin: 0 24mm; border-top: .5mm solid #ccc; padding: 4mm 0 8mm; font-size: 15.5pt; color: #555 }}
</style></head><body>
<header><div><h1>Detekcija i praćenje vojnih<br>i civilnih objekata na telefonu</h1>
<p>Faris Kasapović, Haris Silajdžić, Adil Tutun, Adnan Dervišević<br>
Metode i primjena vještačke inteligencije, decembar 2026.</p></div><img src="qr.svg" alt="QR kod repozitorija"></header>

<div class="body">
<section class="facts">
<div><b>{map}%</b><span>mAP50-95 na testu</span></div>
<div><b>{map50}%</b><span>mAP50 na testu</span></div>
<div><b>{fps}</b><span>slika u sekundi na Galaxy A54</span></div>
<div><b>10</b><span>klasa objekata</span></div>
</section>

<section class="two">
<div><h2>Problem i pitanja</h2><p>Prepoznati i pratiti objekte uživo, na samom telefonu i bez interneta.</p>
<ol><li>Da li je konačni model bolji od početnog?</li><li>Održava li se rezultat na novim slikama?</li>
<li>Koje klase su najslabije i zašto?</li></ol></div>
<div><h2>Podaci</h2><p>Javni Kaggle dataset, 10 klasa. Trening skup je očišćen s 21.978 na 18.056 slika: uklonjeni su duplikati,
kopije iz validacije i testa i sporne oznake. Slike rijetkih klasa se ponavljaju.</p></div>
</section>

<section class="flow">
<div><b>Podaci</b><span>čišćenje i zapis svake izmjene</span></div>
<div><b>YOLO26s</b><span>dotreniran, 9,5 miliona parametara</span></div>
<div><b>LiteRT</b><span>FP32 model, ulaz 512 px</span></div>
<div><b>Android</b><span>CameraX i GPU, {ms} ms po slici</span></div>
<div><b>ByteTrack</b><span>svaki objekat dobija svoj ID</span></div></section>

<section class="two wide-left">
<div><h2>1. Konačni model je bolji za {gain} poena</h2>
<img src="../test/intervals.png" alt="Razlika konačnog i početnog modela na testu s intervalima">
<p class="note">Test je mjeren jednom, po planu upisanom prije mjerenja. mAP50-95 raste sa {map0} na {map}, a 95% interval razlike je
od {gain_low} do {gain_high}. Početni model je treniran 3 epohe.</p></div>
<div><h2>Poređenje modela na validaciji</h2>
<table><tr><th>3 epohe, isti podaci i postavke</th><th>mAP50-95</th></tr>
<tr><td>YOLOv8s</td><td>{v8s}</td></tr>
<tr><td>YOLO26n</td><td>{n26}</td></tr>
<tr class="best"><td>YOLO26s</td><td>{s26}</td></tr></table>
<table style="margin-top: 5mm"><tr><th>Slike koje raniji model nije vidio</th><th>mAP50-95</th></tr>
<tr><td>Raniji YOLOv8m, 800 px</td><td>{early}</td></tr>
<tr class="best"><td>Konačni YOLO26s, 640 px</td><td>{early_final}</td></tr></table>
<p class="note">Raniji model je učen na neočišćenim podacima, 40 epoha.</p></div>
</section>

<section><h2>2. i 3. Rezultat se u prosjeku održao, ali vojna vozila i vojnici su slabi</h2>
<img class="examples" src="../examples/detections.jpg" alt="Četiri tačne i četiri pogrešne detekcije">
<p class="note">Ručno izabrani primjeri s validacije. Na testu je od {vehicles} vojnih vozila tačno prepoznato {vehicles_ok},
a {vehicles_tank} je nazvano tenkom (AP50 {ap_military_vehicle}%). Najbolji su avioni ({ap_military_aircraft}%), tenkovi ({ap_military_tank}%)
i kamuflirani vojnici ({ap_camouflage_soldier}%). Na validaciji se propušta {small}% malih i {large}% velikih objekata.</p></section>

<section class="two wide-left">
<div><h2>Zamućenje i šum smetaju mnogo više nego mrak i magla</h2>
<img src="../robustness/robustness.png" alt="Pad tačnosti u mraku, magli, zamućenju i šumu">
<p class="note">mAP50-95 na validaciji s umjetno dodanim smetnjama. Zato telefon pri snimanju treba držati mirno.</p></div>
<div><h2>Aplikacija</h2><img class="screen" src="app_screen.jpg" alt="Aplikacija prati vojnike i oružje na slici">
<p class="note">Snimak s telefona. Kamera gleda sliku iz dataseta.</p></div></section>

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
