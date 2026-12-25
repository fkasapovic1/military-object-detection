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
    column = [row[matrix["labels"].index("military_vehicle")] for row in matrix["values"]]
    return {"map50": percent(final["mAP50"]), "map": percent(final["mAP50-95"]),
            "precision": percent(final["precision"]), "recall": percent(final["recall"]),
            "map0": percent(initial["mAP50-95"]), "gain": percent(gain["value"]),
            "gain_low": percent(gain["interval"][0]), "gain_high": percent(gain["interval"][1]),
            "fps": number(speed["fps"]), "ms": f"{speed['median_ms']:.0f}",
            "clean": percent(read("robustness/main.json")["clean"]["mAP50-95"]),
            "vehicles": sum(column), "vehicles_ok": column[matrix["labels"].index("military_vehicle")],
            "vehicles_tank": column[matrix["labels"].index("military_tank")],
            **{f"ap_{n}": percent(c["AP50"]) for n, c in final["classes"].items()}}


PAGE = """<!DOCTYPE html>
<html lang="bs"><head><meta charset="utf-8"><title>Detekcija i praćenje vojnih i civilnih objekata</title>
<style>
@page {{ size: 594mm 841mm; margin: 0 }}
* {{ box-sizing: border-box; margin: 0 }}
body {{ width: 594mm; height: 841mm; padding: 22mm 28mm 16mm; background: #fff; color: #191919;
  font: 22pt/1.35 "Helvetica Neue", Arial, sans-serif; display: flex; flex-direction: column; gap: 10mm }}
header {{ border-bottom: 2mm solid #257de0; padding-bottom: 7mm }}
h1 {{ font-size: 59pt; line-height: 1.08; letter-spacing: -.02em; margin-bottom: 6mm }}
header p {{ font-size: 24pt; color: #555 }}
h2 {{ font-size: 31pt; color: #1b63b5; margin-bottom: 3mm; line-height: 1.15 }}
.facts {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12mm }}
.facts b {{ display: block; font-size: 78pt; line-height: 1; letter-spacing: -.03em }}
.facts span {{ color: #555 }}
main {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8mm 18mm; flex: 1; align-content: space-between }}
ul {{ padding-left: 9mm }} li {{ margin-bottom: 1.5mm }}
img {{ width: 100%; display: block }}
.chart {{ width: auto; margin: 0 auto }}
.app {{ display: grid; grid-template-columns: 1fr 1.4fr; gap: 14mm }} .app div > div {{ margin-top: 6mm }}
.wide {{ grid-column: 1 / -1 }}
.note {{ font-size: 18pt; color: #555; margin-top: 2mm }}
.flow {{ display: flex; gap: 11mm }}
.flow div {{ flex: 1; background: #eaf2fc; padding: 6mm 7mm; position: relative }}
.flow div:not(:last-child)::after {{ content: "→"; position: absolute; right: -9.2mm; top: 35%; color: #257de0; font-size: 32pt; line-height: 1 }}
.flow b {{ display: block; font-size: 27pt }} .flow span {{ font-size: 20pt; line-height: 1.3; display: block }}
footer {{ border-top: .5mm solid #ccc; padding-top: 6mm; font-size: 18pt; color: #555 }}
</style></head><body>
<header><h1>Detekcija i praćenje vojnih i civilnih objekata na telefonu</h1>
<p>Faris Kasapović, Haris Silajdžić, Adil Tutun, Adnan Dervišević<br>
Metode i primjena vještačke inteligencije, decembar 2026.</p></header>

<section class="facts">
<div><b>{map50}%</b><span>mAP50 na testu</span></div>
<div><b>{map}%</b><span>mAP50-95 na testu</span></div>
<div><b>{fps}</b><span>slika u sekundi na Galaxy A54</span></div>
<div><b>10</b><span>klasa objekata</span></div>
</section>

<main>
<section><h2>Problem</h2><p>Prepoznati i pratiti objekte uživo, na samom telefonu, bez slanja slika na internet.
Teškoće su kamuflaža, mali objekti, slična vozila i malo primjera za neke klase.</p></section>
<section><h2>Podaci</h2><p>Javni Kaggle dataset. Trening skup je očišćen sa 21.978 na 18.056 slika: uklonjeni su duplikati,
kopije iz validacije i testa i sporne oznake. Slike rijetkih klasa se ponavljaju.</p></section>

<section class="wide"><h2>Kako radi</h2><div class="flow">
<div><b>Podaci</b><span>čišćenje i zapis svake izmjene</span></div>
<div><b>YOLO26s</b><span>dotreniran, 9,5 miliona parametara</span></div>
<div><b>LiteRT</b><span>FP32 model, ulaz 512 px</span></div>
<div><b>Android</b><span>CameraX i GPU, {ms} ms po slici</span></div>
<div><b>ByteTrack</b><span>svaki objekat dobija svoj ID</span></div></div></section>

<section class="wide"><h2>Konačni model je bolji od početnog za {gain} poena mAP50-95</h2>
<img class="chart" style="height: 150mm" src="../test/comparison.png" alt="Poređenje početnog i konačnog modela na testu">
<p class="note">Test je korišten jednom, po unaprijed upisanom planu. 95% interval razlike je od {gain_low} do {gain_high} poena.
Početni model je treniran 3 epohe.</p></section>

<section class="wide app"><div><h2>Aplikacija</h2><img src="app_screen.jpg" alt="Aplikacija prati vojnike i oružje na slici">
<p class="note">Snimak s telefona: ID, klasa i vjerovatnoća objekta. Kamera gleda sliku iz dataseta.</p></div>
<div><h2>Šta model dobro radi, a šta ne</h2><ul>
<li><b>Dobro:</b> avioni (AP50 {ap_military_aircraft}%), tenkovi ({ap_military_tank}%) i kamuflirani vojnici ({ap_camouflage_soldier}%).</li>
<li><b>Slabo:</b> vojna vozila ({ap_military_vehicle}%). Od {vehicles} je tačno prepoznato {vehicles_ok}, a {vehicles_tank} je nazvano tenkom.</li>
<li><b>Slabo:</b> vojnici ({ap_soldier}%), jer se mnogi propuste.</li>
<li><b>Nije mjereno na testu:</b> oružje i brodovi, jer tamo nemaju oznake.</li></ul>
<div><h2>Zaključci</h2><ul>
<li>Detekcija i praćenje rade na telefonu srednje klase, bez interneta.</li>
<li>Ulaz od 512 px je dobar kompromis brzine i tačnosti.</li>
<li>INT8 model je manji, ali na ovom telefonu sporiji.</li></ul></div>
<div><h2>Sljedeći koraci</h2><ul>
<li>Više slika vojnih vozila, artiljerije i udaljenih vojnika.</li>
<li>Ispravljene i dopunjene oznake.</li>
<li>Trening s mrakom, zamućenjem i šumom.</li></ul></div></div></section>

<section class="wide"><h2>Model je najosjetljiviji na zamućenje pokretom i šum</h2><img class="chart" style="height: 116mm" src="../robustness/robustness.png" alt="Pad tačnosti u mraku, magli, zamućenju i šumu">
<p class="note">mAP50-95 na validaciji s umjetno dodanim smetnjama. Bez smetnji: {clean}%.</p></section>
</main>
<footer>Isključivo akademski projekat, bez geolociranja, navođenja i veze s oružjem.
Dataset: Military Assets Dataset, Ryan Madhuwala (Kaggle, CC BY 4.0, izmijenjen). Model: Ultralytics YOLO26 (AGPL-3.0). Praćenje: ByteTrack (Zhang i saradnici, 2022).
Izrađeno uz pomoć AI alata.<br>github.com/fkasapovic1/military-object-detection</footer>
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
