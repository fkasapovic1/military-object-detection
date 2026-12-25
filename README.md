# Military Object Detection

Detekcija i praćenje 10 klasa vojnih i civilnih objekata u realnom vremenu, s Android aplikacijom koja radi na samom telefonu. Projekat iz predmeta *Metode i primjena vještačke inteligencije*.

> Isključivo akademski projekat. Nije namijenjen za geolociranje, navođenje ni operativnu upotrebu.

**Status:** konačni model na testu ima **mAP50 71,3%** i **mAP50-95 49,1%** ([rezultati](docs/RESULTS.md)). Aplikacija na Galaxy A54 radi na [oko 9 FPS](docs/EXPERIMENTS.md#brzina-uživo-na-telefonu).

## Ukratko

| Pitanje | Odgovor |
|---|---|
| Da li je konačni model bolji od početnog? | **Da.** Na testu mAP50-95 raste sa 41,0 na 49,1, a 95% interval razlike je od 5,7 do 10,2 poena ([rezultati](docs/RESULTS.md)) |
| Održava li se rezultat na novim slikama? | **U prosjeku da:** 50,4 na validaciji i 49,1 na testu. `soldier` i `military_vehicle` su ipak mnogo slabiji |
| Da li je YOLO26s dobar izbor? | U kratkom poređenju pod istim uslovima bolji je od YOLO26n (33,4 prema 30,4) i YOLOv8s (26,5) ([poređenje](docs/EXPERIMENTS.md#veličina-i-arhitektura-modela-24-i-25122026)) |
| Šta najbolje prepoznaje? | Avione, tenkove i kamuflirane vojnike (AP50 95,8, 86,4 i 85,0) |
| Gdje najviše griješi? | Kod vojnih vozila (AP50 21,1), koja često naziva tenkom ([analiza grešaka](docs/ERRORS.md)) |
| Radi li uživo na telefonu? | **Da,** oko 9 FPS na 512 px. INT8 model na ovom telefonu nije brži ([mjerenje](docs/EXPERIMENTS.md#brzina-uživo-na-telefonu)) |
| Šta mu najviše smeta? | Zamućenje i šum. Mrak i magla mu smetaju manje ([otpornost](docs/ROBUSTNESS.md)) |

**Više:** [završni izvještaj](docs/REPORT.md) · [poster (PDF)](reports/poster/poster.pdf) · [notebooci s analizom](notebooks/)

![Primjeri tačnih i pogrešnih detekcija](reports/examples/detections.jpg)

*Ručno izabrani primjeri s validacije: gore tačne detekcije, dole greške.*

## Kako radi

```mermaid
flowchart LR
  A[Dataset] --> B[Čišćenje]
  B --> C[Trening<br>YOLO26s]
  C --> D[Evaluacija]
  C --> E[Izvoz u<br>LiteRT]
  E --> F[Android<br>kamera i GPU]
  F --> G[ByteTrack<br>ID objekta]
```

Trening skup je očišćen s 21.978 na 18.056 slika: uklonjeni su duplikati, kopije iz validacije i testa i sporne oznake ([podaci](docs/DATASET.md)). Mreža i trening su opisani u [arhitekturi](docs/ARCHITECTURE.md).

![Konačni i početni model na testu](reports/test/comparison.png)

## Demo

[![Demo video aplikacije na Galaxy A54](reports/demo/preview.jpg)](reports/demo/demo.mp4)

*[Video](reports/demo/demo.mp4) (1:53) je snimak ekrana Galaxy A54 dok kamera gleda monitor. Prvo se vide slike iz validacije koje se pomjeraju, a zatim avioni u letu. Broj ispred klase je ID objekta. Scene su ručno izabrane, pa video nije mjera tačnosti. Vide se i greške: kamion i artiljerija su dio vremena nazvani `military_vehicle`, a kod brzih aviona box kasni.*

*Avioni su iz videa [10 Minutes of FIGHTER JETS in Action!](https://www.youtube.com/watch?v=PdnIV2Oz7Vo) autora AirshowStuffVideos. Prava na taj video ima autor i na njega se ne odnosi licenca ovog projekta.*

## Zaključci

1. **Duži trening, ponavljanje rijetkih klasa i MuSGD zajedno daju jasno bolji model** od početnog. Oba su učena na očišćenim podacima.
2. **Detekcija i praćenje mogu raditi na telefonu srednje klase**, bez interneta.
3. **Podaci su glavno ograničenje:** neravnomjerne klase, oznake koje nedostaju i premalo primjera za neke klase.

**Budući koraci:** više slika vojnih vozila, artiljerije i udaljenih vojnika, dopunjene oznake, trening sa zamućenim i zašumljenim slikama, ponavljanje treninga s više seedova i puni trening drugih arhitektura.

## Pokretanje

Potreban je Python 3.12.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest
```

Preuzmite [dataset s Kagglea](https://www.kaggle.com/datasets/rawsi18/military-assets-dataset-12-classes-yolo8-format), raspakujte ga i pokrenite:

```bash
python scripts/prepare_dataset.py --source /putanja/do/military_object_dataset
caffeinate -i python scripts/train.py --data data/military10/balanced.yaml --name main
python scripts/train.py --resume runs/main/weights/last.pt   # nastavak nakon prekida
```

Evaluacija (prag vjerovatnoće se bira na validaciji, a test se pokreće jednom, samo za završni model):

```bash
python scripts/evaluate.py main --split val
python scripts/evaluate.py main --split warship
python scripts/report_training.py main   # grafikoni treninga
python scripts/compare_heads.py main     # poređenje dvije izlazne grane
python scripts/compare_exports.py --size 640 --variant int8   # tačnost izvezenog modela
python scripts/evaluate.py main --split test --final
python scripts/report_test.py             # grafikoni završnog mjerenja
python scripts/bootstrap_test.py          # intervali pouzdanosti
python scripts/robustness.py main         # mrak, magla, zamućenje i šum
python scripts/show_examples.py           # primjeri detekcija
python scripts/compare_earlier.py /putanja/do/best.pt   # poređenje s ranijim YOLOv8m
python scripts/build_poster.py            # poster iz sačuvanih rezultata
```

## Struktura

| Putanja | Sadržaj |
|---|---|
| `scripts/` | Priprema podataka, treniranje, evaluacija i izvještaji |
| `android/` | [Android aplikacija](android/README.md) |
| `configs/` | Parametri treniranja |
| `notebooks/` | Analiza s grafikonima: [podaci](notebooks/01_data.ipynb), [trening](notebooks/02_training.ipynb), [poređenje modela](notebooks/03_model_comparison.ipynb), [test](notebooks/04_test_results.ipynb), [greške i otpornost](notebooks/05_errors_and_robustness.ipynb), [telefon](notebooks/06_phone.ipynb) |
| `tests/` | Testovi |
| `reports/` | Grafikoni i zapisi izmjena |
| `docs/` | [Završni izvještaj](docs/REPORT.md), [plan](docs/PLAN.md), [arhitektura](docs/ARCHITECTURE.md), [eksperimenti](docs/EXPERIMENTS.md), [plan testa](docs/TEST_PLAN.md), [rezultati](docs/RESULTS.md), [analiza grešaka](docs/ERRORS.md), [otpornost](docs/ROBUSTNESS.md), [podaci](docs/DATASET.md), [literatura](docs/LITERATURE.md), [backlog](docs/BACKLOG.md), [ticketi](docs/TICKETS.md), [tim](docs/TEAM.md) |
| `data/`, `runs/` | Samo lokalno, nisu u Gitu |

## Licenca

Kod je pod [AGPL-3.0](LICENSE), kao i Ultralytics YOLO na kojem se zasniva. Dataset je pod licencom CC BY 4.0, a autor je naveden u [DATASET.md](docs/DATASET.md).
