# Android aplikacija

Kotlin i CameraX, od Androida 8.0 (API 26). Ciljni telefon je Galaxy A54.

**Status:** kamera, detekcija, boxovi i praćenje objekata su implementirani i aplikacija se gradi. Radi na Galaxy A54 (Android 14).

## Model

Model nije u repozitoriju. Skripta ga izvozi u LiteRT i kopira u aplikaciju zajedno s nazivima klasa:

```bash
python scripts/export_android.py yolo26n.pt                  # gotov COCO model, za probu aplikacije
python scripts/export_android.py runs/main/weights/best.pt --imgsz 512          # naš model, kao u aplikaciji
python scripts/export_android.py runs/main/weights/best.pt --imgsz 512 --int8   # manji INT8 model
```

Izvoz traži dodatne pakete, najbolje u posebnom okruženju: `pip install -r requirements-export.txt`. Aplikacija sama čita veličinu ulaza iz modela. Poređenje tačnosti varijanti je u [EXPERIMENTS.md](../docs/EXPERIMENTS.md#izvoz-za-telefon).

## Pokretanje

Otvorite folder `android/` u Android Studiju, ili iz terminala (JDK 17 i Android SDK 36):

```bash
./gradlew testDebugUnitTest assembleDebug
adb install app/build/outputs/apk/debug/app-debug.apk
```

## Kod

| Fajl | Uloga |
|---|---|
| `MainActivity.kt` | Dozvola za kameru, poruke i prikaz podataka |
| `CameraStream.kt` | Prikaz kamere i slanje najnovije slike na obradu |
| `ObjectDetector.kt` | Priprema slike i pokretanje modela na GPU-u ili CPU-u |
| `YoloDecoder.kt` | Pretvaranje izlaza modela u detekcije i uklanjanje duplih boxova |
| `Letterbox.kt` | Uklapanje slike u kvadratni ulaz i preračunavanje koordinata |
| `ByteTracker.kt` | Povezivanje detekcija kroz slike i dodjela ID-a |
| `MotionFilter.kt` | Kalmanov filter koji predviđa sljedeći položaj boxa |
| `Assignment.kt` | Najbolje uparivanje objekata i detekcija (mađarski algoritam) |
| `OverlayView.kt` | Crtanje boxova, ID-a, klase i vjerovatnoće |
| `FrameRate.kt` | Broj slika u sekundi |
| `SpeedProbe.kt` | Izbor modela i vremena obrade za test brzine |

Aplikacija nema dozvolu za internet, pa slike ne napuštaju telefon.

## Prva proba na Galaxy A54

Proba od 23.12.2026, ulaz 640 x 640, FP32 model, debug verzija aplikacije. Telefon je bio na punjaču s oko 10% baterije. Vrijednosti su približne, a detaljno mjerenje je [niže](#mjerenje-brzine).

| Verzija | FPS | Obrada slike |
|---|---:|---:|
| YOLO26n (COCO), prva verzija | 2 | 445 ms |
| YOLO26n (COCO), poslije izmjena | 14 | 62 ms |
| YOLO26s (naš međurezultat iz epohe 49), poslije izmjena | 6-7 | 150-180 ms |

- **Priprema slike:** pikseli se modelu predaju odjednom, a ne jedan po jedan. Trajanje je palo s oko 225 na 7 ms.
- **GPU:** model radi na grafičkom čipu preko LiteRT-a. Kod YOLO26n je trajanje modela palo s oko 240-260 na 57 ms. Ako GPU nije dostupan, aplikacija prelazi na CPU.
- **Rotacija:** boxovi ostaju na objektima i kad se ekran okrene.
- **Stabilnost:** više od 6 minuta rada bez rušenja, uz tri okretanja ekrana. Prije okretanja je memorija bila između 275 i 297 MB, a baterija se za skoro 5 minuta zagrijala s 32,4 na 34,3 °C.
- **Uočena greška:** model je na slici sela pogrešno prijavio avion (41%).

## Provjera modela na telefonu

`ModelCheck` pokreće modele u aplikaciji na 10 slika iz validacije, a skripta poredi rezultate s Pythonom:

```bash
python scripts/check_android.py prepare
cd android && ./gradlew assembleRelease assembleReleaseAndroidTest
adb install -r app/build/outputs/apk/release/app-release.apk
adb install -r app/build/outputs/apk/androidTest/release/app-release-androidTest.apk
CHECK=/sdcard/Android/data/ba.unsa.etf.detection/files/check
adb shell mkdir -p $CHECK
adb push ../runs/android_check/*.jpg ../runs/android_check/*.tflite $CHECK/
adb shell am instrument -w -e class ba.unsa.etf.detection.ModelCheck ba.unsa.etf.detection.test/androidx.test.runner.AndroidJUnitRunner
adb pull $CHECK/results.json ../runs/android_check/
cd .. && python scripts/check_android.py compare
```

Aplikacija koristi FP32 model s ulazom 512 x 512. Rezultati poređenja su u [EXPERIMENTS.md](../docs/EXPERIMENTS.md#model-u-aplikaciji).

## Mjerenje brzine

`SpeedTest` mjeri aplikaciju uživo s kamerom. Nakon instalacije i kopiranja modela kao iznad, usmjerite telefon na scenu i ne pomjerajte ga oko 5 minuta. Test radi na samom telefonu, pa se kabl može isključiti:

```bash
scripts/measure_speed.sh start
scripts/measure_speed.sh fetch
python scripts/report_speed.py
```

Na Galaxy A54 aplikacija radi na **oko 9 FPS** (medijan obrade 106 ms, p95 112 ms). Poređenje varijanti je u [EXPERIMENTS.md](../docs/EXPERIMENTS.md#brzina-uživo-na-telefonu).

## Praćenje

Praćenje je naša implementacija metode [ByteTrack](https://arxiv.org/abs/2110.06864) (Zhang i saradnici, ECCV 2022):

1. Za svaki poznati objekat Kalmanov filter predviđa novi položaj.
2. Prvo se uparuju sigurne detekcije (od 35%), prema preklapanju s predviđenim položajem.
3. Nesigurne detekcije (10-35%) mogu samo nastaviti objekat koji se vidio na prethodnoj slici.
4. Objekat dobija ID na drugoj uzastopnoj slici, a zaboravlja se nakon jedne sekunde bez detekcije.

Razlike od originala: rok za zaboravljanje je u sekundama jer brzina obrade na telefonu varira, a prikazana klasa je ona s najvećim zbirom vjerovatnoća, pa kratka zamjena klase ne mijenja natpis. Ako se objekat vrati nakon isteka roka, dobija novi ID.

## Izvor

`CameraStream.kt` je prilagođen iz zvaničnog [LiteRT primjera za detekciju objekata](https://github.com/google-ai-edge/litert-samples/tree/main/samples/litert_interpreter/object_detection/android) (Google AI Edge, [Apache-2.0](LICENSE-APACHE-2.0)). Izmjene su navedene na početku fajla.
