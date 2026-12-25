# Plan projekta

## Problem

Detekcija 10 klasa vojnih i civilnih objekata na slici s kamere, direktno na telefonu i bez slanja slika na server. Izazovi su kamuflaža, mali objekti, slične klase (tenk i vojno vozilo) i vrlo neravnomjeran broj primjera.

## Ciljevi

| Cilj | Mjera |
|---|---|
| Tačnost | Glavna metrika je mAP50-95, uz mAP50, precision, recall i AP po klasi |
| Ambiciozni cilj | mAP50 > 90%. Prema kratkim poređenjima nije realan s ovim podacima |
| Minimalni cilj | mAP50 od 70% na validaciji (10 klasa, bez `military_warship`, koje nema u val) |
| Očekivani cilj | mAP50 od 73 do 79% na validaciji. To je procjena iz treninga od 3 epohe, a ne garancija |
| Aplikacija | Live kamera, boxovi, klasa, vjerovatnoća i stabilan ID na Galaxy A54 |
| Brzina | Mjeri se na A54. Ako je YOLO26s prespor, prelazimo na YOLO26n |

## Podaci

Koristi se jedan dataset, sa zadržanom podjelom. Koristimo 10 od 12 klasa, jer `civilian` i `trench` imaju premalo primjera. Izvor, čišćenje, brojevi i ograničenja su u [DATASET.md](DATASET.md). Test služi samo za završnu evaluaciju.

## Model

Polazimo od zvaničnih YOLO26s težina. Prema [Ultralytics dokumentaciji](https://docs.ultralytics.com/models/yolo26) (COCO, 640 px):

| Model | mAP50-95 | Parametri | FLOPs |
|---|---:|---:|---:|
| YOLO26n | 40,9 | 2,4 M | 5,5 B |
| YOLO26s | 48,6 | 9,5 M | 20,9 B |

Ultralytics kod i modeli su pod AGPL-3.0 licencom, pa je i ovaj repozitorij pod istom.

## Eksperimenti

| Korak | Šta | Odluka |
|---|---|---|
| 1 | Test brzine na 5% podataka | Koliko epoha staje u 20 h |
| 2 | Kratki baseline, očišćen train bez ponavljanja | Polazna tačka |
| 3 | Isti budžet, s ponavljanjem rijetkih klasa | Zadržati samo ako raste AP rijetkih klasa, a ostale ne padaju |
| 4 | Najviše još jedno poređenje parametara | Bira se na validaciji |
| 5 | Glavni trening, 75 epoha (oko 16-20 h) | Konačni model |
| Dodatno | YOLO26n i YOLOv8s, po 3 epohe, poslije glavnog treninga | Provjera izbora modela |
| 6 | Baseline i konačni model na testu | Jednom, s pragom izabranim na validaciji |

Početni parametri su u [`configs/train.yaml`](../configs/train.yaml).

## Arhitektura

Mreža, funkcija greške i trening su detaljno opisani u [ARCHITECTURE.md](ARCHITECTURE.md).

```mermaid
flowchart LR
  A[Original, samo čitanje] --> B[prepare_dataset.py]
  B --> C[Trening YOLO26s, MPS]
  C --> D[Evaluacija]
  C --> E[LiteRT izvoz FP32 / INT8]
  E --> F[Android: CameraX]
  F --> G[Detekcija]
  G --> H[ByteTrack]
  H --> I[Box, klasa, vjerovatnoća, ID]
```

## Raniji rad

- **Analiza dataseta:** Faris je početkom decembra, prije otvaranja ovog repozitorija, samostalno analizirao dataset. Čišćenje i mjerenja opisana u [DATASET.md](DATASET.md) urađeni su kasnije, skriptama iz repozitorija.
- **Raniji model:** prije ovog projekta je na istom datasetu treniran YOLOv8m u Google Colabu, na neočišćenim podacima. Koristimo ga samo za [poređenje](EXPERIMENTS.md#raniji-yolov8m).

## Redoslijed rada

| Korak | Glavni posao | Paralelno |
|---:|---|---|
| 1 | Podaci i test brzine | Android projekat, literatura |
| 2 | Baseline i probni treninzi | Provjera čišćenja, kamera, skripta za evaluaciju |
| 3 | Glavni trening | Detekcija i praćenje u aplikaciji, literatura |
| 4 | Izvoz i mjerenje gubitka tačnosti | Testiranje aplikacije |
| 5 | Završna evaluacija i grafikoni | Novi model u aplikaciji, analiza grešaka |
| 6 | README i zaključci | Mjerenje na A54, video, poster |

Android build opterećuje Mac. Tokom glavnog treninga gradimo rijetko, a razvoj po mogućnosti ide na drugom računaru.

**Kritični put:** T01 → T02 → T03 → T04 → T05 → T18 → T15 → T20 / T16.

**Manje važni dijelovi, koje po potrebi izostavljamo redom:** T14 (postavke), drugo poređenje parametara, INT8 varijantu u aplikaciji, ByteTrack u korist jednostavnijeg IoU trackera.

## Rizici

| Rizik | Odgovor |
|---|---|
| Premalo epoha u 20 h | Manji train skup ili Kaggle GPU, uz odluku tima |
| Prekid treninga | Nastavak iz `last.pt`, provjeren prije glavnog treninga |
| Model prespor na A54 | YOLO26n ili manja ulazna slika |
| INT8 gubi tačnost | Koristi se FP32 model |
| Neoznačeni objekti u val/test | Analiza grešaka i jasno navedeno ograničenje |

## Etika i ograničenja

- Projekat je isključivo akademski. Nema geolociranja, navođenja ni veze s oružjem.
- Slike se obrađuju na telefonu i ne šalju se nikuda.
- Model griješi, posebno na rijetkim klasama. Civile ne prijavljuje, pa se izostanak detekcije **ne smije** tumačiti kao odsustvo civila.
- Rezultat ne smije biti osnova za odluke o ljudima.

## Kriteriji

| Kriterij | Udio | Šta predajemo | Odgovoran |
|---|---:|---|---|
| Problem, izvori i literatura | 10% | PLAN, pregled literature | Haris |
| Kreativnost | 20% | Detekcija i praćenje na samom telefonu | Adil, Adnan |
| Arhitektura, optimizacija i metrike | 20% | Eksperimenti, konačni model, FP32/INT8 | Faris, Adnan |
| Kvalitet podataka | 10% | DATASET, skripta, zapis izmjena, ručna provjera | Faris, Haris |
| Čist kod i GitHub | 15% | Repo, testovi, PR-ovi, README | svi, vodi Faris |
| Grafikoni | 10% | Podaci, trening, AP po klasi, brzina | Adnan |
| Poster | 5% | PDF poster | Haris |
| Zaključci i budući koraci | 10% | Analiza grešaka i završni dio README-a | Haris, Faris |
