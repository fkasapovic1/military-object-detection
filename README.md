# Military Object Detection

Detekcija i praćenje 10 klasa vojnih i civilnih objekata u realnom vremenu, s Android aplikacijom koja radi na samom telefonu. Projekat iz predmeta *Metode i primjena vještačke inteligencije*.

> Isključivo akademski projekat. Nije namijenjen za geolociranje, navođenje ni operativnu upotrebu.

**Status:** konačni model na testu ima **mAP50 71,3%** i **mAP50-95 49,1%** ([rezultati](docs/RESULTS.md)). Aplikacija na Galaxy A54 radi na [oko 9 FPS](docs/EXPERIMENTS.md#brzina-uživo-na-telefonu).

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
```

## Struktura

| Putanja | Sadržaj |
|---|---|
| `scripts/` | Priprema podataka, treniranje, evaluacija i izvještaji |
| `android/` | [Android aplikacija](android/README.md) |
| `configs/` | Parametri treniranja |
| `tests/` | Testovi |
| `reports/` | Grafikoni i zapisi izmjena |
| `docs/` | [Plan](docs/PLAN.md), [arhitektura](docs/ARCHITECTURE.md), [eksperimenti](docs/EXPERIMENTS.md), [plan testa](docs/TEST_PLAN.md), [rezultati](docs/RESULTS.md), [analiza grešaka](docs/ERRORS.md), [podaci](docs/DATASET.md), [literatura](docs/LITERATURE.md), [backlog](docs/BACKLOG.md), [ticketi](docs/TICKETS.md), [tim](docs/TEAM.md) |
| `data/`, `runs/` | Samo lokalno, nisu u Gitu |

## Licenca

Kod je pod [AGPL-3.0](LICENSE), kao i Ultralytics YOLO na kojem se zasniva. Dataset je pod licencom CC BY 4.0, a autor je naveden u [DATASET.md](docs/DATASET.md).
