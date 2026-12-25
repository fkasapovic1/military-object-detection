# Military Object Detection

Detekcija i praćenje 10 klasa vojnih i civilnih objekata u realnom vremenu, s Android aplikacijom koja radi na samom telefonu. Projekat iz predmeta *Metode i primjena vještačke inteligencije*.

> Isključivo akademski projekat. Nije namijenjen za geolociranje, navođenje ni operativnu upotrebu.

**Rezultat na testu:** **mAP50 71,3%**, precision 79,2% i recall 65,4%. Aplikacija na Galaxy A54 radi s [oko 9 slika u sekundi](docs/EXPERIMENTS.md#brzina-uživo-na-telefonu), bez interneta.

## Ukratko

| Pitanje | Odgovor |
|---|---|
| Šta sistem radi? | Na slici s kamere nalazi objekte, određuje im klasu i svakom daje ID, po kojem ga prati dok se kreće |
| Da li je konačni model bolji od početnog? | **Da.** Na testu mAP50 raste sa 65,5 na 71,3, a 95% interval razlike je od 2,7 do 8,8 poena ([rezultati](docs/RESULTS.md)) |
| Šta najbolje prepoznaje? | Avione (AP50 95,8), tenkove (86,4), kamuflirane vojnike (85,0) i civilna vozila (84,0, ali na samo 25 objekata) |
| Gdje najviše griješi? | Kod vojnih vozila (AP50 21,1), koja često naziva tenkom, i kod vojnika (48,3) ([analiza grešaka](docs/ERRORS.md)) |
| Radi li uživo na telefonu? | **Da,** oko 9 FPS na 512 px, s praćenjem. INT8 model na ovom telefonu nije brži |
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

### Podaci

Koristimo javni Military Assets Dataset. Trening skup je očišćen s 21.978 na 18.056 slika:

- uklonjene su slike koje su iste ili skoro iste kao u validaciji i testu, da rezultat ne bude nerealno dobar
- uklonjeni su duplikati i slike sa spornim ili praznim oznakama
- slike rijetkih klasa se u svakoj epohi ponavljaju, najviše one s civilnim vozilima

Validacija (2.941 slika) i test (1.396) nisu mijenjani. Svaka izmjena je zapisana ([podaci](docs/DATASET.md)).

### Model i trening

| | |
|---|---|
| **Mreža** | YOLO26s, dotrenirana s težina naučenih na COCO-u |
| **Veličina** | 9,5 miliona parametara, 20,8 GFLOPs |
| **Ulaz** | 640 x 640 u treningu, 512 x 512 na telefonu |
| **Optimizator** | MuSGD, learning rate 0,01 s kosinusnim padom, batch 16 |
| **Augmentacija** | Mosaic, MixUp, okretanje, rotacija, promjena veličine i boje |
| **Trajanje** | 69 epoha, a konačni model je iz epohe 49 (rano zaustavljanje) |

Ponavljanje rijetkih klasa, optimizator i model smo provjerili kratkim poređenjima na validaciji ([eksperimenti](docs/EXPERIMENTS.md)). Mreža je opisana u [arhitekturi](docs/ARCHITECTURE.md).

### Aplikacija

Aplikacija je napisana u Kotlinu. Uzima sliku s kamere (CameraX), pokreće model na grafičkom čipu (LiteRT), uklanja duple boxove i povezuje objekte kroz slike vlastitom implementacijom ByteTracka. Obrada jedne slike traje oko 106 ms. Nema dozvolu za internet, pa slike ne napuštaju telefon ([više](android/README.md)).

## Rezultati

Test je mjeren jednom, po [planu](docs/TEST_PLAN.md) upisanom prije mjerenja.

| Klasa | AP50 | Precision | Recall |
|---|---:|---:|---:|
| military_aircraft | **95,8** | 98,5 | 89,8 |
| military_tank | **86,4** | 79,4 | 88,0 |
| camouflage_soldier | **85,0** | 87,8 | 78,0 |
| civilian_vehicle | **84,0** | 69,4 | 80,0 |
| military_truck | **77,0** | 75,9 | 72,9 |
| military_artillery | **72,7** | 90,2 | 62,0 |
| soldier | **48,3** | 81,4 | 40,2 |
| military_vehicle | **21,1** | 51,0 | 11,9 |
| **Ukupno** | **71,3** | **79,2** | **65,4** |

Klase `weapon` i `military_warship` nemaju oznake u testu, pa ih ovdje nema. Glavna metrika iz plana, stroža mAP50-95, porasla je sa 41,0 na 49,1 ([svi rezultati](docs/RESULTS.md)).

![PR krive po klasi na testu](reports/test/pr_curves.png)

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
| `docs/` | [Završni izvještaj](docs/REPORT.md), [plan](docs/PLAN.md), [arhitektura](docs/ARCHITECTURE.md), [eksperimenti](docs/EXPERIMENTS.md), [plan testa](docs/TEST_PLAN.md), [rezultati](docs/RESULTS.md), [analiza grešaka](docs/ERRORS.md), [otpornost](docs/ROBUSTNESS.md), [podaci](docs/DATASET.md), [literatura](docs/LITERATURE.md), [backlog](docs/BACKLOG.md), [ticketi](docs/TICKETS.md) |
| `data/`, `runs/` | Samo lokalno, nisu u Gitu |

## Licenca

Kod je pod [AGPL-3.0](LICENSE), kao i Ultralytics YOLO na kojem se zasniva. Dataset je pod licencom CC BY 4.0, a autor je naveden u [DATASET.md](docs/DATASET.md).

## Autori

Faris Kasapović, Haris Silajdžić, Adil Tutun i Adnan Dervišević
