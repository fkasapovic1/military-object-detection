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

## Izvoz za telefon

Probni model je uspješno izvezen u LiteRT (FP32, 36,4 MB). Na 5 validacijskih slika dao je iste klase i vjerovatnoće (na dvije decimale) kao PyTorch model.

Ultralytics 8.4.252 za LiteRT podržava FP32 i INT8 varijante, ali ne i FP16 fajl. Zato T18 poredi FP32 i INT8.

## Test nastavka treninga

Kratki trening od 4 epohe je namjerno prekinut poslije druge i nastavljen iz `last.pt`. Nastavljen je od treće epohe, a raniji zapisi su ostali sačuvani.
