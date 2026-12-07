# -*- coding: utf-8 -*-
"""
sonda_fei.py  ·  versione 0.2 (07/12/2026)  ·  Progetto LA28 di Gualtiero
=========================================================================

COSA FA (in parole semplici)
----------------------------
È uno script di PROVA ("sonda"), non ancora l'agente vero.

La versione 0.1 ha dimostrato (rapporto del 07/12/2026) che il database
FEI (data.fei.org) BLOCCA i server di GitHub con DataDome (errore 403 e
captcha su tutte le 8 richieste). Gualtiero ha scelto il piano B2: leggere
i risultati dai siti dei CRONOMETRISTI, gara per gara.

Questa versione 0.2 controlla se i cronometristi trovati il 07/12/2026
rispondono ai server di GitHub:

  1. Longines Timing / Hippodata  (calendario JSON + pagine dei risultati)
     → Coppa del Mondo (tappe e Finali), League of Nations, Europei di
       salto 2025, Mondiali di Aachen 2026, Luhmühlen;
  2. SCG Visual                   (CHIO Aachen, Dutch Masters)
  3. World Sport Timing           (CHI Ginevra e varie gare francesi)
  4. sito di Badminton            (completo 5 stelle)

Per ogni pagina dice: codice di risposta, dimensione, se sembra un blocco
anti-robot, se la pagina è intera e se contiene il nome atteso (il
vincitore verificato dal browser). Salva tutte le pagine nella cartella
pagine/ (servono nella sessione 2 per scrivere i lettori definitivi).

NON scrive in Notion e NON prova ad aggirare blocchi: si presenta con un
nome chiaro (User-Agent) e fa 1 richiesta ogni 2 secondi.
Regola del progetto (README §4 punto 5): se un sito blocca, non si aggira.
"""

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import requests

# ---------------------------------------------------------------------------
# 1. IMPOSTAZIONI
# ---------------------------------------------------------------------------

VERSIONE = "0.2"

# Nome con cui lo script si presenta (onesto: non finge di essere un browser)
USER_AGENT = ("LA28-agente-equestrian/" + VERSIONE +
              " (progetto personale non commerciale; github.com/vier80)")

PAUSA = 2.0          # secondi di attesa tra una richiesta e l'altra (cortesia)
TIMEOUT = 40         # secondi massimi di attesa per una risposta
CARTELLA_PAGINE = "pagine"

# Le prove: (fornitore, descrizione, indirizzo, testo atteso nella pagina).
# Tutte verificate dal browser dell'app il 07/12/2026.
PROVE = [
    # --- 1. Longines Timing / Hippodata ---
    ("Longines/Hippodata", "Calendario 2025 (JSON: elenco delle gare)",
     "https://results.hippo-server.net/api/jsonGetCalendar.php?year=2025&tz=Europe%2FRome",
     "World Cup"),
    ("Longines/Hippodata", "Finale Coppa del Mondo Basilea 2025: programma",
     "https://results.hippodata.de/2025/2536/html/en/longinestiming/index.html",
     "resultlist_08"),
    ("Longines/Hippodata", "Finale CdM salto 2025, Final II (vince Fuchs)",
     "https://results.hippodata.de/2025/2536/html/en/longinestiming/resultlist_08.html",
     "data-rider-fei-id=\"10030545\""),
    ("Longines/Hippodata", "Finale CdM dressage 2025, Grand Prix (vince Fry)",
     "https://results.hippodata.de/2025/2536/html/en/longinestiming/resultlist_D07.html",
     "Glamourdale"),
    ("Longines/Hippodata", "Luhmühlen CCI5*-L 2025, classifica finale (vince Canter)",
     "https://results.hippodata.de/2025/2571/html/en/longinestiming/resultlist_01S.html",
     "CANTER"),
    # --- 2. SCG Visual ---
    ("SCG Visual", "CHIO Aachen 2025, Rolex Grand Prix S18 (vince Fuchs)",
     "https://data.chioaachen.de/en/show/2025/aachen/competition/S18/result/",
     "Martin Fuchs"),
    ("SCG Visual", "Dutch Masters 2026, programma",
     "https://result.scgvisual.com/en/show/2026/den-bosch/schedule/",
     "result"),
    # --- 3. World Sport Timing ---
    ("World Sport Timing", "CHI Ginevra 2025, una prova a squadre",
     "https://results.worldsporttiming.com/2025/chi-de-geneve/competition/104/result",
     "JAPPELOUP"),
    # --- 4. Sito dell'organizzatore ---
    ("Badminton", "Badminton 2026, classifica finale (vince Canter)",
     "https://www.badminton-horse.co.uk/final-results-2026/",
     "ROSALIND CANTER"),
]

# Righe del rapporto: le accumuliamo qui e le scriviamo alla fine
rapporto = []


def scrivi(testo=""):
    """Stampa una riga a schermo (log di GitHub) e la aggiunge al rapporto."""
    print(testo, flush=True)
    rapporto.append(testo)


# ---------------------------------------------------------------------------
# 2. DOWNLOAD CON DIAGNOSI
# ---------------------------------------------------------------------------

sessione = requests.Session()
sessione.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/json",
    "Accept-Language": "en",
})

conteggio_richieste = 0


def segnali_di_blocco(risposta):
    """
    Cerca i segni tipici dei sistemi anti-robot (DataDome, Cloudflare...).
    Restituisce un elenco di frasi; vuoto = nessun segnale.
    """
    testo = (risposta.text or "")[:20000].lower()
    intestazioni = {k.lower(): v.lower() for k, v in risposta.headers.items()}
    segnali = []
    if "x-datadome" in intestazioni or "datadome" in intestazioni.get("set-cookie", ""):
        segnali.append("DataDome")
    if "captcha-delivery.com" in testo or "g-recaptcha" in testo:
        segnali.append("captcha")
    if intestazioni.get("server", "").startswith("cloudflare") and risposta.status_code in (403, 503):
        segnali.append("Cloudflare")
    if "just a moment" in testo and "cloudflare" in testo:
        segnali.append("pagina di attesa Cloudflare")
    return segnali


def scarica(url):
    """
    Scarica una pagina dopo PAUSA secondi.
    Restituisce la risposta (oppure None se c'è un errore di rete).
    """
    global conteggio_richieste
    time.sleep(PAUSA)
    conteggio_richieste += 1
    try:
        r = sessione.get(url, timeout=TIMEOUT)
    except requests.RequestException as errore:
        scrivi(f"   ✗ errore di rete: {errore}")
        return None
    # Alcune pagine non dichiarano la codifica: le leggiamo come UTF-8
    if "charset" not in r.headers.get("Content-Type", "").lower():
        r.encoding = "utf-8"
    return r


def nome_file(numero, url):
    """Nome semplice per salvare la pagina: numero + sito."""
    sito = urlparse(url).netloc.replace("www.", "").split(".")[0]
    estensione = "json" if "json" in url.lower() else "html"
    return f"{numero:02d}_{sito}.{estensione}"


# ---------------------------------------------------------------------------
# 3. LE PROVE
# ---------------------------------------------------------------------------

def prova_robots(siti):
    """Legge robots.txt di ogni sito (le regole per i robot)."""
    scrivi("1) robots.txt dei siti (regole per i robot)")
    for sito in siti:
        url = f"https://{sito}/robots.txt"
        r = scarica(url)
        if r is None:
            continue
        stato = f"codice {r.status_code}"
        if r.status_code == 200 and "<html" not in r.text[:300].lower():
            # Mostriamo solo le righe Disallow più importanti
            regole = [l.strip() for l in r.text.splitlines()
                      if l.lower().startswith(("user-agent", "disallow", "crawl-delay"))][:8]
            scrivi(f" · {sito}: {stato} · " + (" | ".join(regole) if regole else "nessuna regola"))
        else:
            scrivi(f" · {sito}: {stato} (nessun robots.txt utilizzabile)")
    scrivi()


def prova_pagine():
    """Scarica ogni pagina di PROVE e dice se è arrivata intera e giusta."""
    scrivi("2) Pagine dei risultati")
    esiti = {}      # fornitore → [vero/falso per ogni pagina]
    for numero, (fornitore, descrizione, url, atteso) in enumerate(PROVE, start=1):
        scrivi(f" · [{fornitore}] {descrizione}")
        r = scarica(url)
        ok = False
        if r is not None:
            segnali = segnali_di_blocco(r)
            testo = r.text or ""
            trovato = atteso.lower() in testo.lower()
            intera = (testo.rstrip().lower().endswith("</html>")
                      or testo.lstrip().startswith(("[", "{")))
            scrivi(f"   → codice {r.status_code} · {len(testo):,} caratteri · "
                   f"pagina intera: {'sì' if intera else 'NO'} · "
                   f"«{atteso}» trovato: {'sì' if trovato else 'NO'}"
                   + (f" · BLOCCO: {', '.join(segnali)}" if segnali else ""))
            if r.url != url:
                scrivi(f"   (reindirizzata a {r.url})")
            # Per il calendario JSON contiamo le gare e mostriamo le più importanti
            if url.endswith("Rome") or "jsonGetCalendar" in url:
                try:
                    gare = list(json.loads(testo).values())
                    scrivi(f"   gare nel calendario 2025: {len(gare)}")
                    for g in gare:
                        if re.search(r"W Final|LLN Final|CH-EU|CH-M", g.get("description") or ""):
                            scrivi(f"     · id {g['id']} {g['start_date']} {g['city']}: "
                                   f"{(g.get('description') or '')[:50]}")
                except (ValueError, AttributeError) as errore:
                    scrivi(f"   ✗ JSON non leggibile: {errore}")
                    trovato = False
            os.makedirs(CARTELLA_PAGINE, exist_ok=True)
            with open(os.path.join(CARTELLA_PAGINE, nome_file(numero, url)), "w", encoding="utf-8") as f:
                f.write(testo)
            ok = r.status_code == 200 and trovato and not segnali
        esiti.setdefault(fornitore, []).append(ok)
    scrivi()
    return esiti


# ---------------------------------------------------------------------------
# 4. PROGRAMMA PRINCIPALE
# ---------------------------------------------------------------------------

def main():
    scrivi(f"SONDA CRONOMETRISTI {VERSIONE} · {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")
    scrivi(f"User-Agent: {USER_AGENT}")
    scrivi("=" * 70)
    scrivi()

    siti = sorted({urlparse(url).netloc for _, _, url, _ in PROVE})
    prova_robots(siti)
    esiti = prova_pagine()

    scrivi("=" * 70)
    scrivi(f"Richieste fatte: {conteggio_richieste}")
    scrivi("VERDETTO PER FORNITORE:")
    for fornitore, lista in esiti.items():
        riuscite = sum(lista)
        if riuscite == len(lista):
            verdetto = "RISPONDE ✓"
        elif riuscite > 0:
            verdetto = "PARZIALE (leggere le righe sopra)"
        else:
            verdetto = "BLOCCA o NON TROVA ✗"
        scrivi(f" · {fornitore}: {riuscite} su {len(lista)} pagine giuste → {verdetto}")

    with open("rapporto_sonda.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(rapporto) + "\n")
    # Lo script finisce sempre «verde»: è una diagnosi, il risultato è nel rapporto
    return 0


if __name__ == "__main__":
    sys.exit(main())
