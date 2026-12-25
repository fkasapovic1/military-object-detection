# Plan završnog mjerenja

Plan je upisan u Git **prije** prvog mjerenja na test skupu. Poslije mjerenja se ne mijenjaju modeli, pragovi ni pravila odlučivanja. Rezultat se objavljuje kakav god bude.

## Šta se mjeri

| | Početni model | Konačni model |
|---|---|---|
| Naziv | `baseline_3ep` | `main` |
| Trening | 3 epohe, AdamW, bez ponavljanja | najbolja epoha 49, MuSGD, s ponavljanjem |
| Prag vjerovatnoće (s validacije) | 0,3193 | 0,4535 |
| SHA-256 fajla `best.pt` | `800b5f49a957…` | `e3476a696dc9…` |

Test ima 1396 slika. Svaki model se mjeri jednom, sa slikom od 640 px. Test ima oznake za 8 klasa, jer nema oznaka za `weapon` i `military_warship`.

```bash
python scripts/evaluate.py baseline_3ep --split test --final
python scripts/evaluate.py main --split test --final
```

## Pitanja i pravila

Glavna metrika je mAP50-95. Uz nju se navode mAP50, precision, recall, AP po klasi, PR krive i matrica zabune.

| Pitanje | Odgovor je „da" ako |
|---|---|
| **P1.** Da li je konačni model bolji od početnog? | mAP50-95 je veći, a 95% interval razlike je cijeli iznad nule |
| **P2.** Da li se rezultat s validacije održava na novim slikama? | mAP50-95 na testu nije manji od validacije za više od 5 poena, na istih 8 klasa |
| **P3.** Koje klase su najslabije? | Bez praga, opisuje se AP po klasi i matrica zabune |

Interval se računa bootstrapom: 1000 puta se nasumično izvuče 1396 slika s ponavljanjem (seed 42), a oba modela se svaki put računaju na istim slikama.

## Šta već znamo

Ovo su rezultati na validaciji, za istih 8 klasa. Pitanje P1 zato nije nova pretpostavka, nego provjera na slikama koje nisu korištene za izbor modela.

| | mAP50-95 | mAP50 | Precision | Recall |
|---|---:|---:|---:|---:|
| Početni model | 39,0 | 64,3 | 67,8 | 60,0 |
| Konačni model | 50,4 | 75,1 | 81,2 | 67,6 |

## Poznata ograničenja

- **Početni model je treniran mnogo kraće.** Razlika pokazuje koliko je donio cijeli postupak, a ne jedna izmjena.
- **56 test slika postoji i u validaciji.** Uz glavni rezultat računa se i mAP50-95 bez njih, iz istih predikcija.
- **Neke klase imaju malo slika:** `civilian_vehicle` 10, `military_artillery` 35 i `military_truck` 45.
- **Dio test slika nema oznake** ([DATASET.md](DATASET.md)), pa neke tačne detekcije mogu biti računate kao greške.
