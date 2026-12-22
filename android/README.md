# Android aplikacija

Kotlin i CameraX, od Androida 8.0 (API 26). Ciljni telefon je Galaxy A54.

**Status:** kamera, detekcija, boxovi i praćenje objekata su implementirani i aplikacija se gradi. Na telefonu još nije testirana.

## Model

Model nije u repozitoriju. Skripta ga izvozi u LiteRT (FP32) i kopira u aplikaciju zajedno s nazivima klasa:

```bash
python scripts/export_android.py yolo26n.pt                  # gotov COCO model, za probu aplikacije
python scripts/export_android.py runs/main/weights/best.pt   # naš model
```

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
| `ObjectDetector.kt` | Priprema slike i pokretanje modela |
| `YoloDecoder.kt` | Pretvaranje izlaza modela u detekcije i uklanjanje duplih boxova |
| `Letterbox.kt` | Uklapanje slike u kvadratni ulaz i preračunavanje koordinata |
| `ByteTracker.kt` | Povezivanje detekcija kroz slike i dodjela ID-a |
| `MotionFilter.kt` | Kalmanov filter koji predviđa sljedeći položaj boxa |
| `Assignment.kt` | Najbolje uparivanje objekata i detekcija (mađarski algoritam) |
| `OverlayView.kt` | Crtanje boxova, ID-a, klase i vjerovatnoće |
| `FrameRate.kt` | Broj slika u sekundi |

Aplikacija nema dozvolu za internet, pa slike ne napuštaju telefon.

## Praćenje

Praćenje je naša implementacija metode [ByteTrack](https://arxiv.org/abs/2110.06864) (Zhang i saradnici, ECCV 2022):

1. Za svaki poznati objekat Kalmanov filter predviđa novi položaj.
2. Prvo se uparuju sigurne detekcije (od 35%), prema preklapanju s predviđenim položajem.
3. Nesigurne detekcije (10-35%) mogu samo nastaviti objekat koji se vidio na prethodnoj slici.
4. Objekat dobija ID na drugoj uzastopnoj slici, a zaboravlja se nakon jedne sekunde bez detekcije.

Razlike od originala: rok za zaboravljanje je u sekundama jer brzina obrade na telefonu varira, a prikazana klasa je ona s najvećim zbirom vjerovatnoća, pa kratka zamjena klase ne mijenja natpis. Ako se objekat vrati nakon isteka roka, dobija novi ID.

## Izvor

`CameraStream.kt` je prilagođen iz zvaničnog [LiteRT primjera za detekciju objekata](https://github.com/google-ai-edge/litert-samples/tree/main/samples/litert_interpreter/object_detection/android) (Google AI Edge, [Apache-2.0](LICENSE-APACHE-2.0)). Izmjene su navedene na početku fajla.
