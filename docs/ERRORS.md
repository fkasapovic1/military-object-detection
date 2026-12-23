# Analiza grešaka

Greške konačnog modela na **validaciji** (2.941 slika, 5.077 označenih objekata), uz ulaz od 640 px i prag vjerovatnoće 0,453. Test skup nije korišten.

Model je tačno našao 3.911 objekata, odnosno 77%. Ovo je udio svih objekata zajedno, pa se razlikuje od recalla u [EXPERIMENTS.md](EXPERIMENTS.md), koji je prosjek po klasama.

![Greške na validaciji](../reports/errors/errors.png)

| Vrsta | Broj | Najčešće |
|---|---:|---|
| Propušten objekat | 866 | vojnik (214), tenk (167), kamuflirani vojnik (126) |
| Detekcija bez oznake | 594 | brod (282), tenk (113), vojnik (68) |
| Pogrešna klasa | 193 | vojno vozilo kao tenk (99), kamuflirani vojnik kao vojnik (27), artiljerija kao tenk (18) |
| Neprecizan box | 107 | tenk (38), kamuflirani vojnik (23) |
| Dupli box | 19 | dva boxa na istom objektu |

Isti objekat znači IoU od najmanje 0,5. Neprecizan box ima tačnu klasu i IoU od 0,1 do 0,5. Brodovi nemaju oznake u validaciji, pa se ta 282 slučaja ne mogu ocijeniti.

## Ručni pregled

Iz svake vrste je nasumično izabrano nekoliko grešaka (seed 42), ukupno 60, najviše jedna po slici i bez brodova i duplih boxova. Prijedlog uzroka pripremljen je uz pomoć AI alata, a Haris je pregledao slike i potvrdio ga.

| Uzrok | Pogrešna klasa | Propušten | Bez oznake | Neprecizan box | Ukupno |
|---|---:|---:|---:|---:|---:|
| Slične klase | 20 | - | - | - | **20** |
| Oznaka nedostaje ili je pogrešna | - | 1 | 13 | 1 | **15** |
| Mali ili zaklonjen objekat | - | 13 | - | 1 | **14** |
| Jasna greška modela | - | 1 | 2 | 3 | **6** |
| Teška slika (mrak, dim, mutno, crtež) | - | 5 | - | - | **5** |

Uzorak nije srazmjeran broju grešaka, pa zadnja kolona ne pokazuje udio uzroka u svim greškama. Sve odluke su u [`review.csv`](../reports/errors/review.csv).

### Primjeri

| Slika broj | Šta se desilo |
|---|---|
| 4, 16 | Samohodna haubica s kupolom i gusjenicama prepoznata je kao tenk |
| 11, 20 | Oklopni transporter snimljen iz zraka prepoznat je kao tenk |
| 24, 25 | Avion i tenk su na slici veliki svega nekoliko piksela |
| 41, 51 | Vojnik na tenku i tenk na ivici slike su tačno nađeni, ali nemaju oznaku |
| 46 | Bala na njivi prepoznata je kao tenk |
| 53 | Vjerovatno vojnik pod maskirnim platnom, bez oznake |
| 54 | Oznake tenkova su pomjerene pored tenkova |

Brojevi odgovaraju koloni `number` u `review.csv`.

## Zaključci

1. **Model teško razlikuje slična oklopna vozila.** Polovina svih zamjena klasa (99 od 193) je vojno vozilo prepoznato kao tenk. Na snimcima iz zraka oba imaju sličan oblik, a train ima oko 10 puta više tenkova (13.228) nego vojnih vozila (1.252). Sljedeći korak bi bio više slika vojnih vozila i artiljerije.
2. **Mali objekti se propuštaju tri puta češće od velikih** (34% naspram 11%). Zato manji ulaz na telefonu smanjuje tačnost. Pomogao bi veći ulaz ili obrada slike po dijelovima, ali uz sporiji rad.
3. **Dio „lažnih" detekcija su stvarni objekti bez dobre oznake.** To važi za 13 od 15 pregledanih, s 95% intervalom od 62 do 96%. Izmjerena preciznost je zato vjerovatno niža od stvarne. Oznake u validaciji nismo mijenjali, jer bi popravljanje samo onih grešaka koje je našao model išlo u njegovu korist.

## Kako ponoviti

```bash
python scripts/analyze_errors.py find main
python scripts/report_errors.py
python scripts/analyze_errors.py sheets    # slike za ručni pregled, samo lokalno
```
