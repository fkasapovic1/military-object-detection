# Ticketi

<!-- Generisano iz docs/tickets.yaml skriptom scripts/build_backlog.py. -->

Sati su aktivan rad, bez trajanja treninga.

## Faris

### T01 - Repo, okruženje i plan

Struktura repozitorija, Python okruženje, plan i ticketi.

- **Prihvatanje:** Testovi prolaze, a u Gitu nema podataka, težina ni ključeva.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-22 12:00 | **Zavisi od:** -
- **Kriteriji:** Problem, izvori i literatura, Čist kod i GitHub

### T02 - Skripta za pripremu podataka

Čišćenje traina, uklanjanje curenja iz val/test, ponavljanje rijetkih klasa i izvještaj.

- **Prihvatanje:** Skripta je ponovljiva, original nepromijenjen, val/test identični originalu, a svaka izmjena zapisana.
- **Reviewer (opcionalno):** Haris | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-22 12:00 | **Zavisi od:** T01
- **Kriteriji:** Kvalitet podataka, Čist kod i GitHub

### T03 - Mjerenje epohe i baseline

Izmjeriti vrijeme epohe i memoriju, pa trenirati kratki baseline.

- **Prihvatanje:** Zapisani vrijeme epohe, broj epoha koji staje u 20 h i val metrike baselinea.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-22 14:00 | **Zavisi od:** T02
- **Kriteriji:** Arhitektura, optimizacija i metrike

### T04 - Probni treninzi

Najviše dva kratka poređenja na validaciji. Prvo je sa i bez ponavljanja rijetkih klasa.

- **Prihvatanje:** Isti budžet i seed, AP po klasi u tabeli i zapisana odluka.
- **Reviewer (opcionalno):** Haris | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-22 17:30 | **Zavisi od:** T03
- **Kriteriji:** Arhitektura, optimizacija i metrike, Kreativnost

### T05 - Glavni trening i nastavak

Provjeriti nastavak iz last.pt, pokrenuti oko 20 h treninga uz caffeinate i pratiti ga.

- **Prihvatanje:** Nastavak radi, a best.pt, last.pt i results.csv su sačuvani.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-23 14:30 | **Zavisi od:** T04
- **Kriteriji:** Arhitektura, optimizacija i metrike

### T06 - README, zaključci i predaja

Konačni rezultati, uputstvo, zaključci, budući koraci i lista za predaju.

- **Prihvatanje:** Druga osoba pokreće projekat samo po README-u.
- **Reviewer (opcionalno):** Adil | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-24 20:00 | **Zavisi od:** T09, T10, T21
- **Kriteriji:** Čist kod i GitHub, Zaključci i budući koraci

## Haris

### T07 - Nezavisna provjera čišćenja

Pregledati 100 uklonjenih parova i uzorak grupa s različitim klasama.

- **Prihvatanje:** Zapisan udio pogrešno uklonjenih slika i odluka o pragu.
- **Reviewer (opcionalno):** Faris | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-22 16:00 | **Zavisi od:** T02
- **Kriteriji:** Kvalitet podataka

### T08 - Opis podataka i ograničenja

Potvrditi licencu na Kaggleu i dopuniti DATASET.md nalazima ručne provjere.

- **Prihvatanje:** Licenca potvrđena, a ograničenja podržana brojevima.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P1 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-23 12:00 | **Zavisi od:** T07
- **Kriteriji:** Kvalitet podataka, Zaključci i budući koraci

### T09 - Pregled literature

YOLO, ByteTrack, neravnoteža klasa, detekcija na telefonu i etika.

- **Prihvatanje:** Najmanje 8 pročitanih izvora s provjerenim linkom i rečenicom o značaju za projekat.
- **Reviewer (opcionalno):** Faris | **Prioritet:** P0 | **MVP**
- **Sati:** 4 | **Rok:** 2026-12-23 18:00 | **Zavisi od:** -
- **Kriteriji:** Problem, izvori i literatura

### T10 - Analiza grešaka na validaciji

Razvrstati greške: zamjena klasa, mali objekti, pozadina i neispravne oznake.

- **Prihvatanje:** Najmanje 50 pregledanih grešaka, primjeri i 3 zaključka.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P1 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-24 12:00 | **Zavisi od:** T05, T17
- **Kriteriji:** Zaključci i budući koraci, Arhitektura, optimizacija i metrike

### T11 - Poster

Problem, podaci, metoda, rezultati, aplikacija i ograničenja.

- **Prihvatanje:** Čitljiv PDF, svi brojevi isti kao u izvještaju evaluacije.
- **Reviewer (opcionalno):** Adil | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-24 19:00 | **Zavisi od:** T09, T21
- **Kriteriji:** Poster, Grafikoni

## Adil

### T12 - Android projekat i kamera

Kotlin i CameraX, prema provjerenom primjeru s navedenom licencom.

- **Prihvatanje:** Live kamera radi na A54, a izvor primjera je naveden.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P0 | **MVP**
- **Sati:** 4 | **Rok:** 2026-12-22 17:00 | **Zavisi od:** T01
- **Kriteriji:** Kreativnost, Čist kod i GitHub

### T13 - Detekcija i boxovi u aplikaciji

LiteRT s gotovim pretrained modelom, prikaz klase i vjerovatnoće.

- **Prihvatanje:** Boxovi prate objekte pri rotaciji ekrana i nema rušenja 5 minuta.
- **Reviewer (opcionalno):** Faris | **Prioritet:** P0 | **MVP**
- **Sati:** 4 | **Rok:** 2026-12-22 23:00 | **Zavisi od:** T12
- **Kriteriji:** Kreativnost, Arhitektura, optimizacija i metrike

### T14 - Postavke i prikaz performansi

Prag vjerovatnoće, CPU/GPU i prikaz FPS-a.

- **Prihvatanje:** Promjene rade bez ponovnog pokretanja.
- **Reviewer (opcionalno):** Haris | **Prioritet:** P2 | **opcionalno**
- **Sati:** 3 | **Rok:** 2026-12-23 18:00 | **Zavisi od:** T13
- **Kriteriji:** Kreativnost

### T15 - Novi model u aplikaciji

Ubaciti izvezeni model s 10 klasa i uporediti izlaz s Python verzijom.

- **Prihvatanje:** Na 10 val slika iste klase i približno isti boxovi kao u Pythonu.
- **Reviewer (opcionalno):** Adnan | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-24 12:00 | **Zavisi od:** T13, T18
- **Kriteriji:** Arhitektura, optimizacija i metrike, Kreativnost

### T16 - Demo video

Snimiti rad aplikacije, uključujući i primjer greške.

- **Prihvatanje:** Video od 1 do 2 minute s vidljivim ID-evima i FPS-om.
- **Reviewer (opcionalno):** Haris | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-24 18:00 | **Zavisi od:** T15, T19
- **Kriteriji:** Kreativnost, Zaključci i budući koraci

## Adnan

### T17 - Skripta za evaluaciju

Prag se bira na val. Test se pokreće samo za završne modele. Uključiti AP po klasi, confusion matrix i skup brodova.

- **Prihvatanje:** Ista skripta mjeri baseline i konačni model i zapisuje JSON.
- **Reviewer (opcionalno):** Faris | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-23 12:00 | **Zavisi od:** T02
- **Kriteriji:** Arhitektura, optimizacija i metrike, Čist kod i GitHub

### T18 - Izvoz FP32 i INT8

Izvesti model, kalibrisati INT8 na train slikama i izmjeriti gubitak na val.

- **Prihvatanje:** Tabela veličine i mAP50-95 za PyTorch, FP32 i INT8.
- **Reviewer (opcionalno):** Adil | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-23 20:00 | **Zavisi od:** T05, T17
- **Kriteriji:** Arhitektura, optimizacija i metrike

### T19 - Praćenje objekata

ByteTrack u Kotlinu, uz jednostavniji IoU tracker kao rezervu.

- **Prihvatanje:** Unit testovi za stabilan ID, kratko zaklanjanje i nestanak objekta.
- **Reviewer (opcionalno):** Adil | **Prioritet:** P0 | **MVP**
- **Sati:** 4 | **Rok:** 2026-12-23 18:00 | **Zavisi od:** T13
- **Kriteriji:** Kreativnost, Čist kod i GitHub

### T20 - Mjerenje na A54

FPS i latencija (medijan i p95) za FP32 i INT8, sa i bez praćenja.

- **Prihvatanje:** Najmanje 3 mjerenja po varijanti, uz naveden uređaj i postavke.
- **Reviewer (opcionalno):** Faris | **Prioritet:** P0 | **MVP**
- **Sati:** 3 | **Rok:** 2026-12-24 16:00 | **Zavisi od:** T15, T19
- **Kriteriji:** Arhitektura, optimizacija i metrike, Grafikoni

### T21 - Završna evaluacija i grafikoni

Jedno mjerenje na testu za baseline i konačni model.

- **Prihvatanje:** AP po klasi, PR krive, confusion matrix i poređenje s baselineom.
- **Reviewer (opcionalno):** Haris | **Prioritet:** P0 | **MVP**
- **Sati:** 2 | **Rok:** 2026-12-24 14:00 | **Zavisi od:** T05, T17
- **Kriteriji:** Grafikoni, Arhitektura, optimizacija i metrike

## Ukupno

| Član | Sati |
|---|---:|
| Faris | 15 |
| Haris | 15 |
| Adil | 15 |
| Adnan | 15 |
