# Eksperimenti

Svi brojevi na ovoj stranici su s **validacije**. Završni rezultati na testu su u [RESULTS.md](RESULTS.md).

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

## Veličina i arhitektura modela (24. i 25.12.2026)

Nakon glavnog treninga smo provjerili dva druga modela: manji YOLO26n i stariju arhitekturu YOLOv8s. Trenirani su 3 epohe na istim podacima i s istim parametrima kao kratki YOLO26s s MuSGD-om, pa se razlikuje samo model:

| | YOLO26s | YOLO26n | YOLOv8s |
|---|---:|---:|---:|
| **mAP50-95** | **33,4** | 30,4 | 26,5 |
| **mAP50** | **54,4** | 50,6 | 45,7 |
| Precision | **66,4** | 55,2 | 57,4 |
| Recall | **50,7** | 47,1 | 45,6 |
| Parametri (12 klasa) | 9,5 M | 2,4 M | 11,1 M |
| Trajanje (min) | 39 | 22 | 34 |

- **YOLO26s je bolji od YOLO26n za 3,0 poena** mAP50-95. Najveća razlika je kod `weapon` (7,0), `military_vehicle` (6,9) i `military_aircraft` (6,4), a kod klase `soldier` su skoro izjednačeni.
- **YOLO26s je bolji od YOLOv8s za 6,9 poena**, i to na svim klasama koje imaju AP veći od nule, iako ima manje parametara.
- **YOLO26n je četiri puta manji** i na telefonu brži: u [prvoj probi](../android/README.md#prva-proba-na-galaxy-a54) na 640 px imao je oko 14 FPS, a YOLO26s 6-7.
- **Ostajemo na YOLO26s**, jer nam je tačnost važnija, a s ulazom od 512 px radi na oko 9 FPS.

**Ograničenja:** ovo je po jedan kratak trening za svaki model, pa poslije punog treninga razlika može biti drugačija. Optimizator MuSGD je izabran na modelu YOLO26s, a parametre za YOLOv8s nismo posebno podešavali, što može ići na štetu tog modela. AP po klasi je u [`comparison.md`](../reports/pilot/model_size/comparison.md).

## Raniji YOLOv8m (25.12.2026)

Konačni model smo uporedili i s ranijim YOLOv8m: 12 klasa, 800 px, 40 epoha, treniran u Google Colabu na originalnim, neočišćenim podacima. U tim podacima su bile i kopije validacijskih slika, pa smo iz mjerenja izostavili 878 slika čije su kopije nađene u trainu. Ostale su 2063 slike i 9 klasa koje imaju oznake:

| | YOLOv8m (raniji) | YOLO26s (konačni) |
|---|---:|---:|
| **mAP50-95** | 45,2 | **49,4** |
| **mAP50** | 69,2 | **73,0** |
| Precision | 71,6 | **80,0** |
| Recall | 62,1 | **64,8** |
| Parametri | 25,8 M | 9,5 M |
| Ulaz | 800 px | 640 px |

- **Konačni model je bolji za 4,2 poena** mAP50-95 i u 8 od 9 klasa. Najviše kod `military_artillery` (37,3 → 50,6), `civilian_vehicle` (24,4 → 32,4) i `soldier` (42,7 → 50,2).
- **Raniji model je bolji kod `military_vehicle`:** 51,8 prema 48,3.
- **Ovo nije poređenje samih arhitektura**, jer se razlikuju i podaci, veličina slike i trajanje treninga. Interval razlike nije računat.
- Test nije korišten. Mjerenje se ponavlja s `python scripts/compare_earlier.py /putanja/do/best.pt`.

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

Detaljan pregled pojedinačnih grešaka je u [ERRORS.md](ERRORS.md).

### Izlazna grana

YOLO26 ima granu s NMS-om i granu bez njega. S istim težinama na validaciji, grana s NMS-om ima mAP50-95 50,4, a druga 49,5, pa koristimo prvu. Tabela i objašnjenje su u [ARCHITECTURE.md](ARCHITECTURE.md#dvije-izlazne-grane).

### Ograničenja

- Epoha i prag su birani na validaciji, pa su ovi brojevi vjerovatno blago optimistični. Nezavisna ocjena je test skup.
- `civilian_vehicle` ima samo 42 objekta u validaciji, pa je njegov rezultat nepouzdan.
- Skup brodova potiče iz istog izvora kao train, pa može biti lakši od novih snimaka.
- Trening je urađen jednom, s jednim seedom.

Grafikoni se ponavljaju s `python scripts/report_training.py main`.

## Izvoz za telefon

Konačni model je izvezen u LiteRT u dvije varijante, FP32 i INT8, i s tri veličine ulazne slike. Mjereno je na cijeloj validaciji (2.941 slika) skriptom `compare_exports.py`:

| Ulaz | Model | Veličina (MB) | mAP50-95 | mAP50 | Precision | Recall | Razlika mAP50-95 |
|---:|---|---:|---:|---:|---:|---:|---:|
| 640 | PyTorch | 20,3 | 49,1 | 73,3 | 80,0 | 66,2 | - |
| 640 | LiteRT FP32 | 38,2 | 49,1 | 73,3 | 80,0 | 66,2 | 0,0 |
| 640 | LiteRT INT8 | 10,3 | 48,5 | 73,3 | 81,3 | 65,4 | −0,6 |
| 512 | PyTorch | 20,3 | 47,7 | 71,8 | 79,6 | 64,5 | - |
| 512 | LiteRT FP32 | 38,2 | 47,7 | 71,8 | 79,6 | 64,5 | 0,0 |
| 512 | LiteRT INT8 | 10,2 | 47,2 | 71,5 | 77,8 | 65,3 | −0,6 |
| 416 | PyTorch | 20,3 | 46,0 | 69,9 | 80,9 | 62,4 | - |
| 416 | LiteRT FP32 | 38,1 | 46,0 | 69,9 | 80,9 | 62,4 | 0,0 |
| 416 | LiteRT INT8 | 10,2 | 45,6 | 69,6 | 80,5 | 61,8 | −0,5 |

"Razlika" je u procentnim poenima u odnosu na PyTorch s istim ulazom, računato prije zaokruživanja.

- **FP32 ne gubi tačnost** ni na jednoj veličini ulaza.
- **INT8 gubi oko 0,6 poena** mAP50-95, a fajl je skoro četiri puta manji. Na 640 px najviše gubi `military_artillery` (2,2 poena).
- **Manji ulaz košta više nego INT8.** Od 640 na 416 px mAP50-95 pada za 3,1 poena, a najviše gube `military_aircraft` (6,0), `military_vehicle` (4,9) i `military_truck` (4,8).
- **Ovdje je mjerena samo tačnost.** Varijanta za aplikaciju je izabrana nakon [mjerenja brzine](#brzina-uživo-na-telefonu).

INT8 je kalibrisan na 300 nasumičnih slika iz traina (seed 42). Validacija i test nisu korišteni za kalibraciju. Izlazni dio modela ostaje u FP32, što je podrazumijevano ponašanje Ultralyticsa.

**Zašto je PyTorch ovdje 49,1, a gore 50,4?** Ovdje se slika dopunjava do kvadrata, kao u aplikaciji, a `evaluate.py` koristi pravougaone slike. Za telefon je mjerodavan broj 49,1.

PyTorch fajl je manji od FP32 fajla jer težine čuva u 16 bita. Ultralytics 8.4.252 ne izvozi FP16 za LiteRT, pa se porede FP32 i INT8.

## Model u aplikaciji

### Uklanjanje duplih boxova

Na slikama s malim vojnicima model ponekad daje dva boxa za istog vojnika, što smeta praćenju. Zato je na validaciji (512 px, prag 0,25) provjereno pri kojem preklapanju (IoU) se slabiji box briše:

| Granica IoU | mAP50-95 | mAP50 | Precision | Recall |
|---:|---:|---:|---:|---:|
| 0,7 | 47,7 | 71,8 | 70,5 | 69,2 |
| **0,6** | **47,7** | **72,2** | **71,9** | **69,2** |
| 0,5 | 47,4 | 72,1 | 72,4 | 69,2 |

Aplikacija koristi 0,6. Tabele iznad u ovom dokumentu mjerene su s podrazumijevanih 0,7.

### Poređenje telefona i Pythona

Isti LiteRT modeli pokrenuti su u aplikaciji na Galaxy A54 (GPU) i u Pythonu (CPU), na 10 slika iz validacije sa svih 9 označenih klasa. Porede se detekcije s vjerovatnoćom od najmanje 25%, a isti objekat znači ista klasa i IoU od najmanje 0,5:

| Model | Isti objekti | Samo Python | Samo telefon | Prosječni IoU | Najveća razlika vjerovatnoće | Obrada, medijan (ms) |
|---|---:|---:|---:|---:|---:|---:|
| 640 FP32 | 41 | 0 | 0 | 0,976 | 0,026 | 115 |
| 640 INT8 | 38 | 0 | 1 | 0,942 | 0,091 | 130 |
| **512 FP32** | **32** | **0** | **0** | **0,982** | **0,040** | **73** |
| 512 INT8 | 37 | 1 | 1 | 0,924 | 0,224 | 75 |
| 416 FP32 | 28 | 0 | 0 | 0,982 | 0,011 | 61 |
| 416 INT8 | 26 | 0 | 0 | 0,958 | 0,124 | 66 |

- **Sve tri FP32 varijante nalaze iste objekte** kao Python. Male razlike boxova dolaze od drugačijeg smanjivanja slike i računanja na GPU-u.
- **INT8 na ovom telefonu nije brži**, a više odstupa.
- **Izabran je FP32 na 512 px:** oko 40 ms brži od 640 px, uz 1,4 poena manji mAP50-95. Izbor je potvrđen [mjerenjem uživo](#brzina-uživo-na-telefonu).

Vremena su iz debug verzije na 40 obrada po modelu i ne uključuju kameru. Broj objekata nije mjera tačnosti, nego samo slaganja.

### Brzina uživo na telefonu

Mjereno 23.12.2026. na Galaxy A54 (SM-A546B, Android 14), GPU, release verzija aplikacije. Telefon je stajao mirno, priključen na punjač (20% baterije), a kamera je gledala istu sliku s četiri vojnika na ekranu laptopa. Svaka varijanta je mjerena tri puta po 8 sekundi, nakon 3 sekunde zagrijavanja, a redoslijed se mijenjao.

| Ulaz | Model | Praćenje | FPS | FPS po mjerenjima | Obrada, medijan (ms) | Obrada, p95 (ms) |
|---:|---|---|---:|---|---:|---:|
| 416 | FP32 | da | 11,1 | 11,9 / 11,1 / 11,1 | 86,2 | 90,5 |
| 512 | FP32 | ne | 9,6 | 11,0 / 9,3 / 9,6 | 104,6 | 109,8 |
| **512** | **FP32** | **da** | **9,2** | 10,1 / 9,2 / 9,1 | 105,8 | 112,0 |
| 512 | INT8 | ne | 7,6 | 7,6 / 9,0 / 7,5 | 132,4 | 138,6 |
| 512 | INT8 | da | 7,2 | 8,7 / 7,2 / 7,2 | 133,6 | 137,9 |
| 640 | FP32 | da | 5,9 | 5,9 / 5,9 / 6,7 | 171,1 | 177,6 |

FPS i vremena su medijan tri mjerenja. Obrada obuhvata pripremu slike, model i praćenje, bez snimanja i prikaza. p95 znači da je 95% slika obrađeno za to vrijeme ili brže.

![Brzina uživo](../reports/android/speed.png)

- **Aplikacija ostaje na 512 px FP32**, s oko 9 FPS i praćenjem. Ulaz 640 px daje 1,4 poena veći mAP50-95, ali samo 5,9 FPS. Ulaz 416 px dodaje oko 2 FPS, a gubi 1,7 poena.
- **INT8 je na GPU-u ovog telefona sporiji** od FP32 (oko 134 prema 106 ms). Prednost mu je samo manji fajl.
- **Praćenje skoro ništa ne košta:** oko 0,2 ms po slici. Razlika u FPS-u sa i bez praćenja je manja od razlike između mjerenja.
- **Toplota usporava telefon.** Baterija se zagrijala s 32,6 na 33,8 °C, a Android je prijavio blago do umjereno zagrijavanje. 512 FP32 s praćenjem je pao s 10,1 na 9,1 FPS.

**Ograničenja:** jedan telefon, jedna scena i kratka mjerenja, pa dugotrajan rad nije provjeren. Vremena su veća nego u poređenju s Pythonom iznad jer ovdje istovremeno rade kamera i prikaz. Broj nađenih objekata u ovoj sceni nije mjera tačnosti.

## Test nastavka treninga

Kratki trening od 4 epohe je namjerno prekinut poslije druge i nastavljen iz `last.pt`. Nastavljen je od treće epohe, a raniji zapisi su ostali sačuvani.
