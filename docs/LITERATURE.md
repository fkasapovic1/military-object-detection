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
