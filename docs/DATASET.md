# Podaci

<!-- Generisano skriptom scripts/report_dataset.py. Ne mijenjati ručno. -->

## Izvor

- **Naziv:** Military Assets Dataset (12 Classes - YOLO8 Format)
- **Autor:** Ryan Madhuwala (RAW)
- **Link:** https://www.kaggle.com/datasets/rawsi18/military-assets-dataset-12-classes-yolo8-format
- **Licenca:** CC BY 4.0 prema rezultatu pretrage. **Treba je potvrditi na Kaggle stranici prije predaje.**

Original se samo čita. Radna kopija je u `data/military` i nije u repozitoriju.

## Kako ponoviti pripremu

```bash
python scripts/prepare_dataset.py --source /putanja/do/military_object_dataset
python scripts/report_dataset.py
```

## Broj slika / objekata po klasi

![Raspodjela klasa](../reports/data/class_distribution.png)

"Rijetka" znači manje od 1000 objekata u očišćenom trainu.

| Klasa | Train | Val | Test | Ponavljanje | Napomena |
|---|---:|---:|---:|---:|---|
| military_tank | 7320 / 13847 | 938 / 1787 | 423 / 818 | 1.0x |  |
| military_aircraft | 4002 / 7335 | 594 / 1063 | 126 / 236 | 1.0x |  |
| soldier | 2363 / 5669 | 420 / 745 | 283 / 560 | 1.0x |  |
| camouflage_soldier | 2111 / 2763 | 385 / 510 | 305 / 388 | 1.0x |  |
| military_warship | 1645 / 1906 | 0 / 0 | 0 / 0 | 1.0x | nema u val, nema u testu |
| military_vehicle | 738 / 1459 | 149 / 307 | 119 / 194 | 1.11x |  |
| military_truck | 547 / 1225 | 84 / 148 | 45 / 95 | 1.29x |  |
| weapon | 531 / 902 | 222 / 358 | 0 / 0 | 1.31x | **rijetka**, nema u testu |
| civilian_vehicle | 199 / 515 | 18 / 42 | 10 / 25 | 2.14x | **rijetka** |
| military_artillery | 255 / 434 | 85 / 117 | 35 / 50 | 1.89x | **rijetka** |
| civilian | 35 / 52 | 1 / 1 | 0 / 0 | 3.0x | **rijetka**, nema u testu |
| trench | 3 / 4 | 1 / 3 | 26 / 37 | 3.0x | **rijetka** |

Veličina objekata, skalirano na 640 x 640 (mali < 32 px, srednji < 96 px):

| Skup | Mali | Srednji | Veliki |
|---|---:|---:|---:|
| train | 13% | 28% | 59% |
| val | 9% | 28% | 63% |
| test | 14% | 31% | 55% |

## Šta je promijenjeno

Train je smanjen s 21978 na 18293 slika. Dodatnih 180 je izdvojeno u dijagnostički skup brodova.

| Razlog uklanjanja iz traina | Slika |
|---|---:|
| identična kopija slike iz val/test | 837 |
| skoro ista slika kao u val/test | 1185 |
| identičan duplikat unutar traina | 1277 |
| prazna oznaka | 204 |
| skoro ista slika kao u skupu brodova | 2 |

| Popravka oznaka u trainu | Slika |
|---|---:|
| poligon pretvoren u box | 5 |
| uklonjen box nulte veličine | 13 |
| box skraćen na ivicu slike | 1 |

Svaka izmjena je u [`changes.csv`](../reports/data/changes.csv).

**Pravila:**

- **Skoro iste slike:** razlika najviše 16 od 256 bita (dHash) i prosječna razlika umanjene slike najviše 10 od 255. Prag je izabran pregledom uzorka parova.
- **Duplikati u trainu:** ostaje kopija s najviše boxova. U 184 grupa kopije su imale različite klase, pa izbor može biti pogrešan.
- **Prazne oznake:** uklonjene su jer su pregledane slike uglavnom sadržavale vidljive, a neoznačene objekte.
- **Ponavljanje:** faktor je `min(3, sqrt(0.05 / udio slika s klasom))`. Koristi se samo ako probni trening pokaže korist na validaciji.

![Ponavljanje rijetkih klasa](../reports/data/rare_class_repetition.png)

## Val i test

Kopirani su bajt po bajt i nisu mijenjani. Problemi su popisani u [`val_test_issues.csv`](../reports/data/val_test_issues.csv).

## Ograničenja

- **Test ima 9 od 12 klasa.** Nedostaju `weapon`, `civilian` i `military_warship`, pa se mAP računa na 9 klasa.
- **`trench` ima 4 objekta u trainu, a 37 u testu.** Ako joj je AP oko 0, mAP50 ne može preći 88,9%. Zato uz zvanični mAP dajemo i dodatni, bez ove klase.
- **`military_warship` nema ni u val ni u testu.** Mjeri se samo na izdvojenom skupu, koji nije dio zvaničnog rezultata.
- **Dio val i test slika ima neoznačene objekte,** pa se ispravne detekcije mogu računati kao greške.
- **Val i test dijele neke iste slike.** To nismo mijenjali, a prag vjerovatnoće biran na val zato nije potpuno nezavisan od testa.
- **Rotirane verzije iste fotografije** ova provjera ne otkriva pouzdano, pa dio curenja može ostati.
