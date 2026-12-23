# Eksperimenti

Svi brojevi na ovoj stranici su s **validacije**. Test skup još nije korišten.

## Kratka poređenja (22.12.2026)

YOLO26s, 640 px, batch 16, 3 epohe, seed 42, MacBook Pro M4 Pro (MPS):

| | Baseline | Ponavljanje rijetkih klasa | Ponavljanje + MuSGD |
|---|---:|---:|---:|
| Podaci | očišćen train | očišćen + ponavljanje | očišćen + ponavljanje |
| Optimizer | AdamW, lr 0.000625 | AdamW, lr 0.000625 | MuSGD, lr 0.01 |
| **mAP50-95** | 31,9 | 32,3 | **33,4** |
| **mAP50** | 52,3 | 53,2 | **54,4** |
| Precision | 63,8 | 64,7 | **66,4** |
| Recall | 49,9 | 50,0 | **50,7** |
| Trajanje (min) | 38 | 48 | 39 |

AP po klasi je u [`reports/pilot/comparison.md`](../reports/pilot/comparison.md).

## Šta zaključujemo

- **MuSGD** daje najbolji ukupni rezultat. To je i optimizer koji `auto` bira za dugi trening.
- **Ponavljanje** podiže `civilian_vehicle`, `military_truck` i `weapon`, ali blago spušta `military_artillery`, `camouflage_soldier` i `soldier`.
- **Pouzdanost:** razlike od 0,4 do 1,1 poena dolaze iz jednog treninga po varijanti, pa mogu dijelom biti slučajne.
- **`civilian` i `trench`** imaju AP 0. U validaciji imaju samo 1 i 3 objekta, pa se ne mogu pouzdano ocijeniti.

## Prelazak na 10 klasa

Poslije ovih poređenja izostavljeni su `civilian` i `trench` (razlozi su u [DATASET.md](DATASET.md)). Kada se te dvije nule izuzmu iz prosjeka, isti model s MuSGD ima mAP50 oko 66,5% i mAP50-95 oko 40,8%. **To nije poboljšanje modela**, nego prosjek na 9 umjesto 11 klasa. Rezultati prije i poslije ove odluke zato nisu direktno uporedivi.

Pilot model je iskorišten i za traženje pogrešnih oznaka u trainu (`scripts/audit_labels.py`). Oznake se ne mijenjaju automatski. Kandidati su pregledani prije uklanjanja.

## Parametri glavnog treninga

| Parametar | Vrijednost | Razlog |
|---|---|---|
| Podaci | s ponavljanjem | blago bolji ukupni rezultat |
| Optimizer | MuSGD, lr 0.01, momentum 0.9 | najbolji u poređenju |
| Trajanje | 75 epoha umjesto `time=20` | nakon prekida bi `time` brojao 20 h ispočetka |
| Ostalo | kao u `configs/train.yaml` | nije mijenjano |

Epoha je trajala od 12 do 16 minuta, pa 75 epoha znači približno 16 do 20 sati.

## Rezultat glavnog treninga (23.12.2026)

Trening je sam stao poslije **epohe 69**, jer 20 epoha nije bilo napretka. Konačni model je iz **epohe 49**. Trajao je 17,4 h, uključujući dvije duže epohe (34. i 41.) dok je laptop mirovao. Proces nije prekinut, pa nastavak iz `last.pt` nije bio potreban.

![Tačnost tokom treninga](../reports/training/accuracy.png)

Mjereno skriptom `evaluate.py` na validaciji, s pragom vjerovatnoće **0,453** (najveći prosječni F1 na validaciji):

| mAP50-95 | mAP50 | Precision | Recall |
|---:|---:|---:|---:|
| **50,4** | **74,4** | 81,2 | 67,1 |

| Klasa | AP50-95 | AP50 | Precision | Recall |
|---|---:|---:|---:|---:|
| military_aircraft | 77,2 | 94,4 | 96,3 | 89,2 |
| military_tank | 60,8 | 88,1 | 84,7 | 88,1 |
| military_artillery | 50,4 | 73,1 | 80,6 | 59,8 |
| weapon | 50,2 | 69,1 | 80,6 | 62,3 |
| military_truck | 48,2 | 72,2 | 73,0 | 68,9 |
| soldier | 47,7 | 77,8 | 83,7 | 68,9 |
| camouflage_soldier | 44,6 | 81,9 | 85,8 | 71,0 |
| military_vehicle | 42,9 | 57,4 | 82,3 | 45,3 |
| civilian_vehicle | 31,6 | 56,0 | 63,5 | 50,0 |
| military_warship (poseban skup) | 75,7 | 95,9 | 95,9 | 89,7 |

Prosjek obuhvata 9 klasa, jer validacija nema oznaka brodova. Brodovi su mjereni na posebnom skupu izdvojenom iz traina i ne ulaze u prosjek.

![Tačnost po klasi](../reports/training/ap_per_class.png)

### Šta vidimo

- **Vozila se miješaju s tenkovima.** Od 307 vojnih vozila model je 134 prepoznao tačno, a 100 je nazvao tenkom. Isto se desilo s 20 od 117 artiljerijskih oruđa.
- **Najčešća greška je propušten objekat**, posebno kod oružja (134 od 358) i vojnika (222 od 745).
- **Model bi teško napredovao dužim treningom.** Greška klase na trainu stalno pada, a na validaciji od 30. epohe blago raste. To je znak prenaučenosti.
- **297 detekcija broda na validaciji** računa se kao greška u matrici zabune. Dio tih slika zaista prikazuje brodove bez oznake (pregled praznih slika našao je 31 takvu), pa broj ne pokazuje stvarnu grešku modela.

![Greška tokom treninga](../reports/training/loss.png)

### Ograničenja

- Epoha i prag su birani na validaciji, pa su ovi brojevi vjerovatno blago optimistični. Nezavisna ocjena je test skup.
- `civilian_vehicle` ima samo 42 objekta u validaciji, pa je njegov rezultat nepouzdan.
- Skup brodova potiče iz istog izvora kao train, pa može biti lakši od novih snimaka.
- Trening je urađen jednom, s jednim seedom.

Grafikoni se ponavljaju s `python scripts/report_training.py main`.

## Izvoz za telefon

Probni model je uspješno izvezen u LiteRT (FP32, 36,4 MB). Na 5 validacijskih slika dao je iste klase i vjerovatnoće (na dvije decimale) kao PyTorch model.

Ultralytics 8.4.252 za LiteRT podržava FP32 i INT8 varijante, ali ne i FP16 fajl. Zato T18 poredi FP32 i INT8.

## Test nastavka treninga

Kratki trening od 4 epohe je namjerno prekinut poslije druge i nastavljen iz `last.pt`. Nastavljen je od treće epohe, a raniji zapisi su ostali sačuvani.
