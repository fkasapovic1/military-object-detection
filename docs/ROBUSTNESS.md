# Otpornost na loše uslove

Provjerili smo koliko konačni model gubi kada je slika mračna, maglovita, zamućena ili puna šuma. Smetnje su umjetno dodane na svih 2.941 slika **validacije**, uz ulaz od 640 px. Test skup nije korišten, a model nije ponovo treniran.

![Tačnost uz smetnje](../reports/robustness/robustness.png)

| Smetnja | Slabo | Srednje | Jako |
|---|---|---|---|
| Mrak | ostaje 50% svjetla | 25% | 12% |
| Magla | bijeli sloj pokriva 30% | 50% | 70% |
| Zamućenje pokretom | 7 px | 15 px | 25 px |
| Šum (standardna devijacija, od 255) | 15 | 30 | 50 |

mAP50-95 bez smetnji je 50,3. Originalne slike imaju 50,4, a mala razlika dolazi od smanjivanja i ponovnog snimanja slika.

## Šta vidimo

- **Zamućenje pokretom najviše smeta.** Već slabo zamućenje spušta mAP50-95 na 37,6, a jako na 11,8.
- **Šum je drugi problem:** pada na 42,3, pa na 15,5.
- **Mrak i magla smetaju manje.** Uz 12% svjetla ostaje 37,7, a uz gustu maglu 42,7.
- **Model uglavnom propušta, a ne izmišlja.** Kod jakog zamućenja recall pada sa 67,5 na 13,6, a precision samo sa 81,2 na 78,1.
- **Najosjetljiviji su vojnici.** Uz srednje zamućenje AP50-95 klase `soldier` pada sa 47,6 na 3,6, a kod aviona sa 77,5 na 42,2.

**Za korištenje aplikacije** to znači da telefon treba držati mirno. Moguće poboljšanje je trening sa zamućenim i zašumljenim slikama.

## Ograničenja

- Smetnje su jednostavne simulacije. Prava noć ima i šum i slabiji kontrast, a prava magla zavisi od udaljenosti.
- Nivoi različitih smetnji nisu iste jačine, pa poređenje među njima vrijedi samo za izabrane vrijednosti.
- Zamućenje je samo vodoravno.

Mjerenje se ponavlja s `python scripts/robustness.py main`.
