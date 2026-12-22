# Tim i način rada

| Član | GitHub | Uloga | Sati |
|---|---|---|---:|
| Faris Kasapović | fkasapovic1 | Koordinacija, priprema podataka, treniranje | 15 |
| Haris Silajdžić | xSila | Provjera podataka, literatura, analiza grešaka, poster | 15 |
| Adil Tutun | adiltutun12 | Android aplikacija, kamera, prikaz, video | 15 |
| Adnan Dervišević | DervisevicAdnan | Evaluacija, izvoz, praćenje, mjerenja | 15 |

Sati su planirani aktivni rad, bez trajanja treninga. Svako zna objasniti cijeli projekat.

## Git pravila

1. Svaki ticket ima issue i granu, npr. `feat/T12-android-camera`.
2. Commitovi su mali, na engleskom, s prefiksom `feat:`, `fix:`, `docs:`, `data:` ili `train:`.
3. Na `main` se ide samo kroz PR. Pregled drugog člana je poželjan, ali nije obavezan. Nema force pusha.
4. PR navodi ticket, šta je urađeno i kako se testira.
5. Podaci, težine i ključevi se ne commitaju.

## Autorstvo

- Autor commita je osoba koja je uradila posao. Zajednički rad se označava s `Co-authored-by`.
- Datumi commitova su stvarni.
- Pri izradi je korišten AI asistent (Claude). Članovi vode, provjeravaju i znaju objasniti svoj dio.
- Svi rade s jednog laptopa, pa se autor postavlja po commitu, bez izmjene globalnog Git configa:

```bash
git commit --author="Ime Prezime <email vezan za GitHub>" -m "feat: ..."
```
