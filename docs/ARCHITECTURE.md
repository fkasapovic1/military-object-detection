# Arhitektura

Koristimo gotovu arhitekturu **YOLO26s** iz biblioteke Ultralytics 8.4.252. Nismo pravili novu mrežu. Naš rad su priprema podataka, dotreniranje, izbor izlazne grane, izvoz i cijeli sistem na telefonu. Brojevi na ovoj stranici su pročitani iz našeg modela `best.pt`.

## Cijeli sistem

```mermaid
flowchart LR
  A[Dataset] --> B[Čišćenje i ponavljanje<br>rijetkih klasa]
  B --> C[Dotreniranje YOLO26s<br>640 px]
  C --> D[Evaluacija]
  C --> E[Izvoz u LiteRT<br>FP32, 512 px]
  E --> F[Android aplikacija]
```

## Zašto YOLO26s

- **Jedan prolaz kroz mrežu** daje sve boxove i klase, pa je pogodan za rad uživo.
- **Varijanta `s`** je kompromis. Prema [zvaničnim podacima](https://docs.ultralytics.com/models/yolo26) na COCO-u ima 48,6 mAP50-95, a manja `n` 40,9. Na našim podacima, u kratkom treningu od 3 epohe, `s` je bolji za 3,0 poena ([poređenje](EXPERIMENTS.md#veličina-i-arhitektura-modela-24-i-25122026)).
- **Izvoz za telefon** je podržan, a glava bez DFL-a je jednostavnija ([literatura](LITERATURE.md), izvor 2).

## Mreža

```mermaid
flowchart TB
  I["Slika 640 x 640 x 3"] --> B1["Backbone<br>slojevi 0-10"]
  B1 -->|"P3: 80 x 80 x 256"| N["Neck<br>slojevi 11-22"]
  B1 -->|"P4: 40 x 40 x 256"| N
  B1 -->|"P5: 20 x 20 x 512"| N
  N -->|"80 x 80 x 128, mali objekti"| H["Glava<br>sloj 23"]
  N -->|"40 x 40 x 256, srednji"| H
  N -->|"20 x 20 x 512, veliki"| H
  H --> O["8400 kandidata:<br>4 broja za box i 10 klasa"]
```

| Dio | Uloga | Parametri |
|---|---|---:|
| Backbone | Iz slike izdvaja osobine, od ivica do dijelova objekata | 5.441.984 |
| Neck | Spaja sitne detalje i širi kontekst, u oba smjera | 3.574.016 |
| Glava | Na tri veličine mape predviđa box i klasu | 939.604 |
| **Ukupno u treningu** | 22,8 GFLOPs | **9.955.604** |
| **Ukupno u upotrebi** | jedna izlazna grana, spojeni slojevi, 20,8 GFLOPs | **9.469.050** |

Glavni blokovi:

| Blok | Šta radi |
|---|---|
| `Conv` | Konvolucija, normalizacija i aktivacija. S korakom 2 prepolovi sliku |
| `C3k2` | Dio kanala prolazi kroz dodatne konvolucije, a zatim se sve spaja. Zadnji takav blok u necku ima i pažnju |
| `SPPF` | Tri uzastopna max poolinga 5 x 5, pa mreža vidi širi dio slike |
| `C2PSA` | Mehanizam pažnje koji povezuje udaljene dijelove slike |

Mapa od 80 x 80 ima jedno polje na svakih 8 piksela. Objekat manji od toga staje u jedno polje, što je jedan od razloga zašto se mali objekti teže nalaze. Na validaciji je propušteno 34% malih i 11% velikih ([analiza grešaka](ERRORS.md)).

## Dvije izlazne grane

YOLO26 trenira dvije grane iste građe, svaku s 469.802 parametra:

- **One-to-many** daje više boxova po objektu. Višak uklanja NMS.
- **One-to-one** daje jedan box po objektu, pa NMS nije potreban.

Uporedili smo ih na validaciji s istim težinama, **bez dodatnog treninga** (`python scripts/compare_heads.py main`):

| Grana | mAP50-95 | mAP50 | Precision | Recall | Prag |
|---|---:|---:|---:|---:|---:|
| **One-to-many + NMS (koristimo)** | **50,4** | **74,4** | **81,2** | 67,1 | 0,453 |
| One-to-one, bez NMS-a | 49,5 | 73,4 | 77,3 | **68,3** | 0,329 |

Zadržali smo **one-to-many**, jer ima 0,9 poena veći mAP50-95, a nijedna klasa nije primjetno bolja s drugom granom (`camouflage_soldier` je izjednačen). Najveće razlike su kod `military_truck` i `civilian_vehicle` (po 2,5 poena). Cijena je NMS, koji u aplikaciji radi naš `YoloDecoder.kt`. Brzinu druge grane na telefonu nismo mjerili.

## Kako mreža uči

**Polazna tačka.** Preuzeto je 696 od 708 grupa težina naučenih na COCO-u. Ostalih 12 zavisi od broja klasa i učeno je od početka. Nijedan sloj nije zamrznut.

**Dodjela oznaka.** Za svaki objekat se biraju polja koja ga najbolje pogađaju i po klasi i po položaju: do 10 u prvoj grani, a jedno u drugoj. Pri izboru se stranice manje od 16 px računaju kao 16 px, da mali objekti ne ostanu bez polja.

**Funkcija greške** ima tri dijela:

| Dio | Mjeri | Težina |
|---|---|---:|
| CIoU | Preklapanje, udaljenost i oblik boxa | 7,5 |
| BCE | Tačnost klase | 0,5 |
| L1 | Udaljenost ivica boxa | 1,5 |

Na početku prva grana nosi 80% ukupne greške, a planirano je da do kraja 75 epoha padne na 10%.

**Optimizacija:**

| Parametar | Vrijednost |
|---|---|
| Optimizator | MuSGD (spoj metoda Muon i SGD), momentum 0,9 |
| Learning rate | 0,01, kosinusno opada prema 0,0001 |
| Zagrijavanje | 3 epohe |
| Batch | 16, a težine se mijenjaju nakon 64 slike |
| Weight decay | 0,0005 |
| Rano zaustavljanje | 20 epoha bez napretka |
| Seed | 42 |

**Augmentacija** (samo na trainu):

| Metoda | Vrijednost | Svrha |
|---|---|---|
| Mosaic | uvijek, osim u zadnjih 10 planiranih epoha | Četiri slike u jednoj, više malih objekata |
| MixUp | 10% | Preklapanje dvije slike |
| Horizontalno okretanje | 50% | Objekat okrenut na drugu stranu |
| Rotacija, pomak, veličina | ±5°, ±10%, ±50% | Različit položaj i udaljenost |
| Boja (H, S, V) | 0,015 / 0,7 / 0,4 | Različito svjetlo |

Vertikalno okretanje je isključeno, jer se vozila i vojnici rijetko vide naopako. Trening je stao u epohi 69, a zadnjih 10 planiranih epoha počinje od 66. Konačni model je iz epohe 49, pa je cijeli učen s mosaicom.

## Na telefonu

```mermaid
flowchart LR
  A[Kamera<br>CameraX] --> B[Uklapanje u<br>512 x 512]
  B --> C[YOLO26s<br>LiteRT, GPU]
  C --> D[5376 kandidata<br>prag 0,1 i NMS 0,6]
  D --> E[ByteTrack<br>ID objekta]
  E --> F[Prikaz]
```

- **Ulaz 512 px** umjesto 640 px daje oko 9 umjesto 6 FPS, a gubi 1,4 poena mAP50-95 ([mjerenja](EXPERIMENTS.md#brzina-uživo-na-telefonu)).
- **Prag od 0,1 je nizak namjerno**, jer ByteTrack slabe detekcije koristi samo da nastavi već poznat objekat.
- **ByteTrack** je naša implementacija u Kotlinu ([opis](../android/README.md#praćenje)).

## Šta smo isprobali, a šta nismo

| Odluka | Provjereno | Rezultat |
|---|---|---|
| Ponavljanje rijetkih klasa | Kratko poređenje, 3 epohe | +0,4 mAP50-95 |
| MuSGD umjesto AdamW | Kratko poređenje, 3 epohe | +1,1 |
| YOLO26s umjesto YOLO26n | Kratko poređenje, 3 epohe | +3,0 |
| YOLO26s umjesto YOLOv8s | Kratko poređenje, 3 epohe | +6,9 |
| Izlazna grana | Cijela validacija | One-to-many bolja za 0,9 |
| Veličina ulaza na telefonu | 640, 512 i 416 px | 512 px |
| Format modela | FP32 i INT8 | FP32, INT8 je sporiji i manje tačan |
| Granica za NMS | 0,7 / 0,6 / 0,5 | 0,6 |

Detalji su u [EXPERIMENTS.md](EXPERIMENTS.md).

**Ograničenja:** YOLO26n i YOLOv8s su trenirani samo 3 epohe, bez posebnog podešavanja parametara, a druge arhitekture nismo trenirali. Glavni trening je urađen jednom, s jednim seedom. Zato ne tvrdimo da je YOLO26s najbolji mogući izbor, nego da je dobar kompromis za ovaj telefon i rok.
