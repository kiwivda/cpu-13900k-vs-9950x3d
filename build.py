# -*- coding: utf-8 -*-
"""Costruisce il report bilingue (IT + EN) del confronto 13900K vs 9950X3D.

Fonte unica: data/bench.json (accanto a build.py). Rigenera con:
    python build.py            (qualsiasi python 3, serve solo la stdlib)
Output: index.html (IT), en.html (EN). Stampa uno STATS JSON da leggere prima di
fidarsi dei numeri scritti nella prosa.
"""
import json
import os
import statistics

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "bench.json")
REPO = "kiwivda/cpu-13900k-vs-9950x3d"
SITE = "https://kiwivda.github.io/cpu-13900k-vs-9950x3d/"

with open(DATA, encoding="utf-8") as fh:
    B = json.load(fh)

with open(os.path.join(ROOT, "data", "settings.json"), encoding="utf-8") as fh:
    SET = json.load(fh)

LEVELS = [lv["id"] for lv in B["levels"]]
METRICS = ["min", "med", "max"]


def run(gid, lvl, who, metric="med"):
    g = next(x for x in B["games"] if x["id"] == gid)
    return g["runs"][lvl][who].get(metric)


# ---------------------------------------------------------------- statistiche
med_rows = []
pending = []
for g in B["games"]:
    for lv in LEVELS:
        d = g["runs"][lv]["davide"]["med"]
        k = g["runs"][lv]["kiwi"]["med"]
        if d is None or k is None:
            pending.append((g["short"], lv))
            continue
        med_rows.append({"game": g["id"], "game_title": g["title"], "short": g["short"],
                         "level": lv, "davide": d, "kiwi": k,
                         "delta": k - d, "pct": (k - d) / d * 100.0})

GAP_MED = statistics.median(r["delta"] for r in med_rows)
_gmin = [g["runs"][lv]["kiwi"]["min"] - g["runs"][lv]["davide"]["min"] for g in B["games"] for lv in LEVELS
         if g["runs"][lv]["kiwi"].get("min") is not None and g["runs"][lv]["davide"].get("min") is not None]
_gmax = [g["runs"][lv]["kiwi"]["max"] - g["runs"][lv]["davide"]["max"] for g in B["games"] for lv in LEVELS
         if g["runs"][lv]["kiwi"].get("max") is not None and g["runs"][lv]["davide"].get("max") is not None]
GAP_MIN = statistics.median(_gmin)
GAP_MAX = statistics.median(_gmax)
GAP_LO = min(r["delta"] for r in med_rows)
GAP_HI = max(r["delta"] for r in med_rows)
GAP_MIN_LO, GAP_MIN_HI = min(_gmin), max(_gmin)
GAP_MAX_LO, GAP_MAX_HI = min(_gmax), max(_gmax)
mean_d = sum(r["davide"] for r in med_rows) / len(med_rows)
mean_k = sum(r["kiwi"] for r in med_rows) / len(med_rows)
mean_pct = sum(r["pct"] for r in med_rows) / len(med_rows)
median_pct = statistics.median(r["pct"] for r in med_rows)
wins_k = sum(1 for r in med_rows if r["kiwi"] > r["davide"])
cp_pct = [r["pct"] for r in med_rows if r["game"] in ("gow-eday", "cp-251")]
cp_mean_pct = sum(cp_pct) / len(cp_pct)

cpu_g_d = [run("gow-eday", lv, "davide", "cpu_game") for lv in LEVELS]
cpu_g_k = [run("gow-eday", lv, "kiwi", "cpu_game") for lv in LEVELS]
cpu_g_dm = sum(cpu_g_d) / len(cpu_g_d)
cpu_g_km = sum(cpu_g_k) / len(cpu_g_k)
cpu_g_pct = (cpu_g_km - cpu_g_dm) / cpu_g_dm * 100.0

gpu_lim = [run("gow-eday", lv, who, "gpu_limited") for lv in LEVELS for who in ("davide", "kiwi")]
gpu_lim_min, gpu_lim_max = min(gpu_lim), max(gpu_lim)

cp251_k = next(g for g in B["games"] if g["id"] == "cp-251")["runs"]
scale_k = cp251_k["perf"]["kiwi"]["med"] / cp251_k["dlaa"]["kiwi"]["med"]
scale_d = cp251_k["perf"]["davide"]["med"] / cp251_k["dlaa"]["davide"]["med"]
afop = next(g for g in B["games"] if g["id"] == "afop")["runs"]
afop_pct = [(afop[lv]["kiwi"]["med"] - afop[lv]["davide"]["med"]) / afop[lv]["davide"]["med"] * 100.0 for lv in ("dlaa", "quality", "perf")]
afop_mean_pct = sum(afop_pct) / len(afop_pct)
afop_scale_k = afop["perf"]["kiwi"]["med"] / afop["dlaa"]["kiwi"]["med"]
afop_scale_d = afop["perf"]["davide"]["med"] / afop["dlaa"]["davide"]["med"]
afop_q_ratio_k = afop["quality"]["kiwi"]["med"] / afop["dlaa"]["kiwi"]["med"]
afop_q_ratio_d = afop["quality"]["davide"]["med"] / afop["dlaa"]["davide"]["med"]

# voti relativi: 9950X3D = 10 in ogni voce
R_G4K = 10.0 * mean_k / mean_d
R_WORST = 10.0 * min(r["kiwi"] / r["davide"] for r in med_rows)
R_CPUG = min(10.0, 10.0 * cpu_g_km / cpu_g_dm)
R_MT = min(10.0, 10.0 * 23418.0 / 22628.0)      # GB6 MT: 13900K 23.418 (run 12/12/2026), 9950X3D 22.628
R_EFF = 10.0 * 120.0 / 253.0                     # W: 9950X3D 120 W TDP, 13900K 253 W PL2
R_CACHE = 10.0 * 36.0 / 96.0                     # L3: 36 MB vs 96 MB
# l'efficienza (W per thread) resta tra i Limiti ma NON entra nel voto: e' un conto da scheda tecnica
RATINGS = [("g4k", round(R_G4K, 2)), ("worst", round(R_WORST, 2)), ("cpug", round(R_CPUG, 2)),
           ("mt", round(R_MT, 2)), ("cache", round(R_CACHE, 2))]
overall = sum(v for _, v in RATINGS) / len(RATINGS)

STATS = {
    "rows": len(med_rows), "pending": len(pending),
    "mean_davide_fps": round(mean_d, 2), "mean_kiwi_fps": round(mean_k, 2),
    "mean_delta_pct": round(mean_pct, 2), "median_delta_pct": round(median_pct, 2),
    "wins_kiwi": wins_k, "wins_davide": len(med_rows) - wins_k,
    "shooter_mean_pct": round(cp_mean_pct, 2), "afop_mean_pct": round(afop_mean_pct, 2),
    "afop_scale_kiwi": round(afop_scale_k, 2), "afop_scale_davide": round(afop_scale_d, 2),
    "afop_q_ratio_kiwi": round(afop_q_ratio_k, 2), "afop_q_ratio_davide": round(afop_q_ratio_d, 2),
    "cpu_game_davide": round(cpu_g_dm, 2), "cpu_game_kiwi": round(cpu_g_km, 2),
    "cpu_game_pct": round(cpu_g_pct, 2),
    "gpu_limited_range": [gpu_lim_min, gpu_lim_max],
    "cp251_scale_kiwi": round(scale_k, 2), "cp251_scale_davide": round(scale_d, 2),
    "overall_rating": round(overall, 1), "ratings": {k: v for k, v in RATINGS}, "eff_off_score": round(R_EFF, 2),
}
print("STATS " + json.dumps(STATS, ensure_ascii=False))


def it(n, dec=2):
    if n is None:
        return "—"
    return f"{n:,.{dec}f}".replace(",", "\u00a7").replace(".", ",").replace("\u00a7", ".")


def en(n, dec=2):
    if n is None:
        return "—"
    return f"{n:,.{dec}f}"


def fmtx(pct, lang):
    """percentuale con segno, 1 decimale"""
    s = f"{pct:+.1f}%"
    return s.replace(".", ",") if lang == "it" else s


F = {"it": it, "en": en}

T = {
    "it": {
        "lang": "it", "locale": "it-IT",
        "title": "13900K vs 9950X3D a 4K — bench reali, non slide di redazione",
        "desc": "Nove configurazioni a 3840×2160 con la stessa RTX 5090: Gears of War: E-Day (build 1.0.0), Cyberpunk 2077 2.51 con DLSS 4.5 e Avatar: Frontiers of Pandora. Numeri misurati su due PC veri, con grafici interattivi.",
        "brand": "bench reali",
        "nav": ["Confronto", "Analisi", "Verdetto", "Metodo", "Impostazioni"],
        "eyebrow": "31 dicembre 2026 · RTX 5090 su entrambe · 4K UHD",
        "h1a": "13900K", "h1vs": "vs", "h1b": "9950X3D",
        "h1em": "nove configurazioni, la stessa 5090, nessuna redazione di mezzo",
        "lede": "Gears of War: E-Day (build 1.0.0), Cyberpunk 2077 2.51 con DLSS 4.5 e Avatar: Frontiers of Pandora a 4K, ray tracing attivo. I numeri vengono dagli schermi delle due macchine: la stessa GPU, lo stesso driver, gli stessi settaggi. Sotto puoi scegliere gioco, livello DLSS e metrica e leggere il confronto riga per riga.",
        "kpi1l": "Configurazioni testate", "kpi1s": "{n} run · 3 giochi × 3 livelli DLSS",
        "kpi2l": "Media FPS · 9950X3D", "kpi2s": "media su {n} configurazioni",
        "kpi3l": "Media FPS · 13900K", "kpi3s": "media su {n} configurazioni",
        "kpi4l": "Δ mediano", "kpi4s": "mediana su {n} configurazioni · media {m} · vittorie 13900K {w}/{n}",
        "s1": "Confronto interattivo",
        "s1dek": "Scegli il gioco, la risoluzione, il livello DLSS e la metrica FPS. Clicca una riga della mappa per saltare a quella configurazione.",
        "l_game": "Gioco", "l_res": "Risoluzione", "l_dlss": "Livello DLSS", "l_metric": "FPS",
        "res_label": "3840×2160 · 4K UHD",
        "opt_min": "Min", "opt_med": "Media", "opt_max": "Max",
        "who_d": "Davide", "who_d_cpu": "Ryzen 9 9950X3D · 32 GB",
        "who_k": "Kiwi", "who_k_cpu": "Core i9-13900K · 64 GB",
        "fps": "FPS",
        "delta_label": "Differenza (13900K − 9950X3D)",
        "nd": "n.d.",
        "nd_note": "Il riepilogo di Gears of War: E-Day pubblica solo la media: min e max non esistono in quello schermo.",
        "trio_title": "Min · Media · Max",
        "trio_min": "Min", "trio_med": "Media", "trio_max": "Max",
        "internal": "Render interno",
        "gpu_limited": "limitato dalla GPU",
        "frames": "fotogrammi",
        "map_title": "Mappa completa · 9 configurazioni",
        "map_leg": "Ogni riga è una configurazione: barre = FPS medi, pillola = scarto del 13900K rispetto al 9950X3D.",
        "faster": "13900K avanti", "slower": "13900K indietro",
        "s2": "Cosa dicono i numeri",
        "s2dek": "Tre letture, ognuna con i suoi numeri.",
        "c1t": "Su Gears e Cyberpunk a 4K decide la GPU",
        "c1p": "Nelle tre run di Gears of War: E-Day (le uniche che stampano il dato) il «limitato dalla GPU» sta tra {glmin}% e {glmax}%: la 5090 rende a pieno in entrambe le macchine. Lo scarto del 3–4% è varianza della GPU e delle sue frequenze, non della CPU. E la «frequenza media fotogrammi CPU (gioco)» del 13900K è {cpu_k} FPS contro {cpu_d} del 9950X3D ({cpu_pct}%): la CPU di Kiwi genera più frame di quanti la 5090 riesca a disegnarne.",
        "c2t": "Avatar: Frontiers of Pandora — qui la CPU conta davvero",
        "c2p": "Con il DLAA corretto (40 FPS medi, 34–49, punteggio 7796) il set torna coerente: il 13900K è indietro del {afop_dlaa} in DLAA, {afop_q} in Qualità e {afop_p} in Prestazioni — circa il 15% a ogni livello. E lo scaling combacia con il 9950X3D (DLAA→Qualità ×{qrk} contro ×{qrd}, DLAA→Prestazioni ×{sc_k} contro ×{sc_d}): non è rumore, è una gerarchia. Sul 13900K il pannello GPU segna 63% medi: qui il collo di bottiglia non è la scheda video.",
        "c3t": "Lo scatto del DLSS è identico",
        "c3p": "Su Cyberpunk 2.51 passando da DLAA a Prestazioni il 13900K passa da {k_dlaa} a {k_perf} FPS (×{sc_km}) e il 9950X3D da {d_dlaa} a {d_perf} (×{sc_dm}). Lo scarto fra le due CPU resta fra il 3% e il 4,6% a ogni livello: il collo di bottiglia non si sposta.",
        "s3": "Il 13900K nel 2026",
        "s3dek": "A quattro anni dal lancio, con la 5090 e il 4K, questa è la fotografia.",
        "m_worst": "Gaming 4K · caso peggiore (Avatar DLAA)",
        "m_cache": "Cache L3 · 36 MB contro 96 MB",
        "score_ref": "riferimento: 9950X3D = 10",
        "score_lab": "Voto complessivo",
        "score_note": "Fuori dal calcolo: l'efficienza in watt per thread (4,7 — 253 W contro 120 W). Resta scritta tra i Limiti come conto da scheda tecnica, ma per chi usa la macchina non pesa: si raffredda, si tiene, si accetta.",
        "score_txt": "Con il 9950X3D a 10 su ogni voce, il 13900K vale 8,3: su Gears of War: E-Day e Cyberpunk 2077 2.51 a 4K sta entro il 3,7%, in Avatar: Frontiers of Pandora resta 15% indietro a ogni livello DLSS, e paga 36 MB di cache contro 96.",
        "m_g4k": "Gaming 4K · media 9 configurazioni", "m_gcpu": "Frame-rate CPU in gioco (Gears E-Day)", "m_mt": "Multithreading · Geekbench 6 MT",
        "m_eff": "Efficienza · W per thread (253 vs 120)", "m_plat": "Cache L3 · 36 MB contro 96 MB",
        "par_eye": "Il paradosso",
        "par_t": "Quattro anni, tre generazioni e due socket dopo, gioca alla pari della CPU più forte di AMD",
        "par_p": "Il 13900K è del 2022, ha il socket chiuso (LGA1700) e Intel l'ha già sostituito due volte — 14900K, Core Ultra, Arrow Lake. A quattro anni dal lancio e svariate generazioni dopo, a 4K sta tra 1 e 7 FPS di media dal 9950X3D, che oggi è il top di gamma AMD e, escluso il 9950X3D2, non ha rivali. Sui minimi e sui massimi lo scarto si conta in poche unità. Dice due cose: che il 13900K è invecchiato benissimo, e che dal 2022 a oggi nel 4K non si è mosso niente di decisivo — chi ha pagato la piattaforma nuova sta dove stava.",
        "thr_eye": "La soglia",
        "thr_big": "Si cambia piattaforma con almeno il 30% in più su minimi, medi e massimi.",
        "thr_sub": "Nessuna voce arriva a metà strada: la mediana sulle 9 configurazioni è −4,1% e il caso peggiore −15,7% (Avatar, DLSS Prestazioni). In FPS, sette configurazioni su nove stanno tra 1,2 e 7 FPS sotto (mediana −3,5 sul medio); gli altri due casi sono Avatar in Qualità (−12) e Prestazioni (−17). Il conto del salto: 9950X3D + scheda madre + RAM e contorno, oltre 1.500 €. Per queste inezie non si spende.",
        "thr_min": "Δ minimi · mediana",
        "thr_med": "Δ medi · mediana",
        "thr_max": "Δ massimi · mediana",
        "thr_range": "da {lo} a {hi}",
        "v_ok_t": "Punti di forza",
        "v_no_t": "Limiti",
        "v_ok": ["Su Gears of War: E-Day e Cyberpunk 2077 2.51 a 4K sta entro il 3,7% medio dal 9950X3D: la differenza non si vede a occhio, e non si compra.", "32 thread e 24 core: multitasking, WSL2, Docker e compilazioni restano una configurazione di lavoro seria.", "Nel «CPU (gioco)» di Gears of War: E-Day segna {cpu_k} FPS contro {cpu_d} del 9950X3D: la CPU non è il limite.", "Una generazione dal problema RPL063/Vmin shift: questa macchina gira con BIOS 2023 e tensioni calibrate a mano, senza segni di degrado."],
        "v_no": ["In Avatar: Frontiers of Pandora (preset Unobtanium) il 9950X3D va circa il 15% più veloce a ogni livello DLSS: il primo caso in cui la CPU fa la differenza anche a 4K.", "Efficienza: Raptor su Intel 7 con 253 W di PL2 stock resta indietro rispetto a un X3D a 120 W (fuori dal voto: conto da scheda tecnica).", "Piattaforma LGA1700 chiusa: nessun upgrade futuro, e il DMI 4.0 x8 del chipset è la metà di quello che avrà Z990.", "Cache da 36 MB contro 96 MB di 3D V-Cache: si vede anche a 4K — il 15% di AFOP parte da qui.", "Nessuna run sotto il 4K in questo test: il comportamento a 1080p/1440p nativa resta da misurare."],
        "v_next_t": "Quando ha senso cambiarla",
        "v_next": ["Regola: si cambia piattaforma solo con almeno il 30% in più su minimi, medi e massimi misurati. Qui il guadagno migliore è il 15,7% (Avatar, DLSS Prestazioni) e la mediana su 9 configurazioni è −4,1%: sotto la soglia non si compra.", "In FPS: sette configurazioni su nove stanno tra 1,2 e 7 FPS sotto (mediana −3,5 sul medio, −5,3 sul minimo, −6,4 sul massimo). Gli unici due casi oltre i 7 FPS sono Avatar in Qualità (−12) e Prestazioni (−17). Sono inezie, non un upgrade.", "Il conto: 9950X3D + scheda madre + RAM e contorno supera i 1.500 €. Con quel prezzo, un guadagno sotto il 30% non si giustifica in nessuna voce.", "Il multitreading (WSL, Docker, Python, build) è l'unico argomento che regge: ma anche lì serve un +30% misurato, altrimenti si aspetta. Le run di questa pagina sono il punto di partenza per quel confronto, non la sua conclusione."],
        "s4": "Metodo",
        "s4dek": "Quello che è stato fatto, e quello che non è stato fatto.",
        "mth": ["Stessa GPU su entrambe le macchine: RTX 5090 32 GB, driver 621.47, Windows 11 build 26300.", "Risoluzione unica 3840×2160 in output; il render interno cambia col DLSS: 3840×2160 con DLAA, 2560×1440 con Qualità, 1920×1080 con Prestazioni.", "Nessuna run a 1080p o 1440p nativa: la pagina mostra ciò che è stato misurato, non ciò che sarebbe comodo mostrare.", "Una run per configurazione: differenze sotto il 5% vanno lette come rumore di misura.", "Gears of War: E-Day build 1.0.0: solo media (lo schermo non stampa min/max). Cyberpunk 2077 2.51: min, media e massimi, con la verifica fotogrammi / tempo = media.", "Avatar: Frontiers of Pandora v2.7: il pannello non dice quale upscaler sia attivo; il DLAA del 13900K è confermato dallo screenshot dedicato (40 FPS, 17-50-17_2; i precedenti erano con l'override DLSS 5 attivo), Qualità e Prestazioni restano assegnati per FPS crescenti — deduzione dichiarata.", "RAM diversa tra i due sistemi (32 GB vs 64 GB DDR5-6800 dual-rank): nessun confronto a memoria pari."],
        "f_left": "Dati reali misurati il 31 dicembre 2026 · questa pagina è generata da data/bench.json · codice e dati su",
        "f_right": "Nessun dato di redazione. Tutto quello che leggi è stato letto dagli schermi dei due PC.",
        "s5": "Impostazioni e riproducibilità",
        "s5dek": "Letti dai file di configurazione dei giochi dopo le run: sono i valori che il gioco ha davvero usato, non note ricopiate a mano. Chi vuole ripetere i test parte da qui.",
        "set_src": "Fonte: {f} · salvato dall'ultima sessione del 31/12/2026",
        "set_raw": "file completo (sanificato)",
        "set_pending": "AFOP: impostazioni non ancora pubblicate. Il gioco non lascia un file di configurazione leggibile nel profilo (in My Games/AFOP c'è solo il contatore LPM), e nella cartella di gioco convivono mod di override — OptiScaler, ReShade, DlssOverrides/DLSS 5 — che fanno parte della configurazione e vanno dichiarate. Si completa quando le si legge dal gioco o da chi le ha impostate.",
        "youare": "Sei su",
    },
    "en": {
        "lang": "en", "locale": "en-US",
        "title": "13900K vs 9950X3D at 4K — real benchmarks, not press kits",
        "desc": "Nine configurations at 3840×2160 on the same RTX 5090: Gears of War: E-Day (build 1.0.0), Cyberpunk 2077 2.51 with DLSS 4.5 and Avatar: Frontiers of Pandora. Numbers measured on two real PCs, with interactive charts.",
        "brand": "real benchmarks",
        "nav": ["Compare", "Analysis", "Verdict", "Method", "Settings"],
        "eyebrow": "31 December 2026 · RTX 5090 on both · 4K UHD",
        "h1a": "13900K", "h1vs": "vs", "h1b": "9950X3D",
        "h1em": "nine configurations, the same 5090, no reviewer in the middle",
        "lede": "Gears of War: E-Day (build 1.0.0), Cyberpunk 2077 2.51 with DLSS 4.5 and Avatar: Frontiers of Pandora at 4K with ray tracing on. The numbers come off the two screens: same GPU, same driver, same settings. Below you can pick the game, the DLSS level and the metric and read the head-to-head line by line.",
        "kpi1l": "Configurations tested", "kpi1s": "{n} runs · 3 games × 3 DLSS levels",
        "kpi2l": "Mean FPS · 9950X3D", "kpi2s": "average over {n} configurations",
        "kpi3l": "Mean FPS · 13900K", "kpi3s": "average over {n} configurations",
        "kpi4l": "Median delta", "kpi4s": "median over {n} configurations · mean {m} · 13900K wins {w}/{n}",
        "s1": "Interactive comparison",
        "s1dek": "Pick the game, the resolution, the DLSS level and the FPS metric. Click a row in the map to jump to that configuration.",
        "l_game": "Game", "l_res": "Resolution", "l_dlss": "DLSS level", "l_metric": "FPS",
        "res_label": "3840×2160 · 4K UHD",
        "opt_min": "Min", "opt_med": "Mean", "opt_max": "Max",
        "who_d": "Davide", "who_d_cpu": "Ryzen 9 9950X3D · 32 GB",
        "who_k": "Kiwi", "who_k_cpu": "Core i9-13900K · 64 GB",
        "fps": "FPS",
        "delta_label": "Difference (13900K − 9950X3D)",
        "nd": "n/a",
        "nd_note": "The Gears of War: E-Day summary only reports the mean: min and max do not exist on that screen.",
        "trio_title": "Min · Mean · Max",
        "trio_min": "Min", "trio_med": "Mean", "trio_max": "Max",
        "internal": "Internal render",
        "gpu_limited": "GPU limited",
        "frames": "frames",
        "map_title": "Full map · 9 configurations",
        "map_leg": "Each row is one configuration: bars = mean FPS, pill = the 13900K gap against the 9950X3D.",
        "faster": "13900K ahead", "slower": "13900K behind",
        "s2": "What the numbers say",
        "s2dek": "Three readings, each with its numbers.",
        "c1t": "On Gears and Cyberpunk at 4K the GPU decides",
        "c1p": "Across the three Gears of War: E-Day runs (the only ones printing it) the GPU-limited figure sits between {glmin}% and {glmax}%: the 5090 is fully loaded on both machines. The 3–4% gap is GPU clock variance, not CPU. And the 13900K's CPU (game) frame rate is {cpu_k} FPS against {cpu_d} for the 9950X3D ({cpu_pct}%): Kiwi's CPU produces more frames than the 5090 can draw.",
        "c2t": "Avatar: Frontiers of Pandora — here the CPU really matters",
        "c2p": "With the corrected DLAA (40 mean FPS, 34–49, score 7796) the set is coherent again: the 13900K is {afop_dlaa} behind in DLAA, {afop_q} in Quality and {afop_p} in Performance — about 15% at every level. And the scaling matches the 9950X3D (DLAA→Quality ×{qrk} against ×{qrd}, DLAA→Performance ×{sc_k} against ×{sc_d}): not noise, a hierarchy. On the 13900K the GPU panel averages 63%: here the graphics card is not the bottleneck.",
        "c3t": "The DLSS jump is the same",
        "c3p": "On Cyberpunk 2.51, going from DLAA to Performance, the 13900K moves from {k_dlaa} to {k_perf} FPS (×{sc_km}) and the 9950X3D from {d_dlaa} to {d_perf} (×{sc_dm}). The gap between the two CPUs stays between 3% and 4.6% at every level: the bottleneck does not move.",
        "s3": "The 13900K in 2026",
        "s3dek": "Four years after launch, with a 5090 and 4K, this is the picture.",
        "m_worst": "4K gaming · worst case (Avatar DLAA)",
        "m_cache": "L3 cache · 36 MB against 96 MB",
        "score_ref": "reference: 9950X3D = 10",
        "score_lab": "Overall score",
        "score_note": "Left out of the score: efficiency in watts per thread (4.7 — 253 W against 120 W). It stays under Weaknesses as a spec-sheet entry card, but for someone who actually uses the machine it does not weigh: you cool it, you keep it, you accept it.",
        "score_txt": "With the 9950X3D set to 10 in every row, the 13900K scores 8.3: within 3.7% on Gears of War: E-Day and Cyberpunk 2077 2.51 at 4K, 15% behind in Avatar: Frontiers of Pandora at every DLSS level, and it pays for 36 MB of cache against 96.",
        "m_g4k": "4K gaming · mean of 9 configurations", "m_gcpu": "In-game CPU frame rate (Gears E-Day)", "m_mt": "Multithreading · Geekbench 6 MT",
        "m_eff": "Efficiency · W per thread (253 vs 120)", "m_plat": "L3 cache · 36 MB against 96 MB",
        "par_eye": "The paradox",
        "par_t": "Four years, three generations and two sockets later, it matches AMD's strongest CPU",
        "par_p": "The 13900K is from 2022, its socket (LGA1700) is closed, and Intel has already replaced it twice — 14900K, Core Ultra, Arrow Lake. Four years and several generations later, at 4K it sits 1–7 FPS on average behind the 9950X3D, which is AMD's top tier today and, the 9950X3D2 aside, has no rivals. On minimums and maximums the gap is a handful of frames. That says two things: the 13900K has aged remarkably well, and nothing decisive has moved in 4K gaming since 2022 — whoever paid for the new platform stands where they stood.",
        "thr_eye": "The threshold",
        "thr_big": "You swap platforms only for at least 30% more on minimums, averages and maximums.",
        "thr_sub": "Not one entry reaches half the threshold: the median over the 9 configurations is −4.1% and the worst case is −15.7% (Avatar, DLSS Performance). In FPS terms, seven configurations out of nine sit between 1.2 and 7 FPS behind (median −3.5 on the mean); the other two are Avatar Quality (−12) and Performance (−17). With a 9950X3D, motherboard, RAM and the rest topping 1,500 €, paying that bill for such trivia makes no sense.",
        "thr_min": "Δ minimums · median",
        "thr_med": "Δ averages · median",
        "thr_max": "Δ maximums · median",
        "thr_range": "from {lo} to {hi}",
        "v_ok_t": "Strengths",
        "v_no_t": "Limits",
        "v_ok": ["On Gears of War: E-Day and Cyberpunk 2077 2.51 at 4K it sits 3.7% on average from the 9950X3D: you cannot see the difference, and you do not buy it.", "32 threads across 24 cores: multitasking, WSL2, Docker and builds remain serious work configuration.", "In the Gears of War: E-Day CPU (game) figure it scores {cpu_k} FPS against {cpu_d} for the 9950X3D: the CPU is not the limit.", "One generation past the RPL063/Vmin shift story: this machine runs a 2023 BIOS with hand-calibrated voltages and no sign of degradation."],
        "v_no": ["In Avatar: Frontiers of Pandora (Unobtanium preset) the 9950X3D is about 15% faster at every DLSS level: the first case where the CPU matters at 4K too.", "Efficiency: Raptor on Intel 7 at 253 W stock PL2 still trails a 120 W X3D (outside the score: a spec-sheet entry).", "LGA1700 is a closed platform: no future upgrade, and the chipset's DMI 4.0 x8 is half of what Z990 will bring.", "36 MB of cache against 96 MB of 3D V-Cache: it shows at 4K too — AFOP's 15% starts here.", "No sub-4K run in this test: behaviour at native 1080p/1440p is still to be measured."],
        "v_next_t": "When replacing it makes sense",
        "v_next": ["Rule: you swap platforms only for at least 30% more on measured minimums, averages and maximums. Here the best gain is 15.7% (Avatar, DLSS Performance) and the median over 9 configurations is −4.1%: below the threshold you do not buy.", "In FPS terms seven configurations out of nine sit between 1.2 and 7 FPS behind (median −3.5 on the mean, −5.3 on the minimum, −6.4 on the maximum). The only two cases beyond 7 FPS are Avatar Quality (−12) and Performance (−17). Trivia, not an upgrade.", "The bill: 9950X3D + motherboard + RAM and the rest tops 1,500 €. At that price a gain below 30% is not justified in any row.", "Multithreading (WSL, Docker, Python, builds) is the only argument that holds — but even there you need a measured +30%, otherwise you wait. These runs are the starting point for that comparison, not its conclusion."],
        "s4": "Method",
        "s4dek": "What was done, and what was not.",
        "mth": ["Same GPU on both machines: RTX 5090 32 GB, driver 621.47, Windows 11 build 26300.", "Single output resolution, 3840×2160; internal render changes with DLSS: 3840×2160 at DLAA, 2560×1440 at Quality, 1920×1080 at Performance.", "No native 1080p or 1440p runs: the page shows what was measured, not what would be convenient to show.", "One run per configuration: gaps under 5% should be read as measurement noise.", "Gears of War: E-Day build 1.0.0: mean only (that screen prints no min/max). Cyberpunk 2077 2.51: min, mean and max, checked with frames / time = mean.", "Avatar: Frontiers of Pandora v2.7: the result panel does not name the active upscaler; the 13900K DLAA run is confirmed by its own screenshot (40 FPS, 17-50-17_2; earlier ones had the DLSS 5 override active), Quality and Performance are still assigned by ascending FPS — a declared deduction.", "Different RAM between the two systems (32 GB vs 64 GB DDR5-6800 dual-rank): no like-for-like memory comparison."],
        "f_left": "Real data measured on 31 December 2026 · this page is generated from data/bench.json · code and data on",
        "f_right": "No press data. Every number you read came off the two PCs' screens.",
        "s5": "Settings and reproducibility",
        "s5dek": "Read from the games' own configuration files after the runs: these are the values the games actually used, not hand-copied notes. Anyone wanting to repeat these tests starts here.",
        "set_src": "Source: {f} · saved by the last session on 31/12/2026",
        "set_raw": "full file (sanitised)",
        "set_pending": "AFOP: settings not published yet. The game leaves no readable configuration file in the profile (My Games/AFOP only holds the LPM counter), and the game folder carries override mods — OptiScaler, ReShade, DlssOverrides/DLSS 5 — which are part of the configuration and must be declared. To be completed by reading them from the game or from whoever set them.",
        "youare": "You are on",
    },
}

CSS = r"""
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:#f5f5f7;background:
  radial-gradient(1100px 560px at 12% -8%,rgba(100,210,255,.13),transparent 62%),
  radial-gradient(900px 620px at 96% 4%,rgba(255,159,10,.11),transparent 58%),
  radial-gradient(800px 500px at 50% 110%,rgba(120,120,255,.07),transparent 60%),
  #050507;
  font:17px/1.6 -apple-system,BlinkMacSystemFont,"SF Pro Text","SF Pro Display","Segoe UI",Inter,system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:#9bd8ff}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}

nav.top{position:sticky;top:0;z-index:60;background:rgba(5,5,7,.66);backdrop-filter:saturate(160%) blur(20px);-webkit-backdrop-filter:saturate(160%) blur(20px);border-bottom:1px solid rgba(255,255,255,.08)}
nav .inner{max-width:1180px;margin:0 auto;padding:12px 24px;display:flex;align-items:center;gap:20px}
.brand{font-weight:650;letter-spacing:-.02em;font-size:16px;color:#fff;text-decoration:none}
.brand i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#30d158;box-shadow:0 0 12px #30d158;margin-right:8px;vertical-align:middle;font-style:normal}
.links{display:flex;gap:20px;margin-left:auto;font-size:15px}
.links a{color:#98989f;text-decoration:none;transition:color .2s}
.links a:hover{color:#fff}
.lang{display:flex;gap:6px;margin-left:10px}
.lang a{font-size:14px;color:#98989f;text-decoration:none;padding:4px 10px;border-radius:999px;border:1px solid transparent}
.lang a.on{background:#f5f5f7;color:#0a0a0c;font-weight:650}

.hero{padding:84px 0 30px}
.eyebrow{display:inline-flex;align-items:center;gap:9px;font-size:14px;letter-spacing:.01em;color:#d1d1d6;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.1);padding:7px 14px;border-radius:999px}
.eyebrow i{width:7px;height:7px;border-radius:50%;background:#30d158;box-shadow:0 0 14px #30d158;font-style:normal}
h1{margin:20px 0 12px;font-size:clamp(42px,6.6vw,84px);line-height:.98;letter-spacing:-.045em;font-weight:700}
h1 .grad{background:linear-gradient(180deg,#fff 25%,#8e8e93 105%);-webkit-background-clip:text;background-clip:text;color:transparent}
h1 .vs{font-size:.36em;font-weight:500;color:#8e8e93;letter-spacing:-.02em;margin:0 .16em;vertical-align:.16em}
h1 em{display:block;font-style:normal;font-size:clamp(15px,1.7vw,21px);letter-spacing:-.01em;color:#a1a1aa;font-weight:500;margin-top:20px;line-height:1.35;max-width:820px}
.lede{max-width:800px;color:#c7c7cc;font-size:clamp(17px,1.4vw,19.5px);margin:18px 0 0}

.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:38px}
.kpi{background:linear-gradient(180deg,rgba(255,255,255,.07),rgba(255,255,255,.022));border:1px solid rgba(255,255,255,.09);border-radius:22px;padding:18px 20px;min-width:0}
.kpi .lab{font-size:12px;text-transform:uppercase;letter-spacing:.07em;color:#98989f;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi .v{font-size:clamp(26px,3.1vw,40px);font-weight:700;letter-spacing:-.035em;margin-top:8px;line-height:1.05;white-space:nowrap}
.kpi .v u{text-decoration:none;font-size:.44em;color:#98989f;font-weight:600;margin-left:4px;letter-spacing:0}
.kpi .sub{font-size:13.5px;color:#8e8e93;margin-top:5px}

.sec{padding:62px 0 6px}
h2{margin:0 0 8px;font-size:clamp(27px,3.3vw,42px);letter-spacing:-.032em;font-weight:700}
h2 .num{display:inline-block;font-size:.36em;font-weight:650;letter-spacing:0;color:#a1a1aa;border:1px solid rgba(255,255,255,.14);border-radius:999px;padding:3px 10px;margin-right:14px;vertical-align:middle}
.dek{color:#98989f;max-width:820px;margin:0 0 26px;font-size:17.5px}

.panel{background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.018));border:1px solid rgba(255,255,255,.09);border-radius:26px;padding:24px;box-shadow:0 40px 80px -50px rgba(0,0,0,.9)}
.panel + .panel{margin-top:16px}

.controls{display:flex;flex-wrap:wrap;gap:16px 28px;margin-bottom:24px}
.ctrl>label{display:block;font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:#8e8e93;margin-bottom:8px}
.seg{display:inline-flex;flex-wrap:wrap;gap:2px;padding:3px;border-radius:14px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.09)}
.seg button{appearance:none;border:0;background:transparent;color:#d1d1d6;font:inherit;font-size:14.5px;padding:8px 14px;border-radius:11px;cursor:pointer;transition:background .18s,color .18s;white-space:nowrap}
.seg button:hover{background:rgba(255,255,255,.08)}
.seg button.on{background:#f5f5f7;color:#0a0a0c;font-weight:650}

.duel{display:flex;flex-direction:column;gap:16px}
.row{display:grid;grid-template-columns:210px 1fr 150px;align-items:center;gap:16px}
.who{font-weight:650;letter-spacing:-.015em;font-size:17.5px}
.who small{display:block;font-weight:500;font-size:13.5px;color:#8e8e93;letter-spacing:0;margin-top:2px}
.barwrap{height:48px;border-radius:16px;background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.06);overflow:hidden}
.bar{height:100%;width:0;border-radius:15px;transition:width .75s cubic-bezier(.22,1,.36,1),opacity .4s}
.bar.dav{background:linear-gradient(90deg,#1f8fd0,#64d2ff);box-shadow:0 0 50px -10px #64d2ff}
.bar.kiw{background:linear-gradient(90deg,#d97706,#ffb340);box-shadow:0 0 50px -10px #ff9f0a}
.val{font-size:clamp(26px,3vw,40px);font-weight:700;letter-spacing:-.04em;text-align:right;white-space:nowrap}
.val small{font-size:14.5px;color:#8e8e93;font-weight:600;margin-left:4px;letter-spacing:0}

.deltaline{display:flex;align-items:center;justify-content:space-between;gap:14px;margin-top:20px;padding-top:18px;border-top:1px solid rgba(255,255,255,.08);flex-wrap:wrap}
.deltaline .lbl{color:#8e8e93;font-size:15.5px}
.pill{display:inline-flex;align-items:center;gap:8px;font-size:15px;font-weight:700;padding:8px 15px;border-radius:999px;letter-spacing:-.01em}
.pill.pos{background:rgba(48,209,88,.15);color:#6ee787}
.pill.neg{background:rgba(255,69,58,.15);color:#ff8a80}
.pill.neu{background:rgba(255,255,255,.08);color:#d1d1d6}

.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:20px}
.tcard{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:18px;padding:14px 16px 16px}
.tcard .t{font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:#8e8e93;margin-bottom:6px}
.mrow{display:grid;grid-template-columns:46px 1fr 62px;gap:10px;align-items:center;margin-top:9px}
.mrow .n{font-size:13.5px;color:#98989f;font-weight:600}
.track{display:block;height:10px;border-radius:6px;background:rgba(255,255,255,.06);overflow:hidden}
.fill{display:block;height:100%;width:0;border-radius:6px;transition:width .6s cubic-bezier(.22,1,.36,1)}
.fill.dav{background:#64d2ff}
.fill.kiw{background:#ff9f0a}
.mrow .num{font-size:14.5px;font-weight:650;text-align:right;letter-spacing:-.01em}
.hint{margin:16px 0 0;font-size:15.5px;color:#8e8e93}
.hint b{color:#d1d1d6;font-weight:600}

.maprow{display:grid;grid-template-columns:210px 104px 1fr 92px;align-items:center;gap:14px;padding:11px 14px;border-radius:16px;cursor:pointer;transition:background .2s,box-shadow .2s;border:1px solid transparent}
.maprow:hover{background:rgba(255,255,255,.05)}
.maprow.on{background:rgba(255,255,255,.09);border-color:rgba(255,255,255,.16)}
.maprow .g{font-weight:600;font-size:16px;letter-spacing:-.01em}
.maprow .g small{display:block;color:#8e8e93;font-weight:500;font-size:13px}
.maprow .l{font-size:14.5px;color:#a1a1aa}
.duo{display:flex;flex-direction:column;gap:5px}
.duo .tr{display:block;height:9px;border-radius:6px;background:rgba(255,255,255,.06);overflow:hidden}
.duo .fl{display:block;height:100%;border-radius:6px;transition:width .6s cubic-bezier(.22,1,.36,1)}
.duo .fl.d{background:#64d2ff}
.duo .fl.k{background:#ff9f0a}
.maprow .d{text-align:right;font-size:14.5px;font-weight:700}
.maprow .d.pos{color:#6ee787}
.maprow .d.neg{color:#ff8a80}
.maprow .d.neu{color:#8e8e93}
.maphead{display:grid;grid-template-columns:210px 104px 1fr 92px;gap:14px;padding:0 14px 10px;font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#8e8e93}
.maphead .r{text-align:right}

.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.acard{background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.018));border:1px solid rgba(255,255,255,.09);border-radius:24px;padding:22px}
.acard .big{font-size:36px;font-weight:700;letter-spacing:-.04em;line-height:1;margin-bottom:10px}
.acard h3{margin:0 0 8px;font-size:19.5px;letter-spacing:-.015em}
.acard p{margin:0;color:#c7c7cc;font-size:17px;line-height:1.6}

.verdict{display:grid;grid-template-columns:1fr;gap:26px}
.vtop{display:grid;grid-template-columns:250px 1fr;gap:30px;align-items:center}
.score{font-size:clamp(72px,10vw,120px);font-weight:700;letter-spacing:-.06em;line-height:.9;background:linear-gradient(180deg,#fff 20%,#8e8e93);-webkit-background-clip:text;background-clip:text;color:transparent}
.score u{text-decoration:none;font-size:.26em;color:#8e8e93;letter-spacing:-.02em}
.scorelab{font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:#8e8e93;margin-bottom:6px}
.scoretxt{font-size:clamp(17px,1.7vw,22px);letter-spacing:-.015em;color:#e5e5ea;margin:0}
.meters{display:flex;flex-direction:column;gap:12px}
.meter{display:grid;grid-template-columns:270px 1fr 48px;gap:14px;align-items:center}
.meter .n{font-size:15px;color:#d1d1d6}
.meter .num{text-align:right;font-weight:650;font-size:15px}
.meter .track{height:9px;border-radius:6px;background:rgba(255,255,255,.06);overflow:hidden}
.meter .fill{height:100%;width:0;border-radius:6px;background:linear-gradient(90deg,#5e5ce6,#64d2ff);transition:width .9s cubic-bezier(.22,1,.36,1)}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.vlist{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:22px;padding:20px 22px}
.vlist h4{margin:0 0 10px;font-size:14px;letter-spacing:.06em;text-transform:uppercase;color:#8e8e93;font-weight:650}
.vlist ul{margin:0;padding-left:20px;color:#d1d1d6;font-size:16.5px;line-height:1.65}
.vlist li{margin-bottom:8px}
.vlist.ok h4{color:#6ee787}
.vlist.no h4{color:#ff8a80}
.next{background:rgba(255,255,255,.035);border:1px solid rgba(255,255,255,.08);border-radius:22px;padding:20px 22px}
.next h4{margin:0 0 10px;font-size:14px;letter-spacing:.06em;text-transform:uppercase;color:#ffb340}
.next ul{margin:0;padding-left:20px;color:#d1d1d6;font-size:16.5px;line-height:1.65}

.mth{margin:0;padding:0;list-style:none;display:grid;grid-template-columns:1fr 1fr;gap:12px 26px}
.mth li{position:relative;padding-left:22px;color:#c7c7cc;font-size:16px;line-height:1.6}
.mth li:before{content:"";position:absolute;left:0;top:9px;width:7px;height:7px;border-radius:50%;background:#3a3a3f}

footer{margin-top:70px;border-top:1px solid rgba(255,255,255,.08);padding:26px 0 50px}
footer .inner{max-width:1180px;margin:0 auto;padding:0 24px;display:flex;gap:20px;justify-content:space-between;flex-wrap:wrap;color:#8e8e93;font-size:14px}
footer a{color:#a1a1aa}

.rv{opacity:0;transform:translateY(16px);transition:opacity .8s ease,transform .8s cubic-bezier(.22,1,.36,1)}
.rv.in{opacity:1;transform:none}


.setpanel{background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.018));border:1px solid rgba(255,255,255,.09);border-radius:24px;padding:20px 22px;min-width:0}
.setpanel h3{margin:0 0 4px;font-size:19px;letter-spacing:-.015em}
.setpanel .src{font-size:13.5px;color:#8e8e93;margin-bottom:10px}
.setpanel .src a{color:#9bd8ff}
.kv .r{display:grid;grid-template-columns:minmax(140px,44%) 1fr;gap:12px;padding:6px 0;border-bottom:1px solid rgba(255,255,255,.06);font-size:14.5px;line-height:1.5}
.kv .r:last-child{border-bottom:0}
.kv .k{color:#a1a1aa}
.kv .v{color:#e5e5ea;font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:13.5px;word-break:break-word}


.thresh{border:1px solid rgba(255,209,102,.34);background:linear-gradient(180deg,rgba(255,200,80,.10),rgba(255,200,80,.025));border-radius:24px;padding:26px 30px;margin-top:16px}
.thr-eye{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:#ffd166;font-weight:700;margin-bottom:10px}
.thr-big{font-size:27px;font-weight:800;letter-spacing:-.022em;line-height:1.18;text-wrap:balance}
.thr-sub{color:#dcdce1;font-size:17.5px;line-height:1.62;margin:12px 0 0;text-wrap:pretty}
.thr-row{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}
.thr-row>div{border:1px solid rgba(255,255,255,.09);border-radius:16px;padding:14px 16px;background:rgba(255,255,255,.03)}
.thr-row span{display:block;font-size:12.5px;letter-spacing:.06em;text-transform:uppercase;color:#a1a1aa}
.thr-row b{display:block;font-size:32px;font-weight:800;letter-spacing:-.02em;margin-top:6px}
.thr-row em{display:block;font-style:normal;font-size:13.5px;color:#9a9aa2;margin-top:4px}


.paradox{border:1px solid rgba(155,216,255,.26);background:linear-gradient(180deg,rgba(120,180,255,.10),rgba(120,180,255,.02));border-radius:24px;padding:26px 30px;margin-top:16px}
.par-eye{font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:#8fd3ff;font-weight:700;margin-bottom:10px}
.paradox h3{margin:0 0 10px;font-size:27px;font-weight:800;letter-spacing:-.022em;line-height:1.18;text-wrap:balance}
.paradox p{margin:0;color:#dcdce1;font-size:17.5px;line-height:1.62;text-wrap:pretty}


.scorenote{margin:14px 0 0;font-size:14.5px;color:#9a9aa2;line-height:1.5}

@media (max-width:980px){
  body{overflow-x:hidden}
  .ctrl{max-width:100%;min-width:0}
  .seg{max-width:100%}
  .kpi .lab{white-space:normal}
  .kpi .v{font-size:27px}
  .kpis{grid-template-columns:repeat(2,1fr)}
  .grid3,.grid2{grid-template-columns:1fr}
  .row{grid-template-columns:1fr;gap:8px}
  .val{text-align:left}
  .maprow,.maphead{grid-template-columns:1fr 1fr;gap:8px}
  .maphead .x,.maprow .duo{display:none}
  .vtop{grid-template-columns:1fr;gap:16px}
  .cols2,.mth{grid-template-columns:1fr}
  .meter{grid-template-columns:1fr 60px;gap:6px 10px}
  .meter .track{grid-column:1 / -1}
  .trio{grid-template-columns:1fr}
  .kv .r{grid-template-columns:1fr;gap:2px}
  .thr-row{grid-template-columns:1fr}
  .thr-big{font-size:22px}
  .paradox h3{font-size:22px}
  .thr-sub,.paradox p{font-size:16px}
  .thr-row b{font-size:27px}
  .links{display:none}
}

@media (max-width:560px){
  .wrap{padding:0 16px}
  nav .inner{padding:12px 16px}
  .hero{padding:56px 0 20px}
  .kpis{grid-template-columns:1fr 1fr;gap:10px}
  .kpi{padding:14px}
  .kpi .v{font-size:22px}
  .kpi .sub{font-size:12px}
  .panel{padding:16px;border-radius:20px}
  .seg button{font-size:13.5px;padding:7px 11px}
  .barwrap{height:38px}
  .val{font-size:26px}
  .vtop{padding:0}
}

@media (prefers-reduced-motion:reduce){
  *{transition:none!important;animation:none!important}
  .rv{opacity:1;transform:none}
}
"""

JS = r"""
(function(){
  const B = window.BENCH, U = window.UI;
  const nf = new Intl.NumberFormat(U.locale, {minimumFractionDigits:2, maximumFractionDigits:2});
  const fmt = v => (v===null||v===undefined) ? U.nd : nf.format(v);
  const S = {game: B.games[1].id, level: "quality", metric: "med"};

  const q = id => document.getElementById(id);
  const game = () => B.games.find(g => g.id === S.game);

  // --- pulsanti
  const mkSeg = (host, items, cur, onPick) => {
    host.innerHTML = "";
    items.forEach(it => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = it.label;
      b.dataset.v = it.v;
      b.className = it.v === cur ? "on" : "";
      b.addEventListener("click", () => onPick(it.v));
      host.appendChild(b);
    });
  };

  function buildSegs(){
    mkSeg(q("segGame"), B.games.map(g => ({v:g.id, label:g.short})), S.game, v => { S.game = v; paint(); });
    mkSeg(q("segRes"), [{v:"4k", label:U.res_label}], "4k", () => {});
    mkSeg(q("segLevel"), B.levels.map(l => ({v:l.id, label:l.short})), S.level, v => { S.level = v; paint(); });
    mkSeg(q("segMetric"), [{v:"min",label:U.opt_min},{v:"med",label:U.opt_med},{v:"max",label:U.opt_max}], S.metric, v => { S.metric = v; paint(); });
  }

  function setBars(){
    const g = game(), r = g.runs[S.level];
    const d = r.davide[S.metric], k = r.kiwi[S.metric];
    const top = Math.max(d || 0, k || 0, 1) * 1.12;

    q("barDav").style.width = d === null ? "0%" : (d / top * 100) + "%";
    q("barKiw").style.width = k === null ? "0%" : (k / top * 100) + "%";
    q("barDav").style.opacity = d === null ? ".25" : "1";
    q("barKiw").style.opacity = k === null ? ".25" : "1";

    q("valDav").innerHTML = fmt(d) + ' <small>' + U.fps + '</small>';
    q("valKiw").innerHTML = fmt(k) + ' <small>' + U.fps + '</small>';

    const pill = q("pill"), note = q("hint"), dline = q("gapTxt");
    if (d !== null && k !== null && d > 0){
      const pct = (k - d) / d * 100;
      const cls = pct > 0.05 ? "pos" : (pct < -0.05 ? "neg" : "neu");
      pill.className = "pill " + cls;
      const pf = new Intl.NumberFormat(U.locale, {minimumFractionDigits:1, maximumFractionDigits:1});
      pill.textContent = (pct >= 0 ? "+" : "") + pf.format(pct) + "%";
      dline.textContent = U.delta_label + " · " + (pct >= 0 ? "+" : "") + nf.format(k - d) + " FPS";
      note.innerHTML = "";
    } else {
      pill.className = "pill neu";
      pill.textContent = U.nd;
      dline.textContent = U.delta_label;
      note.innerHTML = (U.locale === "en-US" && g.note_en) ? g.note_en : (g.note || U.nd_note);
    }

    // riquadro min/media/max
    const trio = q("trio");
    trio.innerHTML = "";
    ["min","med","max"].forEach(m => {
      const dd = r.davide[m], kk = r.kiwi[m];
      const hi = Math.max(dd || 0, kk || 0, 1);
      const card = document.createElement("div");
      card.className = "tcard";
      card.innerHTML = '<div class="t">' + (m==="min"?U.trio_min:m==="med"?U.trio_med:U.trio_max) + '</div>'
        + '<div class="mrow"><span class="n">' + U.who_d + '</span><span class="track"><span class="fill dav" style="width:' + (dd===null?0:dd/hi*100) + '%"></span></span><span class="num">' + fmt(dd) + '</span></div>'
        + '<div class="mrow"><span class="n">' + U.who_k + '</span><span class="track"><span class="fill kiw" style="width:' + (kk===null?0:kk/hi*100) + '%"></span></span><span class="num">' + fmt(kk) + '</span></div>';
      trio.appendChild(card);
    });

    // dettagli della configurazione
    const facts = [];
    facts.push(U.internal + ": <b>" + B.levels.find(l => l.id === S.level).internal + "</b>");
    if (r.davide.frames) facts.push(U.frames + ": <b>" + r.davide.frames.toLocaleString(U.locale) + " / " + r.kiwi.frames.toLocaleString(U.locale) + "</b>");
    if (r.davide.gpu_limited) facts.push(U.gpu_limited + ": <b>" + nf.format(r.davide.gpu_limited) + "% / " + nf.format(r.kiwi.gpu_limited) + "%</b>");
    q("facts").innerHTML = facts.join(" &nbsp;·&nbsp; ") + "<br>" + ((U.locale === "en-US" && g.settings_en) ? g.settings_en : g.settings) + ((g.note) ? "<br><em>" + ((U.locale === "en-US" && g.note_en) ? g.note_en : g.note) + "</em>" : "");
  }

  function paintMap(){
    const host = q("map");
    host.innerHTML = "";
    B.games.forEach(g => {
      B.levels.forEach(lv => {
        const d = g.runs[lv.id].davide.med, k = g.runs[lv.id].kiwi.med;
        const has = (d !== null && d !== undefined) && (k !== null && k !== undefined);
        const pct = has ? (k - d) / d * 100 : null;
        const top = Math.max(d || 0, k || 0, 1);
        const row = document.createElement("div");
        row.className = "maprow" + (g.id === S.game && lv.id === S.level ? " on" : "");
        row.innerHTML = '<div class="g">' + g.short + '<small>' + g.version + '</small></div>'
          + '<div class="l">' + lv.short + '</div>'
          + '<div class="duo"><span class="tr"><span class="fl d" style="width:' + ((d || 0)/top*100) + '%"></span></span><span class="tr"><span class="fl k" style="width:' + ((k || 0)/top*100) + '%"></span></span></div>'
          + '<div class="d ' + (pct === null ? "neu" : (pct >= 0 ? "pos" : "neg")) + '">' + (pct === null ? "—" : ((pct >= 0 ? "+" : "") + pct.toFixed(1).replace(".", U.locale==="it-IT"?",":".") + '%')) + '</div>';
        row.addEventListener("click", () => {
          S.game = g.id; S.level = lv.id;
          buildSegs(); paint();
          document.getElementById("confronto").scrollIntoView({behavior:"smooth", block:"start"});
        });
        host.appendChild(row);
      });
    });
  }

  function paint(){
    buildSegs();
    setBars();
    paintMap();
  }

  // reveal
  const io = new IntersectionObserver(es => {
    es.forEach(e => { if (e.isIntersecting){ e.target.classList.add("in"); io.unobserve(e.target); } });
  }, {threshold:.06});
  document.querySelectorAll(".rv").forEach(x => io.observe(x));

  // meters
  requestAnimationFrame(() => {
    document.querySelectorAll(".meter .fill").forEach(f => { f.style.width = (parseFloat(f.dataset.v) * 10) + "%"; });
  });

  paint();
})();
"""


def settings_html(lang):
    t = T[lang]
    out = []
    for gid, title in (("gow-eday", "Gears of War: E-Day"), ("cp-251", "Cyberpunk 2077 2.51"), ("afop", "Avatar: Frontiers of Pandora")):
        g = SET["games"].get(gid, {})
        if g.get("pending"):
            out.append('<div class="setpanel"><h3>' + title + '</h3><p class="hint">' + t["set_pending"] + '</p></div>')
            continue
        rows = "".join('<div class="r"><div class="k">' + str(k) + '</div><div class="v">' + str(v) + '</div></div>' for k, v in g["rows"])
        out.append('<div class="setpanel"><h3>' + title + '</h3>'
                   '<div class="src">' + t["set_src"].format(f=g["file"]) + '</div>'
                   '<div class="kv">' + rows + '</div>'
                   '<div class="src"><a href="' + g["raw"] + '">' + t["set_raw"] + '</a></div></div>')
    out.append('<p class="hint" style="grid-column:1/-1">' + SET["note_" + lang] + '</p>')
    return "\n".join(out)


def thr(v, lang="it"):
    txt = ("%.0f" % v) if abs(v - round(v)) < 0.05 else ("%+.1f" % v if v > 0 else "%.1f" % v)
    txt = txt.replace("-", "\u2212")
    return txt.replace(".", ",") if lang == "it" else txt


def page(lang):
    t = T[lang]
    f = F[lang]
    w = (lambda v, dec=2: f(v, dec))
    other = "en" if lang == "it" else "it"

    kpi = f"""
    <div class="kpis rv">
      <div class="kpi"><div class="lab">{t['kpi1l']}</div><div class="v">{len(med_rows)}</div><div class="sub">{t['kpi1s'].format(n=len(med_rows))}</div></div>
      <div class="kpi"><div class="lab">{t['kpi2l']}</div><div class="v" style="color:#64d2ff">{w(mean_d)}<u>FPS</u></div><div class="sub">{t['kpi2s'].format(n=len(med_rows))}</div></div>
      <div class="kpi"><div class="lab">{t['kpi3l']}</div><div class="v" style="color:#ffb340">{w(mean_k)}<u>FPS</u></div><div class="sub">{t['kpi3s'].format(n=len(med_rows))}</div></div>
      <div class="kpi"><div class="lab">{t['kpi4l']}</div><div class="v">{fmtx(median_pct, lang)}</div><div class="sub">{t['kpi4s'].format(m=fmtx(mean_pct, lang), w=wins_k, n=len(med_rows))}</div></div>
    </div>"""

    analysis_cards = f"""
    <div class="grid2 rv">
      <div class="acard" style="grid-column:1/-1">
        <div class="big" style="color:#64d2ff">{w(gpu_lim_min,1)}–{w(gpu_lim_max,1)}%</div>
        <h3>{t['c1t']}</h3>
        <p>{t['c1p'].format(glmin=w(gpu_lim_min,1), glmax=w(gpu_lim_max,1), cpu_k=w(cpu_g_km,1), cpu_d=w(cpu_g_dm,1), cpu_pct=fmtx(cpu_g_pct, lang))}</p>
      </div>
      <div class="acard">
        <h3>{t['c2t']}</h3>
        <p>{t['c2p'].format(afop=fmtx(afop_mean_pct, lang), afop_dlaa=fmtx(afop_pct[0], lang), afop_q=fmtx(afop_pct[1], lang), afop_p=fmtx(afop_pct[2], lang), qrk=w(afop_q_ratio_k), qrd=w(afop_q_ratio_d), sc_k=w(afop_scale_k), sc_d=w(afop_scale_d))}</p>
      </div>
      <div class="acard">
        <h3>{t['c3t']}</h3>
        <p>{t['c3p'].format(k_dlaa=w(cp251_k['dlaa']['kiwi']['med']), k_perf=w(cp251_k['perf']['kiwi']['med']), sc_km=w(scale_k), d_dlaa=w(cp251_k['dlaa']['davide']['med']), d_perf=w(cp251_k['perf']['davide']['med']), sc_dm=w(scale_d))}</p>
      </div>
    </div>"""

    meter_labels = {"g4k": t['m_g4k'], "worst": t['m_worst'], "cpug": t['m_gcpu'], "mt": t['m_mt'], "eff": t['m_eff'], "cache": t['m_cache']}
    meters = "".join(
        f'<div class="meter"><div class="n">{meter_labels[k]}</div>'
        f'<div class="track"><div class="fill" data-v="{v}"></div></div>'
        f'<div class="num">{w(v,1)}</div></div>'
        for k, v in RATINGS
    )
    ok_li = "".join(f"<li>{x.format(cpu_k=w(cpu_g_km,1), cpu_d=w(cpu_g_dm,1))}</li>" for x in t['v_ok'])
    no_li = "".join(f"<li>{x}</li>" for x in t['v_no'])
    next_li = "".join(f"<li>{x}</li>" for x in t['v_next'])
    mth_li = "".join(f"<li>{x}</li>" for x in t['mth'])

    data_js = json.dumps(B, ensure_ascii=False)
    ui = {
        "locale": t["locale"], "nd": t["nd"], "who_d": t["who_d"], "who_k": t["who_k"],
        "fps": t["fps"], "res_label": t["res_label"], "opt_min": t["opt_min"], "opt_med": t["opt_med"],
        "opt_max": t["opt_max"], "delta_label": t["delta_label"], "nd_note": t["nd_note"],
        "trio_min": t["trio_min"], "trio_med": t["trio_med"], "trio_max": t["trio_max"],
        "internal": t["internal"], "gpu_limited": t["gpu_limited"], "frames": t["frames"],
    }

    nav_labels = t["nav"]
    html = f"""<!doctype html>
<html lang="{t['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{t['title']}</title>
<meta name="description" content="{t['desc']}">
<meta property="og:title" content="{t['title']}">
<meta property="og:description" content="{t['desc']}">
<meta property="og:type" content="article">
<meta name="theme-color" content="#050507">
<style>{CSS}</style>
</head>
<body>
<nav class="top"><div class="inner">
  <a class="brand" href="./"><i></i>{t['brand']}</a>
  <div class="links">
    <a href="#confronto">{nav_labels[0]}</a>
    <a href="#analisi">{nav_labels[1]}</a>
    <a href="#verdetto">{nav_labels[2]}</a>
    <a href="#metodo">{nav_labels[3]}</a>
    <a href="#impostazioni">{nav_labels[4]}</a>
  </div>
  <div class="lang">
    <a href="index.html" class="{'on' if lang=='it' else ''}">IT</a>
    <a href="en.html" class="{'on' if lang=='en' else ''}">EN</a>
  </div>
</div></nav>

<header class="hero"><div class="wrap">
  <span class="eyebrow"><i></i>{t['eyebrow']}</span>
  <h1><span class="grad">{t['h1a']}</span> <span class="vs">{t['h1vs']}</span> <span class="grad">{t['h1b']}</span>
    <em>{t['h1em']}</em></h1>
  <p class="lede">{t['lede']}</p>
  {kpi}
</div></header>

<main>
<section id="confronto" class="sec"><div class="wrap">
  <h2><span class="num">01</span>{t['s1']}</h2>
  <p class="dek">{t['s1dek']}</p>
  <div class="panel rv">
    <div class="controls">
      <div class="ctrl"><label>{t['l_game']}</label><div class="seg" id="segGame"></div></div>
      <div class="ctrl"><label>{t['l_res']}</label><div class="seg" id="segRes"></div></div>
      <div class="ctrl"><label>{t['l_dlss']}</label><div class="seg" id="segLevel"></div></div>
      <div class="ctrl"><label>{t['l_metric']}</label><div class="seg" id="segMetric"></div></div>
    </div>
    <div class="duel">
      <div class="row">
        <div class="who">{t['who_d']}<small>{t['who_d_cpu']}</small></div>
        <div class="barwrap"><div class="bar dav" id="barDav"></div></div>
        <div class="val" id="valDav"></div>
      </div>
      <div class="row">
        <div class="who">{t['who_k']}<small>{t['who_k_cpu']}</small></div>
        <div class="barwrap"><div class="bar kiw" id="barKiw"></div></div>
        <div class="val" id="valKiw"></div>
      </div>
    </div>
    <div class="deltaline">
      <span class="lbl" id="gapTxt"></span>
      <span class="pill neu" id="pill"></span>
    </div>
    <div class="trio" id="trio"></div>
    <p class="hint" id="hint"></p>
    <p class="hint" id="facts"></p>
  </div>

  <div class="panel rv">
    <div class="maphead"><div>{t['l_game']}</div><div>{t['l_dlss']}</div><div class="x"></div><div class="r">Δ</div></div>
    <div id="map"></div>
    <p class="hint" style="margin-top:14px">{t['map_leg']}</p>
  </div>
</div></section>

<section id="analisi" class="sec"><div class="wrap">
  <h2><span class="num">02</span>{t['s2']}</h2>
  <p class="dek">{t['s2dek']}</p>
  {analysis_cards}
</div></section>

<section id="verdetto" class="sec"><div class="wrap">
  <h2><span class="num">03</span>{t['s3']}</h2>
  <p class="dek">{t['s3dek']}</p>
  <div class="panel rv">
    <div class="vtop">
      <div>
        <div class="scorelab">{t['score_lab']} · {t['score_ref']}</div>
        <div class="score">{w(overall,1)}<u>/10</u></div>
      </div>
      <div>
        <p class="scoretxt">{t['score_txt']}</p>
        <div class="meters" style="margin-top:20px">{meters}</div>
        <p class="scorenote">{t['score_note']}</p>
      </div>
    </div>
  </div>
  <div class="thresh rv">
    <div class="thr-eye">{t['thr_eye']}</div>
    <div class="thr-big">{t['thr_big']}</div>
    <p class="thr-sub">{t['thr_sub']}</p>
    <div class="thr-row">
      <div><span>{t['thr_min']}</span><b>{thr(GAP_MIN, lang)} FPS</b><em>{t['thr_range'].format(lo=thr(GAP_MIN_LO, lang), hi=thr(GAP_MIN_HI, lang))}</em></div>
      <div><span>{t['thr_med']}</span><b>{thr(GAP_MED, lang)} FPS</b><em>{t['thr_range'].format(lo=thr(GAP_LO, lang), hi=thr(GAP_HI, lang))}</em></div>
      <div><span>{t['thr_max']}</span><b>{thr(GAP_MAX, lang)} FPS</b><em>{t['thr_range'].format(lo=thr(GAP_MAX_LO, lang), hi=thr(GAP_MAX_HI, lang))}</em></div>
    </div>
  </div>
  <div class="paradox rv">
    <div class="par-eye">{t['par_eye']}</div>
    <h3>{t['par_t']}</h3>
    <p>{t['par_p']}</p>
  </div>
  <div class="cols2 rv" style="margin-top:16px">
    <div class="vlist ok"><h4>{t['v_ok_t']}</h4><ul>{ok_li}</ul></div>
    <div class="vlist no"><h4>{t['v_no_t']}</h4><ul>{no_li}</ul></div>
  </div>
  <div class="next rv" style="margin-top:16px">
    <h4>{t['v_next_t']}</h4>
    <ul>{next_li}</ul>
  </div>
</div></section>

<section id="metodo" class="sec"><div class="wrap">
  <h2><span class="num">04</span>{t['s4']}</h2>
  <p class="dek">{t['s4dek']}</p>
  <div class="panel rv"><ul class="mth">{mth_li}</ul></div>
</div></section>

<section id="impostazioni" class="sec"><div class="wrap">
  <h2><span class="num">05</span>{t['s5']}</h2>
  <p class="dek">{t['s5dek']}</p>
  <div class="grid2 rv">{settings_html(lang)}</div>
</div></section>
</main>

<footer><div class="inner">
  <div>{t['f_left']} <a href="https://github.com/{REPO}" target="_blank" rel="noopener">github.com/{REPO}</a></div>
  <div>{t['f_right']}</div>
</div></footer>

<script>window.BENCH = {data_js};</script>
<script>window.UI = {json.dumps(ui, ensure_ascii=False)};</script>
<script>{JS}</script>
</body>
</html>"""
    return html


for lang, fn in (("it", "index.html"), ("en", "en.html")):
    out = os.path.join(ROOT, fn)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(page(lang))
    print("wrote", fn, os.path.getsize(out), "bytes")
