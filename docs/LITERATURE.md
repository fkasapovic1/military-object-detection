# Pregled literature

Za svaki izvor navodimo šta smo iz njega preuzeli ili naučili. Rezultati iz radova dobijeni su na drugim podacima, pa se ne mogu direktno porediti s našim.

## Detekcija objekata

**[1] Redmon i saradnici, *You Only Look Once: Unified, Real-Time Object Detection*, 2015.** [arXiv:1506.02640](https://arxiv.org/abs/1506.02640)
Jedna mreža u jednom prolazu predviđa boxove i klase, pa detekcija radi u realnom vremenu. Autori navode da model teže nalazi male objekte u grupi.
*Za projekat:* razlog zašto smo izabrali YOLO za telefon i zašto u analizi grešaka gledamo male objekte.

**[2] Sapkota i saradnici, *YOLO26: Key Architectural Enhancements and Performance Benchmarking for Real-Time Object Detection*, 2025, preprint.** [arXiv:2509.25164](https://arxiv.org/abs/2509.25164)
Opisuje YOLO26: jednostavniju glavu bez DFL-a, dodjelu oznaka prilagođenu malim objektima, optimizator MuSGD i izvoz za slabije uređaje.
*Za projekat:* opis modela i optimizatora koje koristimo.

**[3] Lin i saradnici, *Microsoft COCO: Common Objects in Context*, 2014.** [arXiv:1405.0312](https://arxiv.org/abs/1405.0312)
Dataset od 328 hiljada slika svakodnevnih prizora s 2,5 miliona označenih objekata.
*Za projekat:* naš trening polazi od težina naučenih na COCO-u, pa model ne uči od nule.

## Neravnoteža klasa

**[4] Gupta, Dollár i Girshick, *LVIS: A Dataset for Large Vocabulary Instance Segmentation*, 2019.** [arXiv:1908.03195](https://arxiv.org/abs/1908.03195)
Uvodi ponavljanje slika s rijetkim klasama (*repeat factor sampling*). Faktor klase je `max(1, sqrt(t / f))`, gdje je `f` udio slika s tom klasom, a slika dobija najveći faktor svojih klasa.
*Za projekat:* istu formulu koristimo za rijetke klase, s pragom 0,05 i najviše tri ponavljanja ([DATASET.md](DATASET.md)).

## Praćenje

**[5] Bewley i saradnici, *Simple Online and Realtime Tracking* (SORT), 2016.** [arXiv:1602.00763](https://arxiv.org/abs/1602.00763)
Povezuje detekcije samo pomoću Kalmanovog filtera i mađarskog algoritma. Brz je, ali ne rješava zaklanjanje.
*Za projekat:* ista dva dijela su osnova praćenja u našoj aplikaciji.

**[6] Zhang i saradnici, *ByteTrack: Multi-Object Tracking by Associating Every Detection Box*, 2021.** [arXiv:2110.06864](https://arxiv.org/abs/2110.06864)
Detekcije s niskom vjerovatnoćom ne odbacuje odmah, nego njima pokušava nastaviti postojeće objekte. Tako se objekat rjeđe gubi kad je djelimično zaklonjen.
*Za projekat:* metoda praćenja u aplikaciji ([opis i razlike](../android/README.md#praćenje)).

## Detekcija na telefonu

**[7] Jacob i saradnici, *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference*, 2017.** [arXiv:1712.05877](https://arxiv.org/abs/1712.05877)
Računanje s 8-bitnim cijelim brojevima smanjuje model i ubrzava ga na telefonu. Kvantizacija poslije treninga može primjetno oslabiti male modele.
*Za projekat:* zato INT8 ne prihvatamo unaprijed, nego mjerimo i brzinu i gubitak tačnosti u odnosu na FP32.

## Vojni objekti i kamuflaža

**[8] Zhang i saradnici, *Research on Camouflaged Human Target Detection Based on Deep Learning*, 2022.** [PMC9581598](https://pmc.ncbi.nlm.nih.gov/articles/PMC9581598/)
Prilagođeni YOLOv5s s mehanizmom pažnje dostiže mAP od 94%, što je 3,7 poena više od osnovnog modela. Dataset ima jednu vrstu cilja i 1000 slika izdvojenih iz videa.
*Za projekat:* pokazuje da je kamuflaža poseban problem. Mehanizam pažnje je mogući budući korak.

**[9] Kashtan i Hnatushenko, *Recognition accuracy analysis of military vehicles in aerospace imagery using different neural network architectures*, CEUR-WS 4300, 2026.** [PDF](https://ceur-ws.org/Vol-4300/paper05.pdf)
Četiri YOLO modela na 2274 snimka iz zraka i četiri klase vozila. Najbolji ima mAP50 od oko 30%, a tenkovi, kamioni i džipovi se najčešće propuštaju. Autori kao važno ograničenje navode neravnotežu klasa.
*Za projekat:* slične klase i isti problem neravnoteže. Zato AP i propuštene objekte gledamo po klasi, a ne samo ukupni mAP.

## Etika

**[10] Međunarodni komitet Crvenog krsta, *ICRC position on autonomous weapon systems*, 2021.** [icrc.org](https://www.icrc.org/en/document/icrc-position-autonomous-weapon-systems)
Traži zabranu nepredvidivih autonomnih oružja i onih koja ciljaju ljude, a za ostala ograničenja i ljudsku kontrolu.
*Za projekat:* naš model griješi i ne smije služiti za takve odluke. Projekat je isključivo akademski: nema geolociranja, navođenja ni veze s oružjem, a slike ne napuštaju telefon.

## Zaključak pregleda

- YOLO i ByteTrack su dovoljno jednostavni za rad na telefonu, ali stvarnu brzinu moramo izmjeriti na uređaju.
- Rijetke klase i kamuflaža su glavni rizici za tačnost, pa ih posebno pratimo.
- Naš doprinos je primjena: čišćenje podataka, mjerenje po klasi i cijeli sistem na telefonu, a ne nova arhitektura.
