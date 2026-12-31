# 13900K vs 9950X3D — bench reali a 4K

Report pubblico e interattivo del confronto fra un **Core i9-13900K** e un **Ryzen 9 9950X3D** con la stessa
RTX 5090, a 3840×2160, in tre benchmark (Cyberpunk 2077 build classica, Cyberpunk 2077 2.51 con DLSS 4.5,
Avatar: Frontiers of Pandora 2.7) per tre livelli DLSS (DLAA, Qualità, Prestazioni): 18 run reali, misurate
sui due PC il 31 dicembre 2026.

- Pagina (IT): <https://kiwivda.github.io/cpu-13900k-vs-9950x3d/>
- Pagina (EN): <https://kiwivda.github.io/cpu-13900k-vs-9950x3d/en.html>
- Dati grezzi: [`data/bench.json`](data/bench.json)
- Generatore: [`build.py`](build.py) — `python build.py` riscrive `index.html` ed `en.html` dai dati e stampa
  uno `STATS {…}` con tutte le medie, i delta e il voto usati nella prosa.

La pagina è un singolo HTML autoconsistente per lingua (CSS e JS inline, nessuna risorsa esterna, nessuna
libreria): i grafici sono costruiti in DOM e animati con CSS, i selettori (gioco, risoluzione, livello DLSS,
metrica FPS) ricalcolano barre, valori, delta e la mappa delle nove configurazioni.

## Cosa c'è dentro

1. **Confronto interattivo** — selettori gioco / risoluzione / livello DLSS / FPS (min, media, max), barre animate
   per le due CPU, pillola con il delta, riquadro min-media-max e mappa completa delle 9 configurazioni.
2. **Cosa dicono i numeri** — le tre letture: GPU-bound a 4K (98,7–99,4%), l'anomalia di Avatar, lo scaling DLSS.
3. **Il 13900K nel 2026** — voto complessivo (7,3/10), cinque metriche pesate, punti di forza e limiti.
4. **Metodo** — cosa è stato fatto e cosa no (una run per configurazione, nessuna risoluzione sotto il 4K).

Tutte le statistiche (medie 72,53 FPS del 9950X3D e 68,45 FPS del 13900K, delta medio −3,9%, 1 vittoria su 9
del 13900K, CPU-frame-rate 204,9 vs 198,8 FPS) sono calcolate da `build.py`: modificare `data/bench.json` e
rigenerare sposta anche i numeri scritti nei testi.

## Licenza

Dati e pagina sono pubblici, senza garanzia: le run sono singole e vanno lette come tali.
