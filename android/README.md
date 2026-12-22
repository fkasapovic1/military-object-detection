# Android aplikacija

Kotlin i CameraX, od Androida 8.0 (API 26). Ciljni telefon je Galaxy A54.

**Status:** živa slika kamere je implementirana i aplikacija se gradi. Na telefonu još nije testirana. Detekcija dolazi u T13.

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
| `FrameRate.kt` | Broj slika u sekundi |

Aplikacija nema dozvolu za internet, pa slike ne napuštaju telefon.

## Izvor

`CameraStream.kt` je prilagođen iz zvaničnog [LiteRT primjera za detekciju objekata](https://github.com/google-ai-edge/litert-samples/tree/main/samples/litert_interpreter/object_detection/android) (Google AI Edge, [Apache-2.0](LICENSE-APACHE-2.0)). Izmjene su navedene na početku fajla.
