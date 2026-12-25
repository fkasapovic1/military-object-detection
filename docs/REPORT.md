# Završni izvještaj

Detekcija i praćenje vojnih i civilnih objekata u realnom vremenu na Android telefonu.

Faris Kasapović, Haris Silajdžić, Adil Tutun, Adnan Dervišević. Metode i primjena vještačke inteligencije, decembar 2026.

## Sažetak

Dotrenirali smo YOLO26s da na slici prepozna 10 klasa vojnih i civilnih objekata i ugradili ga u Android aplikaciju koja objekte i prati. Na testu, koji je mjeren jednom, konačni model ima mAP50-95 od 49,1%, a početni 41,0%. Razlika je 8,1 poena, s 95% intervalom od 5,7 do 10,2. Aplikacija na Galaxy A54 radi s oko 9 slika u sekundi, bez interneta. Najslabije klase su vojna vozila i vojnici, a najveći problem su podaci: neravnomjerne klase, slična vozila i oznake koje nedostaju.

## 1. Problem i pitanja

Cilj je prepoznati i pratiti objekte uživo, na samom telefonu. Teškoće su kamuflaža, mali objekti, vozila sličnog oblika i malo primjera za neke klase.

Pitanja i pravila odlučivanja upisani su prije mjerenja na testu ([plan](TEST_PLAN.md)):

1. Da li je konačni model bolji od početnog?
2. Da li se rezultat s validacije održava na novim slikama?
3. Koje klase su najslabije i zašto?

Uz njih smo mjerili i da li sistem može raditi uživo na telefonu srednje klase.

## 2. Postojeći radovi

YOLO [1] u jednom prolazu daje sve boxove, pa je pogodan za rad uživo, ali teže nalazi male objekte. YOLO26 [2] ima jednostavniju glavu, pogodnu za izvoz na telefon. Rijetke klase ponavljamo po formuli iz rada LVIS [4], a praćenje je zasnovano na metodi ByteTrack [6]. Rad o vojnim vozilima na snimcima iz zraka [9] nailazi na iste probleme kao mi: slične klase i neravnotežu.

Naš doprinos nije nova mreža, nego cijeli put od podataka do telefona: provjereno čišćenje, mjerenje po klasi i sistem izmjeren na stvarnom uređaju. Brojevi izvora i linkovi su u [pregledu literature](LITERATURE.md).

## 3. Podaci

Koristimo javni Military Assets Dataset (Ryan Madhuwala, CC BY 4.0). Trening skup smo smanjili s 21.978 na 18.056 slika. Najvažniji razlozi:

- 2.022 slike su bile iste ili skoro iste kao slike u validaciji i testu, pa bi rezultat bio nerealno dobar
- 1.143 slike su bile duplikati unutar treninga
- 251 slika je imala različite klase za isti objekat

Klase `civilian` i `trench` su izostavljene, jer imaju premalo primjera. Validaciju i test nismo čistili, nego smo probleme popisali. Provjera 100 uklonjenih parova pokazala je 4 pogrešno uklonjene slike. Svaka izmjena je zapisana ([opis podataka](DATASET.md)).

![Raspodjela klasa](../reports/data/class_distribution.png)

## 4. Metoda

**Model.** YOLO26s ima 9,5 miliona parametara i polazi od težina naučenih na COCO-u. Trening je planiran na 75 epoha sa slikom od 640 px, a stao je poslije 69, jer 20 epoha nije bilo napretka. Konačni model je iz epohe 49 ([arhitektura](ARCHITECTURE.md)).

**Izbor rješenja.** Kratkim poređenjima na validaciji provjerili smo ponavljanje rijetkih klasa, optimizator i arhitekturu. Svaki trening je trajao 3 epohe:

| Poređenje | Lošija varijanta | Bolja varijanta | Razlika mAP50-95 |
|---|---:|---:|---:|
| Ponavljanje rijetkih klasa | bez: 31,9 | s ponavljanjem: 32,3 | 0,4 |
| Optimizator | AdamW: 32,3 | MuSGD: 33,4 | 1,1 |
| Veličina modela | YOLO26n: 30,4 | YOLO26s: 33,4 | 3,0 |
| Arhitektura | YOLOv8s: 26,5 | YOLO26s: 33,4 | 6,9 |

Parametri su birani za YOLO26s, a za YOLOv8s ih nismo posebno podešavali. Zadnja dva poređenja su urađena poslije glavnog treninga, kao provjera izbora ([eksperimenti](EXPERIMENTS.md)). Razlike su računate prije zaokruživanja.

**Telefon.** Model je izvezen u LiteRT i radi na grafičkom čipu. Aplikacija je u Kotlinu, koristi CameraX i vlastitu implementaciju ByteTracka.

**Mjerenje.** Glavna metrika je mAP50-95, jer nagrađuje i tačnu klasu i precizan box. Prag vjerovatnoće je biran na validaciji. Intervali su dobijeni sa 1000 nasumičnih izbora test slika.

## 5. Rezultati

### Test

| | Početni model | Konačni model | Razlika |
|---|---:|---:|---:|
| **mAP50-95** | 41,0 | **49,1** | 8,1 (5,7 do 10,2) |
| **mAP50** | 65,5 | **71,3** | 5,8 (2,7 do 8,8) |
| Precision | 71,0 | **79,2** | 8,2 |
| Recall | 60,7 | **65,4** | 4,7 |

![Razlika modela s intervalima](../reports/test/intervals.png)

1. **Konačni model je bolji od početnog.** Napredak je potvrđen za 6 od 8 klasa. Za `military_vehicle` i `civilian_vehicle` interval obuhvata i nulu.
2. **Rezultat se u prosjeku održao:** 50,4 na validaciji i 49,1 na testu, na istih 8 klasa. Klase `soldier` i `military_vehicle` ipak su na testu mnogo slabije.
3. **Najslabija su vojna vozila** (AP50 21,1). Od 194 tačno su prepoznata 20, a 83 su nazvana tenkom. Od 560 vojnika propuštena su 332.

Početni model je treniran samo 3 epohe, pa razlika pokazuje koliko je donio cijeli postupak, a ne jedna izmjena ([svi rezultati](RESULTS.md)).

### Raniji model

Na validaciji smo konačni model uporedili i s ranijim YOLOv8m (12 klasa, 800 px, 40 epoha, neočišćeni podaci). Izostavili smo slike čije su kopije bile u njegovom treningu. Konačni model ima mAP50-95 od 49,4, a raniji 45,2, iako je raniji skoro tri puta veći. Raniji je bolji samo kod `military_vehicle`. Podaci, veličina slike i trajanje treninga se razlikuju, pa ovo ne dokazuje da je bolja sama arhitektura ([detalji](EXPERIMENTS.md#raniji-yolov8m-25122026)).

### Greške

![Primjeri detekcija](../reports/examples/detections.jpg)

Primjeri su ručno izabrani s validacije i ne pokazuju koliko su greške česte. Na cijeloj validaciji:

- polovina zamjena klasa (99 od 193) je vojno vozilo nazvano tenkom
- mali objekti se propuštaju tri puta češće od velikih (34% prema 11%)
- 13 od 15 ručno pregledanih „lažnih" detekcija su stvarni objekti bez dobre oznake

Detalji su u [analizi grešaka](ERRORS.md).

### Otpornost

![Otpornost na smetnje](../reports/robustness/robustness.png)

Model mnogo bolje podnosi mrak i maglu nego zamućenje i šum. Uz jako zamućenje mAP50-95 pada s 50,3 na 11,8 ([mjerenje](ROBUSTNESS.md)).

### Telefon

| Ulaz (FP32, s praćenjem) | FPS | Obrada (ms) | mAP50-95 na validaciji |
|---:|---:|---:|---:|
| 416 px | 11,1 | 86 | 46,0 |
| **512 px (aplikacija)** | **9,2** | **106** | **47,7** |
| 640 px | 5,9 | 171 | 49,1 |

INT8 model je skoro četiri puta manji, ali je na ovom telefonu sporiji. Praćenje troši samo oko 0,2 ms po slici.

## 6. Ograničenja

- Glavni trening je urađen jednom, s jednim seedom, a kratka poređenja su po jedan trening od 3 epohe. Male razlike mogu biti slučajne.
- Test nema oznake za `weapon` i `military_warship`, pa konačni rezultat važi za 8 klasa.
- Klasa `civilian_vehicle` ima samo 25 objekata u testu.
- Dio slika u validaciji i testu nema potpune oznake.
- Brzina je mjerena na jednom telefonu, u jednoj sceni i kratko. Kvalitet praćenja nismo mjerili na označenom videu.

## 7. Zaključak

1. Duži trening, ponavljanje rijetkih klasa i MuSGD zajedno daju jasno bolji model od početnog. Oba su učena na očišćenim podacima, pa sam doprinos čišćenja nismo mjerili.
2. Detekcija i praćenje mogu raditi na telefonu srednje klase, uz oko 9 slika u sekundi.
3. Dalji napredak najviše zavisi od podataka: model već griješi tamo gdje su klase slične, primjera malo ili oznake nepotpune.

**Sljedeći koraci:** više slika vojnih vozila, artiljerije i udaljenih vojnika, dopunjene oznake, trening sa zamućenim i zašumljenim slikama, ponavljanje treninga s više seedova i mjerenje praćenja na označenom videu.

## 8. Etika

Projekat je isključivo akademski: nema geolociranja, navođenja ni veze s oružjem, a slike ne napuštaju telefon. Model griješi i ne prijavljuje civile, pa izostanak detekcije ne znači da ih nema. Rezultat ne smije biti osnova za odluke o ljudima.

Pri izradi su korišteni AI alati ([tim i način rada](TEAM.md)).
