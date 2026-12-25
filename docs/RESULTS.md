# Završni rezultati na testu

Mjereno jednom, 25.12.2026, prema [planu](TEST_PLAN.md) koji je upisan u Git prije mjerenja. Test ima oznake za 8 klasa, a pragovi su izabrani na validaciji. Od 1396 slika izmjereno je 1395: slika `000003` je preskočena jer joj je oznaka oštećena. To važi za oba modela.

| | Početni model | Konačni model | Razlika |
|---|---:|---:|---:|
| **mAP50-95** | 41,0 | **49,1** | +8,1 |
| **mAP50** | 65,5 | **71,3** | +5,8 |
| Precision | 71,0 | **79,2** | +8,2 |
| Recall | 60,7 | **65,4** | +4,7 |

![Poređenje modela](../reports/test/comparison.png)

## Odgovori na pitanja iz plana

**P1. Da li je konačni model bolji od početnog? Da.** mAP50-95 je veći za 8,1 poena, a 95% interval razlike je od 5,7 do 10,2, dakle cijeli iznad nule.

| | Početni model | Konačni model | Razlika |
|---|---:|---:|---:|
| mAP50-95 | 41,0 (38,6 do 43,9) | 49,1 (46,5 do 52,2) | 8,1 (5,7 do 10,2) |
| mAP50 | 65,5 (62,4 do 68,7) | 71,3 (68,0 do 74,8) | 5,8 (2,7 do 8,8) |

U zagradama su 95% intervali, dobijeni sa 1000 nasumičnih izbora slika (`python scripts/bootstrap_test.py`). Napredak je potvrđen za 6 od 8 klasa. Za `military_vehicle` i `civilian_vehicle` interval obuhvata i nulu, pa ne možemo tvrditi da su bolji.

![Razlika modela s intervalima](../reports/test/intervals.png)

Bez 56 slika koje postoje i u validaciji rezultat je gotovo isti: 40,8 za početni i 49,1 za konačni model.

**P2. Da li se rezultat s validacije održava? Da, u prosjeku.** Na istih 8 klasa mAP50-95 je 50,4 na validaciji i 49,1 na testu, dakle 1,3 poena manje (granica je bila 5). Prosjek ipak skriva velike razlike po klasama:

| Klasa | AP50-95 validacija | AP50-95 test | Razlika* |
|---|---:|---:|---:|
| military_aircraft | 77,2 | 80,4 | +3,3 |
| civilian_vehicle | 31,6 | 61,0 | +29,3 |
| military_tank | 60,8 | 56,2 | −4,6 |
| military_truck | 48,2 | 54,8 | +6,7 |
| camouflage_soldier | 44,6 | 49,4 | +4,8 |
| military_artillery | 50,4 | 48,2 | −2,2 |
| soldier | 47,7 | 29,7 | −18,1 |
| military_vehicle | 42,9 | 13,1 | −29,9 |

\* Računato prije zaokruživanja.

**P3. Koje klase su najslabije?** `military_vehicle` i `soldier`:

- **Vojna vozila:** od 194 model je tačno prepoznao 20, 83 je nazvao tenkom, a 82 propustio.
- **Vojnici:** od 560 je propustio 332 (59%). Kad ih prijavi, uglavnom je u pravu (precision 81,4%).
- **Najbolji su avioni** (AP50 95,8), tenkovi (86,4) i kamuflirani vojnici (85,0).

![Matrica zabune](../reports/test/confusion_matrix.png)

![PR krive](../reports/test/pr_curves.png)

## Kako čitati rezultate

- **Početni model je treniran samo 3 epohe.** Razlika pokazuje koliko je donio cijeli postupak, a ne jedna izmjena.
- **`civilian_vehicle` je nepouzdan:** ima samo 25 objekata na 10 slika, pa rast od 29,3 poena ne treba tumačiti kao napredak.
- **122 detekcije broda** nemaju oznaku u testu i računaju se kao greške u matrici. Slike nisu ručno pregledane, pa ne znamo koliko ih je tačno.
- **`weapon` i `military_warship`** nemaju oznake u testu. Njihovi rezultati su samo s [validacije i posebnog skupa](EXPERIMENTS.md#rezultat-glavnog-treninga-23122026).
- **Aplikacija koristi 512 px**, a ovdje je mjereno na 640 px. Na validaciji je razlika 1,4 poena.
- Modeli, pragovi i pravila nisu mijenjani poslije ovog mjerenja.

Grafikoni se ponavljaju s `python scripts/report_test.py`, bez novog pokretanja modela.
