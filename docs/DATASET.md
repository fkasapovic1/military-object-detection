# Podaci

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

Koristimo 10 od 12 klasa. `civilian` i `trench` imaju premalo primjera i za učenje i za pouzdano mjerenje:

| Klasa | Train objekata | Val | Test |
|---|---:|---:|---:|
| civilian | 52 | 1 | 0 |
| trench | 4 | 3 | 37 |

Odluka je donesena nakon kratkih poređenja, u kojima su obje klase imale AP 0 na validaciji. Brojevi su iz izvornih oznaka. Slike s drugim objektima ostaju, pa model i dalje vidi civile, ali ih ne prijavljuje.

## Broj slika / objekata po klasi

![Raspodjela klasa](../reports/data/class_distribution.png)

"Rijetka" znači manje od 1000 objekata u očišćenom trainu.

| Klasa | Train | Val | Test | Ponavljanje | Napomena |
|---|---:|---:|---:|---:|---|
| military_tank | 7146 / 13228 | 938 / 1787 | 423 / 818 | 1.0x |  |
| military_aircraft | 3991 / 7321 | 594 / 1063 | 126 / 236 | 1.0x |  |
| soldier | 2314 / 5341 | 420 / 745 | 283 / 560 | 1.0x |  |
| camouflage_soldier | 2111 / 2763 | 385 / 510 | 305 / 388 | 1.0x |  |
| military_warship | 1635 / 1887 | 0 / 0 | 0 / 0 | 1.0x | nema u val, nema u testu |
| military_vehicle | 675 / 1252 | 149 / 307 | 119 / 194 | 1.16x |  |
| military_truck | 543 / 1218 | 84 / 148 | 45 / 95 | 1.29x |  |
| weapon | 529 / 881 | 222 / 358 | 0 / 0 | 1.31x | **rijetka**, nema u testu |
| civilian_vehicle | 192 / 498 | 18 / 42 | 10 / 25 | 2.17x | **rijetka** |
| military_artillery | 255 / 434 | 85 / 117 | 35 / 50 | 1.88x | **rijetka** |

Veličina objekata, skalirano na 640 x 640 (mali < 32 px, srednji < 96 px):

| Skup | Mali | Srednji | Veliki |
|---|---:|---:|---:|
| train | 13% | 27% | 60% |
| val | 9% | 28% | 63% |
| test | 14% | 31% | 54% |

## Šta je promijenjeno

Train je smanjen s 21978 na 18056 slika. Dodatnih 180 je izdvojeno u dijagnostički skup brodova.

| Razlog uklanjanja iz traina | Slika |
|---|---:|
| identična kopija slike iz val/test | 837 |
| neoznačen objekat, potvrđeno pregledom slike | 117 |
| skoro ista slika kao u val/test | 1185 |
| identičan duplikat unutar traina | 1143 |
| iste slike, a isti objekat ima različite klase | 251 |
| prazna oznaka | 204 |
| samo objekti izostavljenih klasa | 1 |
| skoro ista slika kao u skupu brodova | 4 |

| Popravka oznaka u trainu | Slika |
|---|---:|
| uklonjen box izostavljene klase | 37 |
| poligon pretvoren u box | 5 |
| uklonjen box nulte veličine | 13 |
| box skraćen na ivicu slike | 1 |

Svaka izmjena je u [`changes.csv`](../reports/data/changes.csv).

**Pravila:**

- **Skoro iste slike:** razlika najviše 16 od 256 bita (dHash) i prosječna razlika umanjene slike najviše 10 od 255. Prag je izabran pregledom uzorka parova.
- **Provjera praga:** od 100 nasumičnih uklonjenih parova 96 prikazuje isti prizor, a 4 ne (4%, 95% interval od 1,6 do 9,8%). Parove je pregledao Haris Silajdžić uz pomoć AI alata, a popis je u [`pair_review.csv`](../reports/data/pair_review.csv). Sve četiri greške su noževi i mačevi na bijeloj pozadini. Dodatni pregled uklonjenih slika s bijelom pozadinom našao je ukupno 12 takvih slika klase `weapon`, naspram 529 zadržanih. Prag zato ostaje, a glavni trening nije ponavljan.
- **Duplikati u trainu:** ostaje kopija s najviše boxova. U 66 grupa ostalim kopijama su nedostajali neki boxovi.
- **Sukob oznaka:** u 123 grupa isti objekat je imao različite klase (uglavnom tenk i vojno vozilo), pa su uklonjene sve kopije.
- **Prazne oznake:** uklonjene su jer su pregledane slike uglavnom sadržavale vidljive, a neoznačene objekte.
- **Neoznačeni objekti:** probni model je predložio 132 train slike (`scripts/audit_labels.py`, vjerovatnoća od 0,7). Slike su pregledane jedna po jedna uz pomoć AI alata, pod nadzorom Harisa Silajdžića, a odluke su u [`label_review.csv`](../reports/data/label_review.csv). Pregled ne otkriva sve propuste, a kandidate je birao model, pa uzorak nije slučajan.
- **Ponavljanje:** faktor je `min(3, sqrt(0.05 / udio slika s klasom))`. U kratkom poređenju je ukupni rezultat na validaciji bio malo bolji s ponavljanjem.

![Ponavljanje rijetkih klasa](../reports/data/rare_class_repetition.png)

## Val i test

Slike su kopirane bajt po bajt. U oznakama su samo izostavljene dvije klase i promijenjeni brojevi klasa. Ostali problemi nisu popravljani, nego su popisani u [`val_test_issues.csv`](../reports/data/val_test_issues.csv).

## Ograničenja

- **Test ima 8 od 10 klasa.** Nedostaju `weapon` i `military_warship`, pa se mAP računa na 8 klasa.
- **Rovovi i civili se ne prijavljuju.** Izostanak detekcije ne znači da ih na slici nema. Rezultat na 10 klasa nije uporediv s rezultatom na svih 12.
- **`military_warship` nema oznaka ni u val ni u testu.** Mjeri se samo na izdvojenom skupu od 180 slika, koji nije dio zvaničnog rezultata.
- **Dio slika nema nijednu oznaku:** 273 od 2941 val slika (9,3%) i 137 od 1396 test slika (9,8%). Od 36 nasumično izabranih takvih val slika 31 prikazuje brod, 1 kamuflirane vojnike, a za 4 nije jasno ima li objekta ([`empty_val_review.csv`](../reports/data/empty_val_review.csv), pregled Harisa Silajdžića uz pomoć AI alata). Brodovi dakle postoje u val, ali nisu označeni. Klasa bez oznaka ne ulazi u mAP, ali se tačno pronađen brod u matrici konfuzije vidi kao greška.
- **Klase su neravnomjerne.** `military_tank` čini 38,0% objekata u trainu i ima ih 30 puta više nego `military_artillery`.
- **Neke klase imaju malo test slika:** `military_truck` 45, `civilian_vehicle` 10, `military_artillery` 35. Njihov AP zato može znatno varirati zbog samo nekoliko slika.
- **Val i test dijele 56 istih slika** (4,0% testa). To nismo mijenjali, a prag vjerovatnoće biran na val zato nije potpuno nezavisan od testa.
- **Rotirane verzije iste fotografije** ova provjera ne otkriva pouzdano, pa dio curenja može ostati.
