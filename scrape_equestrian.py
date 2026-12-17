#!/usr/bin/env python3
"""Agente Equestrian – risultati di dressage, completo e salto (cronometristi) -> Notion (scheda 70)

Versione 0.6 (17/12/2026): altri PDF a squadre (lettori_equestrian.py 0.6)
  - Nuovi fornitori in gare_extra.csv: SCG_PDF (Aquisgrana 2025, dressage a squadre), WST_PDF
    (Spruce Meadows 2026, Nations Cup) e BLENHEIM_PDF (Europei di completo 2025 a squadre).
  - L'«indirizzo» di gare_extra.csv può essere anche un FILE del repository (es. pdf/blenheim_2025.pdf):
    serve per i PDF di cui non si conosce il link. In Notion, come «Fonte», va il link al file su GitHub.
  - Cronometrista in Notion: SCG_PDF → SCG, WST_PDF → WST, BLENHEIM_PDF → Blenheim (opzione nuova).
-------------------------------------

Versione 0.5 (14/12/2026): classifiche a squadre che esistono SOLO in PDF
  - Nuovo fornitore LONGINES_PDF in gare_extra.csv: l'agente scarica il PDF (byte, non testo)
    e lo legge con leggi_longines_pdf() di lettori_equestrian.py 0.5 (libreria pdfplumber).
    Primo caso: Mondiali 2026 di salto a squadre (wc26_results_team_championship_final.pdf).
  - Nel PDF a volte il nome della nazione, di un cavaliere o di un cavallo è un'immagine e manca:
    l'agente lo completa con i binomi già letti nello stesso lancio (stesso ID FEI del cavallo,
    oppure stesso cavaliere), cioè dalle classifiche HTML dello stesso campionato.
  - Squadre eliminate (totale «EL»): Stato = EL e Posizione vuota.
-------------------------------------

Versione 0.4 (08/12/2026, dopo il controllo di Gualtiero sul database Notion)
-------------------------------------
  - Nuovi cronometristi nel file gare_extra.csv: RECHENSTELLE (completo: Burghley, Luhmühlen 2026,
    Maryland 2025, Mondiali 2026 individuale e a squadre) e STARTBOX (Kentucky).
  - Nuove righe in gare_extra.csv: Rolex Grand Slam (Dutch Masters 2025-2026, Aquisgrana 2026,
    Spruce Meadows 2025-2026, Ginevra 2026), Aquisgrana 2025 (dressage CDIO5* e Nations Cup di salto,
    individuale e a squadre), Coppa del Mondo di dressage di 's-Hertogenbosch, completo 5 stelle
    (Burghley, Pau, Badminton 2025, Kentucky 2026, Maryland 2025, Luhmühlen 2026).
  - gare_extra.csv ha una colonna in più, facoltativa: «controllo» = testo che DEVE esserci nella
    pagina; se manca la classifica si salta (serve per le pagine «live» riusate da una gara all'altra).
  - Il punteggio finale lo può indicare il lettore (Badminton: il totale, non più il tempo).
  - I due nuovi cronometristi sono contati anche nella lettura degli ID già presenti in Notion.

Versione 0.3 (07/12/2026, dopo la seconda prova su GitHub: 111 classifiche, 3.632 righe, 0 errori)
-------------------------------------
  - Escluse anche le prove con regolamento nazionale USA («USEF», es. Ocala «$40,000 Hampton Green
    Farm Grand Prix»).
  - Lettori 0.3: posizioni delle squadre a medaglia senza numero (Mondiali 2026, dressage a squadre).

Versione 0.2 (07/12/2026, dopo la prima prova su GitHub: 164 classifiche, 5.322 righe, 0 errori)
-------------------------------------
Novità della 0.2
  - Escluse le prove nazionali, pony, giovani, categorie 1-4 stelle, altezze 1,40-1,45 m e le
    QUALIFICAZIONI al Grand Prix (es. «Grand Prix Qualifier», «qualification for…»): la prova a vuoto
    ne aveva prese molte (Bordeaux «Super As Poney», «Championnat», Lione «Top 10», «Grand National FFE»,
    Mechelen «CSIYJ», Toronto «Royal 2* Grand Prix», Helsinki «CSI 1*»…). Esclusi anche i numeri di
    prova che iniziano con N (nazionali) o P (pony).
  - Dressage solo nelle gare con una categoria internazionale di dressage (CDI-W, CDIO, CDI5*,
    campionati, finali) oppure con prove di Coppa del Mondo nel programma (es. Toronto); niente
    dressage nazionale (Oslo «Nat. Dressur») o di categoria minore (Helsinki CDI3*).
  - Completo: corretto un errore della 0.1 che non trovava la classifica finale di Luhmühlen
    (il numero «01S» si controllava insieme al nome della prova).
  - Lettori 0.2: posizioni dei campionati senza numero, squadre del dressage, premi tolti, stati in sigla.

Versione 0.1 (07/12/2026, sessione 2)
-------------------------------------
Il database ufficiale FEI (data.fei.org) blocca i server di GitHub (DataDome, sonda 0.1): per decisione
di Gualtiero (piano B2) i risultati si leggono dai siti dei CRONOMETRISTI, tutti verificati da GitHub
con la sonda 0.2 il 07/12/2026:
  - Longines Timing / Hippodata: le gare si trovano DA SOLE nel calendario JSON
        https://results.hippo-server.net/api/jsonGetCalendar.php?year=AAAA&tz=Europe%2FRome
    (Coppa del Mondo e Finali, League of Nations, Europei, Mondiali, CCI5*-L...);
  - SCG Visual, World Sport Timing, sito di Badminton, Rechenstelle, StartBox: le gare sono elencate a mano nel file
    gare_extra.csv (una riga per prova). Per aggiungere una gara mancante basta una riga nuova.
La lettura delle pagine HTML è nel file lettori_equestrian.py (versione 0.1).

Cosa scrive (database Notion "🐎 Agente Equestrian", creato da Claude il 07/12/2026)
  - UNA RIGA PER BINOMIO (cavaliere + cavallo) E PER PROVA, con posizione, stato (RT, EL...) e punteggio;
  - UNA RIGA PER SQUADRA nelle prove a squadre, con i binomi nel campo "Componenti".
  Scrive solo righe NUOVE (chiave "ID univoco"): nessuna modifica e nessuna cancellazione (README regola 10).

Prove tenute (decisioni di Gualtiero del 07/12/2026, scheda 70 §2)
  - solo Grand Prix, Nations Cup, Coppa del Mondo e campionati; per il Grand Slam solo il Rolex Grand Prix;
  - completo: CCI5*-L, campionati e Nations Cup; dressage: Grand Prix, Grand Prix Special e Freestyle;
  - dal 1/1/2025.

Variabili (Secrets del repository): NOTION_TOKEN, NOTION_DATABASE_ID.
DRY_RUN=true (predefinito) = solo prova: legge Notion se può, NON scrive, e salva prova_equestrian.csv
e rapporto_equestrian.txt.
Facoltative: DATA_INIZIO (AAAA-MM-GG), SOLO_GARA (id Longines o pezzo del nome, es. 2536 oppure basel),
SALVA_PAGINE=true (salva le pagine lette nella cartella pagine/, per controllo), TEMPO_MAX_MINUTI.

Uso
---
  DRY_RUN=true  python scrape_equestrian.py          prova
  DRY_RUN=false python scrape_equestrian.py          scrittura su Notion
  SOLO_GARA=2536 python scrape_equestrian.py         una sola gara (Finale di Coppa del Mondo 2025)
"""
import csv
import os
from html import unescape
import re
import sys
import time
import unicodedata
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup

from lettori_equestrian import LETTORI, pulisci

CARTELLA = Path(__file__).resolve().parent
AVVIO = time.monotonic()
VERSIONE = "0.6"

# ====================================================================== IMPOSTAZIONI
DATA_INIZIO = os.getenv("DATA_INIZIO", "").strip() or "2025-01-01"
# Se nel campo si scrive anche il nome del campo («solo_gara = 2536») o le virgolette, li tolgo
# (errore già capitato con taekwondo e shooting, README §5).
SOLO_GARA = re.sub(r"^\s*solo_gara\s*[=:]\s*", "", os.getenv("SOLO_GARA", ""), flags=re.I)
SOLO_GARA = SOLO_GARA.strip().strip("'\"").strip().lower()
SALVA_PAGINE = os.getenv("SALVA_PAGINE", "false").strip().lower() == "true"
PAUSA = 1.0                         # secondi tra una richiesta e l'altra ai siti (cortesia)
PAUSA_NOTION = 0.35                 # secondi tra una scrittura e l'altra su Notion
TEMPO_MAX_MINUTI = float(os.getenv("TEMPO_MAX_MINUTI", "").strip() or 330)

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "").strip()
_grezzo = os.getenv("NOTION_DATABASE_ID", "").strip().replace("-", "")
_trovato = re.search(r"[0-9a-fA-F]{32}", _grezzo)
DATABASE_ID = _trovato.group(0) if _trovato else _grezzo
DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() != "false"

INTESTAZIONI = {
    # Ci presentiamo per quello che siamo: un piccolo agente non commerciale del progetto LA28.
    "User-Agent": f"LA28-agente-equestrian/{VERSIONE} (progetto personale non commerciale; github.com/vier80)",
    "Accept": "text/html,application/json",
    "Accept-Language": "en",
}
NOTION_HEADERS = {
    "Authorization": f"Bearer {NOTION_TOKEN}",
    "Notion-Version": "2022-06-28",            # stessa versione degli altri agenti
    "Content-Type": "application/json",
}

CALENDARIO = "https://results.hippo-server.net/api/jsonGetCalendar.php?year={anno}&tz=Europe%2FRome"
PROGRAMMA = "https://results.hippodata.de/{anno}/{id}/html/en/longinestiming/index.html"

# Nomi ESATTI delle colonne del db "🐎 Agente Equestrian" (creato da Claude il 07/12/2026, scheda 70 §7)
COLONNE = {
    "titolo": "Riga", "cavaliere": "Cavaliere", "noc": "NOC", "id_fei": "ID FEI",
    "cavallo": "Cavallo", "id_cavallo": "ID cavallo", "componenti": "Componenti",
    "disciplina": "Disciplina", "tipo": "Tipo", "prova": "Prova", "torneo": "Torneo",
    "livello": "Livello", "posizione": "Posizione", "stato": "Stato", "punteggio": "Punteggio",
    "dettaglio": "Dettaglio", "data": "Data", "fonte": "Fonte", "cronometrista": "Cronometrista",
    "uid": "ID univoco",
}

# ---------------------------------------------------------------------- SCELTA DELLE GARE LONGINES
# Una gara del calendario si legge se la sua descrizione (codici FEI) contiene uno di questi codici.
# CSI5*-W = tappa di Coppa del Mondo di salto di livello 5 stelle (le CSI2/3/4*-W sono escluse);
# CDI-W = tappa di Coppa del Mondo di dressage; LLN = Longines League of Nations (Nations Cup di salto);
# CH-EU / CH-M = Europei / Mondiali (S salto, D dressage, C completo); CCI5*-L = completo 5 stelle.
CODICI_GARA = re.compile(r"CSI-?W Final|CDI-?W Final|CSI5\*-W|CDI-?W\b|CSIO5\*-LLN|LLN Final|CDIO5\*"
                         r"|CH-EU-[SDC]\b|CH-M-[SDC]\b|CCI5\*-L", re.I)

# Dentro una gara: quali prove tenere (blocchi del programma, per disciplina).
NOMI_SALTO = re.compile(r"World Cup|Nations|League of Nations|Grand Prix|World Championship|European Championship", re.I)
NOMI_DRESSAGE = re.compile(r"Grand Prix|World Championship|European Championship|Team Fin", re.I)
NOMI_COMPLETO = re.compile(r"CCI5|World Championship|European Championship|Nations", re.I)
# Parole che escludono una prova (giovani cavalieri, cavalli giovani, amatori, categorie minori...)
ESCLUSE = re.compile(r"U ?25|16-25|Young|YH|Amateur|Junior|Children|Pony|Poney|Training|Inspection|Stiftung"
                     r"|Intermediate|Prix St|Para |CSI ?[1-4]\*|CDI ?[1-4]\*|CSIU|CDIU|CSIAm|CSIJ|CSICh|CSIP\b"
                     r"|CSIY|CDIY|CDIJ|CCI4|Curent|Current|after Dressage|after Cross"
                     # 0.2: nazionali, qualificazioni, categorie minori e altezze sotto 1,50 m
                     # («National» solo come parola intera: non deve escludere «International»)
                     r"|\bNat\.|\bNational\b|Championnat|FFE|USEF|Top 10"
                     r"|(?<![\d.])[1-4] ?\*|1[.,][0-4]\d ?m\b", re.I)
# 0.2: qualificazioni al Grand Prix escluse, TRANNE nei campionati (le loro prove possono chiamarsi
# «qualification», es. le prove a squadre degli Europei e dei Mondiali)
QUALIFICAZIONI = re.compile(r"Qualif|qualification", re.I)
# 0.2: i numeri di prova che iniziano con N (nazionali) o P (pony) si saltano (es. Bordeaux N4A, P2)
NUMERI_ESCLUSI = re.compile(r"^[NP]\d", re.I)
# 0.2: il dressage si legge solo se la gara ha una categoria internazionale di dressage...
CODICI_DRESSAGE = re.compile(r"CDI-?W|CDIO|CDI5|CH-EU-D|CH-M-D|W Final", re.I)
# ...oppure se nel programma ci sono prove di Coppa del Mondo o Nations Cup di dressage
PROVE_DRESSAGE_INT = re.compile(r"World Cup|CDI-?W|CDIO|CDI5|Nations Cup|Championship", re.I)


def log(testo=""):
    """Stampa a video e conserva la riga per rapporto_equestrian.txt."""
    print(testo, flush=True)
    _righe_log.append(str(testo))


_righe_log = []


def minuti():
    return (time.monotonic() - AVVIO) / 60


# ====================================================================== DOWNLOAD
_sessione = requests.Session()
_sessione.headers.update(INTESTAZIONI)
richieste = Counter()                 # ok, errori
pagine_salvate = 0


def pdf_intero(dati):
    """0.5: True se il PDF è arrivato per intero (inizia con %PDF e finisce con %%EOF)."""
    return dati[:5] == b"%PDF-" and b"%%EOF" in dati[-2048:]


def pagina_intera(testo, fornitore):
    """True se la pagina sembra arrivata per intero (lezione della sonda 0.2):
    le pagine Longines finiscono con la data di aggiornamento «gg.mm.aaaa - hh:mm:ss»,
    le altre contengono </html> (Badminton ha un commento DOPO </html>, StartBox spazi e tabulazioni)."""
    coda = testo[-600:]
    if fornitore == "LONGINES":
        return bool(re.search(r"\d{2}\.\d{2}\.\d{4} - \d{2}:\d{2}:\d{2}", coda)) or "</html>" in testo.lower()
    return "</html>" in testo.lower()


def scarica(url, fornitore="LONGINES", json=False):
    """Scarica una pagina; riprova fino a 3 volte (errori di rete, pagine tagliate).
    Restituisce il testo (o i dati JSON) oppure None."""
    global pagine_salvate
    if not url.lower().startswith("http"):
        # 0.6: file del repository (es. «pdf/blenheim_2025.pdf») invece di un indirizzo web
        file = CARTELLA / url
        if not file.exists():
            log(f"    ERRORE: file {url} non trovato nel repository")
            richieste["errori"] += 1
            return None
        dati = file.read_bytes()
        if fornitore.endswith("_PDF") and not pdf_intero(dati):
            log(f"    ERRORE: {url} non è un PDF intero")
            richieste["errori"] += 1
            return None
        richieste["ok"] += 1
        return dati if fornitore.endswith("_PDF") else dati.decode("utf-8", "replace")
    for tentativo in range(3):
        try:
            time.sleep(PAUSA)
            r = _sessione.get(url, timeout=60)
            if r.status_code == 404:
                richieste["404"] += 1
                return None
            r.raise_for_status()
            if "charset" not in r.headers.get("Content-Type", "").lower():
                r.encoding = "utf-8"          # le pagine Longines non dichiarano la codifica
            if json:
                richieste["ok"] += 1
                return r.json()
            if fornitore.endswith("_PDF"):          # 0.5: i PDF si tengono come byte
                if not pdf_intero(r.content):
                    raise ValueError("PDF tagliato o non valido")
                richieste["ok"] += 1
                return r.content
            testo = r.text
            if not pagina_intera(testo, fornitore):
                raise ValueError("pagina tagliata")
            richieste["ok"] += 1
            if SALVA_PAGINE and pagine_salvate < 60:
                (CARTELLA / "pagine").mkdir(exist_ok=True)
                nome = re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("//")[-1])[-90:]
                (CARTELLA / "pagine" / nome).write_text(testo, encoding="utf-8")
                pagine_salvate += 1
            return testo
        except (requests.RequestException, ValueError) as e:
            if tentativo == 2:
                log(f"    ERRORE su {url}: {e}")
            time.sleep(3 + 3 * tentativo)
    richieste["errori"] += 1
    return None


# ====================================================================== CALENDARIO LONGINES
def data_iso(testo):
    """'01.04.2025' -> '2025-04-01' (stringa vuota se la data non si legge)."""
    try:
        return datetime.strptime((testo or "").strip(), "%d.%m.%Y").date().isoformat()
    except ValueError:
        return ""


def gare_longines(inizio, oggi):
    """Gare del calendario Longines da leggere (dal DATA_INIZIO a oggi, con i codici scelti)."""
    scelte, viste = [], 0
    for anno in range(inizio.year, oggi.year + 1):
        dati = scarica(CALENDARIO.format(anno=anno), json=True)
        if dati is None:
            log(f"ATTENZIONE: calendario Longines {anno} non letto.")
            continue
        # Da GitHub arriva una LISTA, dal browser un OGGETTO {"0": ..., "1": ...}: gestisco i due casi
        elenco = list(dati.values()) if isinstance(dati, dict) else list(dati)
        viste += len(elenco)
        for g in elenco:
            inizio_gara, fine_gara = data_iso(g.get("start_date")), data_iso(g.get("end_date"))
            if not inizio_gara or g.get("canceled"):
                continue
            if inizio_gara < inizio.isoformat() or inizio_gara > oggi.isoformat():
                continue
            if SOLO_GARA and SOLO_GARA != str(g.get("id")) and \
                    SOLO_GARA not in f"{g.get('name', '')} {g.get('city', '')}".lower():
                continue
            if not CODICI_GARA.search(g.get("description") or ""):
                continue
            g["_anno"], g["_fine"] = anno, fine_gara or inizio_gara
            scelte.append(g)
    log(f"Calendario Longines: {viste} gare lette, {len(scelte)} con i codici scelti.")
    return scelte


def livello_longines(gara, testo_prova, disciplina):
    """Livello della prova (colonna "Livello")."""
    codici = gara.get("description") or ""
    if re.search(r"CH-M-", codici) and re.search(r"World Championship", testo_prova, re.I):
        return "Campionati del Mondo"
    if re.search(r"CH-EU-", codici) and re.search(r"European Championship|Championship", testo_prova, re.I):
        return "Campionati Europei"
    if re.search(r"CH-M-", codici):
        return "Campionati del Mondo"
    if re.search(r"CH-EU-", codici):
        return "Campionati Europei"
    if re.search(r"World Cup", testo_prova, re.I):
        return "Finale Coppa del Mondo" if re.search(r"W Final", codici) else "Coppa del Mondo"
    if re.search(r"Nations|League of Nations", testo_prova, re.I):
        return "Finale Nations Cup" if re.search(r"LLN Final|NC Final", codici) else "Nations Cup"
    if disciplina == "Eventing":
        return "CCI5*-L"
    return "Grand Prix 5*"


def prove_da_leggere(html_programma, gara):
    """Dal programma di una gara Longines, le prove da tenere: lista di
    (numero, disciplina, testo completo, nome della prova, indirizzo della classifica)."""
    soup = BeautifulSoup(html_programma, "html.parser")
    prove, visti = [], set()
    # 0.2: dressage ammesso? codice della gara, oppure almeno una prova di dressage internazionale
    dressage_ok = bool(CODICI_DRESSAGE.search(gara.get("description") or "")) or any(
        PROVE_DRESSAGE_INT.search(b.get_text(" "))
        for b in soup.find_all("div", class_="hd_disciplin_dressage"))
    for blocco in soup.find_all("div", class_=re.compile(r"^hd_disciplin_")):
        classe = blocco.get("class")[0].replace("hd_disciplin_", "")
        disciplina = {"jumping": "Jumping", "dressage": "Dressage", "eventing": "Eventing"}.get(classe)
        link = blocco.find("a", href=re.compile(r"resultlist_"))
        if disciplina is None or link is None:
            continue                         # volteggio, attacchi, para dressage, blocchi senza classifica
        indirizzo = link["href"]
        if indirizzo in visti:
            continue                         # il programma ripete i blocchi (vista per giorno e vista completa)
        visti.add(indirizzo)
        parti = [pulisci(blocco.find(class_=c).get_text(" ")) for c in
                 ("hd_cl_numbers", "hd_cl_sponsor", "hd_cl_name", "hd_cl_text") if blocco.find(class_=c)]
        numero = parti[0] if parti else ""
        testo = " · ".join(p for p in parti[1:] if p)          # testo completo: serve per la scelta
        nome_prova = " · ".join(p for p in parti[1:3] if p)    # sponsor + nome: va nella colonna Prova
        if ESCLUSE.search(testo) or NUMERI_ESCLUSI.search(numero):
            continue
        if QUALIFICAZIONI.search(testo) and not re.search(r"Championship", testo, re.I):
            continue
        if disciplina == "Dressage" and not dressage_ok:
            continue
        if disciplina == "Jumping" and not NOMI_SALTO.search(testo):
            continue
        if disciplina == "Dressage" and not NOMI_DRESSAGE.search(testo):
            continue
        if disciplina == "Eventing":
            # del completo si tiene solo la classifica finale (numero che finisce con S = salto, ultima prova)
            # 0.2: il numero (es. «01S») si controlla da solo: nella 0.1 si controllava insieme al
            # nome e la classifica finale di Luhmühlen non veniva trovata
            if not (NOMI_COMPLETO.search(testo) and (numero.upper().endswith("S") or "Final" in testo)):
                continue
        prove.append((numero, disciplina, testo, nome_prova, indirizzo))
    return prove


# ====================================================================== RIGHE PER NOTION
def chiave(testo):
    """Testo semplificato per l'ID univoco: minuscole, senza accenti e senza spazi doppi."""
    t = unicodedata.normalize("NFKD", testo or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


def punteggio_finale(punteggi, finale=""):
    """Il punteggio indicato dal lettore (0.4) oppure l'ultimo valore non vuoto
    (dressage: %, completo: totale, salto: ultimo tempo o penalità)."""
    if finale:
        return finale.replace("=", "").strip()
    for p in reversed(punteggi):
        p = p.replace("=", "").strip()
        if p:
            return p
    return ""


def righe_da_classifica(r, base, uid_base):
    """Trasforma il risultato di un lettore in righe per Notion.
    base = campi comuni (Disciplina, Torneo, Livello, Data, Fonte, Cronometrista, Prova)."""
    righe = []
    if r["squadre"]:
        for s in r["squadre"]:
            membri = " / ".join(
                f"{c['cavaliere']} ({c['cavallo']}: {' · '.join(x for x in c['punteggi'] if x)})"
                for c in s.get("componenti", []))
            noc = s.get("_noc") or next((c["noc"] for c in s.get("componenti", []) if c["noc"]), "")
            righe.append({**base, "Tipo": "Squadra",
                          "Riga": f"{s['squadra']} (squadra)", "Cavaliere": s["squadra"], "NOC": noc,
                          "ID FEI": "", "Cavallo": "", "ID cavallo": "", "Componenti": membri,
                          "Posizione": s.get("posizione"),
                          # 0.5: stato indicato dal lettore (es. «EL» = squadra eliminata), altrimenti NC
                          "Stato": "" if s.get("posizione") else (s.get("stato") or "NC"),
                          "Punteggio": punteggio_finale(s.get("punteggi", []), s.get("finale", "")),
                          "Dettaglio": " · ".join(s.get("punteggi", [])),
                          "ID univoco": f"{uid_base}|SQUADRA|{chiave(s['squadra'])}"})
        return righe
    for b in r["binomi"]:
        chi = b["id_fei"] or chiave(b["cavaliere"])
        cosa = b["id_cavallo"] or chiave(b["cavallo"])
        righe.append({**base, "Tipo": "Individuale",
                      "Riga": f"{b['cavaliere']} · {b['cavallo']}", "Cavaliere": b["cavaliere"],
                      "NOC": b["noc"], "ID FEI": b["id_fei"], "Cavallo": b["cavallo"],
                      "ID cavallo": b["id_cavallo"], "Componenti": "",
                      "Posizione": b["posizione"], "Stato": b["stato"],
                      "Punteggio": "" if b["stato"] else punteggio_finale(b["punteggi"], b.get("finale", "")),
                      "Dettaglio": " · ".join(b["punteggi"]),
                      "ID univoco": f"{uid_base}|{chi}|{cosa}"})
    return righe


# ====================================================================== NOTION
def notion(metodo, percorso, **kwargs):
    """Chiamata all'API di Notion; riprova se Notion è occupato (429) o in errore (5xx)."""
    r = None
    for tentativo in range(5):
        r = requests.request(metodo, "https://api.notion.com/v1" + percorso,
                             headers=NOTION_HEADERS, timeout=60, **kwargs)
        if r.status_code == 429 or r.status_code >= 500:
            time.sleep(float(r.headers.get("Retry-After", 2)) + tentativo)
            continue
        break
    if r.status_code == 404:
        raise RuntimeError("Notion non trova il database: aprilo, ••• → Connessioni, "
                           "aggiungi la connessione «Agente Squash».")
    if not r.ok:
        raise RuntimeError(f"Notion ha risposto {r.status_code}: {r.text[:400]}")
    return r.json()


def controlla_colonne():
    """Si ferma se nel database manca una colonna con il nome esatto della scheda 70."""
    props = notion("GET", f"/databases/{DATABASE_ID}")["properties"]
    mancanti = [c for c in COLONNE.values() if c not in props]
    if mancanti:
        sys.exit("ERRORE: nel database non trovo le colonne: " + ", ".join(mancanti)
                 + ". Colonne presenti: " + ", ".join(props))


LIMITE_NOTION = 10000   # una ricerca dell'API Notion restituisce al massimo 10.000 righe (README regola 11)


def id_gia_presenti():
    """Tutti gli 'ID univoco' già in Notion, letti Cronometrista per Cronometrista e Disciplina per
    Disciplina (18 ricerche) per stare lontani dal limite delle 10.000 righe."""
    ids = set()
    for crono in NOMI_CRONO.values():          # 0.4: anche Rechenstelle e StartBox
        for disc in ("Dressage", "Eventing", "Jumping"):
            n, cursore = 0, None
            while True:
                corpo = {"page_size": 100, "filter": {"and": [
                    {"property": COLONNE["cronometrista"], "select": {"equals": crono}},
                    {"property": COLONNE["disciplina"], "select": {"equals": disc}}]}}
                if cursore:
                    corpo["start_cursor"] = cursore
                dati = notion("POST", f"/databases/{DATABASE_ID}/query", json=corpo)
                for pagina in dati["results"]:
                    parti = pagina["properties"].get(COLONNE["uid"], {}).get("rich_text") or []
                    t = "".join(p.get("plain_text", "") for p in parti)
                    if t:
                        ids.add(t)
                    n += 1
                if not dati.get("has_more"):
                    break
                cursore = dati["next_cursor"]
            if n >= LIMITE_NOTION:
                sys.exit(f"ERRORE: {crono}/{disc}: {n} righe, è il limite di Notion. Va divisa ancora la lettura.")
    return ids


def testo(v):
    return {"rich_text": [{"text": {"content": str(v)[:2000]}}] if v not in (None, "") else []}


def scelta(v):
    # nei select di Notion le virgole non sono ammesse
    return {"select": {"name": str(v).replace(",", " ")[:100]} if v else None}


# Nome del cronometrista nel campo «Cronometrista» di Notion (0.4: Rechenstelle e StartBox, nuove opzioni)
NOMI_CRONO = {"LONGINES": "Longines", "SCG": "SCG", "WST": "WST", "BADMINTON": "Badminton",
              "RECHENSTELLE": "Rechenstelle", "STARTBOX": "StartBox",
              "LONGINES_PDF": "Longines",             # 0.5: i PDF di Longines/Hippodata
              "SCG_PDF": "SCG", "WST_PDF": "WST",     # 0.6
              "BLENHEIM_PDF": "Blenheim"}             # 0.6: opzione nuova di «Cronometrista»


def crea_riga(r):
    """Scrive una riga nuova nel database (non modifica e non cancella mai righe esistenti)."""
    props = {
        COLONNE["titolo"]: {"title": [{"text": {"content": r["Riga"][:2000]}}]},
        COLONNE["cavaliere"]: testo(r["Cavaliere"]), COLONNE["noc"]: testo(r["NOC"]),
        COLONNE["id_fei"]: testo(r["ID FEI"]), COLONNE["cavallo"]: testo(r["Cavallo"]),
        COLONNE["id_cavallo"]: testo(r["ID cavallo"]), COLONNE["componenti"]: testo(r["Componenti"]),
        COLONNE["disciplina"]: scelta(r["Disciplina"]), COLONNE["tipo"]: scelta(r["Tipo"]),
        COLONNE["prova"]: testo(r["Prova"]), COLONNE["torneo"]: scelta(r["Torneo"]),
        COLONNE["livello"]: scelta(r["Livello"]),
        COLONNE["posizione"]: {"number": r["Posizione"]},
        COLONNE["stato"]: scelta(r["Stato"]),
        COLONNE["punteggio"]: testo(r["Punteggio"]), COLONNE["dettaglio"]: testo(r["Dettaglio"]),
        COLONNE["data"]: {"date": {"start": r["Data"]} if r["Data"] else None},
        COLONNE["fonte"]: {"url": r["Fonte"] or None},
        COLONNE["cronometrista"]: scelta(NOMI_CRONO.get(r["Cronometrista"], r["Cronometrista"])),
        COLONNE["uid"]: testo(r["ID univoco"]),
    }
    notion("POST", "/pages", json={"parent": {"database_id": DATABASE_ID}, "properties": props})


# ====================================================================== GIRO COMPLETO
def nome_torneo(gara):
    """Nome della gara Longines con l'anno (es. 'The FEI World Cup™ Finals Basel 2025'), senza virgole."""
    nome = pulisci((gara.get("name") or "").replace("™", "").replace(",", " "))
    anno = str(gara["_anno"])
    return nome if anno in nome else f"{nome} {anno}"


def leggi_extra():
    """Righe del file gare_extra.csv (le righe con # sono commenti)."""
    file = CARTELLA / "gare_extra.csv"
    if not file.exists():
        log("gare_extra.csv non trovato: leggo solo le gare Longines.")
        return []
    righe = [l for l in file.read_text(encoding="utf-8").splitlines() if l.strip() and not l.lstrip().startswith("#")]
    lettore = csv.DictReader(righe, delimiter=";")
    extra = []
    for r in lettore:
        r = {k.strip(): (v or "").strip() for k, v in r.items() if k}
        if r.get("fornitore", "").upper() not in LETTORI or not r.get("indirizzo"):
            log(f"  · riga di gare_extra.csv ignorata (fornitore o indirizzo mancante): {r}")
            continue
        if r.get("data") and r["data"] < DATA_INIZIO:
            continue
        if SOLO_GARA and SOLO_GARA not in f"{r.get('torneo', '')} {r['indirizzo']}".lower():
            continue
        extra.append(r)
    return extra


COLONNE_CSV = ["ID univoco", "Cronometrista", "Torneo", "Livello", "Data", "Disciplina", "Tipo", "Prova",
               "Posizione", "Stato", "Riga", "Cavaliere", "NOC", "ID FEI", "Cavallo", "ID cavallo",
               "Componenti", "Punteggio", "Dettaglio", "Fonte"]


def ricorda_binomio(memoria, b):
    """0.5: tiene da parte cavaliere, nazione e cavallo di un binomio letto da una pagina HTML,
    cercabili per ID FEI del cavallo e per nome del cavaliere."""
    dati = {"cavaliere": b.get("cavaliere", ""), "noc": b.get("noc", ""), "cavallo": b.get("cavallo", ""),
            "id_fei": b.get("id_fei", "")}
    if b.get("id_cavallo"):
        memoria["cavallo"].setdefault(b["id_cavallo"].upper(), dati)
    if b.get("cavaliere") and b.get("noc"):
        memoria["cavaliere"].setdefault(chiave(b["cavaliere"]), dati)


def completa_squadre(risultato, memoria):
    """0.5: nei PDF alcuni nomi sono immagini e mancano. Li completa con i binomi già letti:
    cavallo e cavaliere dall'ID FEI del cavallo; la nazione dalla nazione dei componenti."""
    for s in risultato["squadre"]:
        nazioni = Counter()
        for c in s["componenti"]:
            noto = memoria["cavallo"].get((c.get("id_cavallo") or "").upper()) \
                or memoria["cavaliere"].get(chiave(c.get("cavaliere", ""))) or {}
            if not c.get("cavaliere"):
                c["cavaliere"] = noto.get("cavaliere", "")
            if not c.get("cavallo"):
                c["cavallo"] = noto.get("cavallo", "")
            c["noc"] = c.get("noc") or noto.get("noc", "")
            c["id_fei"] = c.get("id_fei") or noto.get("id_fei", "")
            if c["noc"]:
                nazioni[c["noc"]] += 1
        if not s.get("_noc") and nazioni:
            s["_noc"] = nazioni.most_common(1)[0][0]
        if not s.get("squadra"):
            # nazione scritta come immagine: la squadra prende il nome dal codice (es. «USA»)
            s["squadra"] = s.get("_noc") or f"Squadra {s.get('posizione') or '?'}"
            log(f"      · nome della squadra mancante nel PDF: uso «{s['squadra']}» (dai componenti)")


def esegui():
    inizio = datetime.strptime(DATA_INIZIO, "%Y-%m-%d").date()
    oggi = date.today()
    gia = set()
    if NOTION_TOKEN and DATABASE_ID:
        try:
            controlla_colonne()
            gia = id_gia_presenti()
            log(f"{'(prova) ' if DRY_RUN else ''}Righe già presenti in Notion: {len(gia)}")
        except (RuntimeError, SystemExit) as e:
            if not DRY_RUN:
                raise
            log(f"(prova) Notion non letto: {e}")
    elif not DRY_RUN:
        sys.exit("ERRORE: mancano NOTION_TOKEN o NOTION_DATABASE_ID (Secrets del repository).")

    # 1) Elenco delle classifiche da leggere: (fornitore, indirizzo, campi comuni, ID univoco di base)
    da_leggere = []
    for g in gare_longines(inizio, oggi):
        programma = scarica(PROGRAMMA.format(anno=g["_anno"], id=g["id"]))
        if programma is None:
            log(f"  · programma non letto: {g.get('name')} ({g['id']})")
            continue
        prove = prove_da_leggere(programma, g)
        log(f"  {g.get('start_date')} {g.get('city', '')[:18]:<18} {(g.get('name') or '')[:48]:<48} "
            f"prove scelte: {len(prove)}")
        for numero, disciplina, testo_prova, nome_prova, indirizzo in prove:
            base = {"Cronometrista": "LONGINES", "Torneo": nome_torneo(g), "Disciplina": disciplina,
                    "Livello": livello_longines(g, testo_prova, disciplina), "Data": g["_fine"],
                    "Fonte": indirizzo, "Prova": f"{numero} · {nome_prova}"[:300]}
            da_leggere.append(("LONGINES", indirizzo, base, f"LON|{g['id']}|{numero}"))
    for r in leggi_extra():
        fornitore = r["fornitore"].upper()
        fonte = r["indirizzo"]
        if not fonte.lower().startswith("http"):
            # 0.6: file del repository → link al file su GitHub (la colonna «Fonte» di Notion è un URL)
            repo = os.environ.get("GITHUB_REPOSITORY", "vier80/agente-equestrian")
            fonte = f"https://github.com/{repo}/blob/main/{fonte.lstrip('/')}"
        base = {"Cronometrista": fornitore, "Torneo": r.get("torneo", ""), "Disciplina": r.get("disciplina", ""),
                "Livello": r.get("livello", ""), "Data": r.get("data", ""), "Fonte": fonte, "Prova": ""}
        uid = f"{fornitore[:3]}|{re.sub(r'^https?://', '', r['indirizzo']).rstrip('/')}"
        if r.get("controllo"):
            # 0.4: le pagine «live» (stesso indirizzo per gare diverse) hanno nell'ID anche il controllo,
            # così l'edizione dell'anno dopo non viene scambiata per righe già scritte
            uid += f"|{chiave(r['controllo'])}"
        base["_controllo"] = r.get("controllo", "")         # 0.4: testo che deve esserci nella pagina
        da_leggere.append((fornitore, r["indirizzo"], base, uid))
    log(f"\nClassifiche da leggere: {len(da_leggere)}{' · filtro SOLO_GARA: ' + SOLO_GARA if SOLO_GARA else ''}\n")

    # 2) Lettura delle classifiche e scrittura
    uscita, scritte, errori, vuote = [], 0, 0, []
    gia_letti = {"cavallo": {}, "cavaliere": {}}      # 0.5: binomi già letti (per completare i PDF)
    for fornitore, indirizzo, base, uid_base in da_leggere:
        html = scarica(indirizzo, fornitore)
        if html is None:
            errori += 1
            continue
        controllo = base.pop("_controllo", "")
        if isinstance(html, bytes):               # 0.5: PDF, il controllo non serve (non sono pagine «live»)
            controllo = ""
        # (il confronto si fa sul testo con le entità HTML tradotte: «Luhm&uuml;hlen» → «Luhmühlen»)
        if controllo and controllo.lower() not in unescape(html).lower():
            # 0.4: pagina «live» che ora mostra un'altra gara (o non ancora pubblicata): la salto
            log(f"  · {base['Torneo']}: nella pagina manca «{controllo}», classifica saltata ({indirizzo})")
            vuote.append(f"{base['Torneo']} · controllo «{controllo}» non trovato")
            continue
        risultato = LETTORI[fornitore](html)
        if fornitore.endswith("_PDF"):
            completa_squadre(risultato, gia_letti)     # 0.5: nomi e nazioni mancanti nel PDF
        for b in risultato["binomi"]:                  # 0.5: memoria dei binomi letti in questo lancio
            ricorda_binomio(gia_letti, b)
        if not base["Prova"]:
            base["Prova"] = f"{risultato['numero']} · {risultato['prova']}".strip(" ·")
        righe = righe_da_classifica(risultato, base, uid_base)
        if not righe:
            vuote.append(f"{base['Torneo']} · {base['Prova'][:60]}")
        nuove = [x for x in righe if x["ID univoco"] not in gia]
        primo = next((x for x in righe if x["Posizione"] == 1), None)
        log(f"  {base['Data']} {base['Disciplina']:<9} {base['Torneo'][:34]:<34} {base['Prova'][:40]:<40} "
            f"righe {len(righe):>3} · nuove {len(nuove):>3}"
            + (f" · 1°: {primo['Cavaliere']}" if primo else ""))
        uscita.extend(righe)
        if DRY_RUN:
            continue
        for n in nuove:
            if minuti() > TEMPO_MAX_MINUTI:
                log(f"ATTENZIONE: fermo dopo {TEMPO_MAX_MINUTI:.0f} minuti; il prossimo lancio riprende da qui.")
                return chiudi(uscita, scritte, errori + 1, vuote)
            try:
                crea_riga(n)
                gia.add(n["ID univoco"])
                scritte += 1
                time.sleep(PAUSA_NOTION)
            except RuntimeError as e:
                log(f"      Errore su {n['Riga']}: {e}")
                errori += 1
    return chiudi(uscita, scritte, errori, vuote)


def chiudi(uscita, scritte, errori, vuote):
    """CSV di controllo e riepilogo finale."""
    with open(CARTELLA / "prova_equestrian.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLONNE_CSV, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(uscita)
    log("\n" + "=" * 78)
    log("RIEPILOGO")
    log("=" * 78)
    log("Per livello: " + ", ".join(f"{k}={v}" for k, v in Counter(r["Livello"] for r in uscita).most_common()))
    log("Per disciplina e tipo: " + ", ".join(f"{k[0]} {k[1]}={v}" for k, v in
                                               Counter((r["Disciplina"], r["Tipo"]) for r in uscita).most_common()))
    log("Per cronometrista: " + ", ".join(f"{k}={v}" for k, v in Counter(r["Cronometrista"] for r in uscita).most_common()))
    log("Stati dei non classificati: " + (", ".join(f"{k}={v}" for k, v in
                                                    Counter(r["Stato"] for r in uscita if r["Stato"]).most_common()) or "nessuno"))
    log(f"Righe con ID FEI del cavaliere: {sum(1 for r in uscita if r['ID FEI'])} su {len(uscita)}")
    log(f"ID univoci ripetuti: {len(uscita) - len({r['ID univoco'] for r in uscita})} (deve essere 0)")
    if vuote:
        log(f"Classifiche lette ma vuote (struttura diversa o non ancora pubblicate): {len(vuote)}")
        for v in vuote[:30]:
            log(f"  · {v}")
    ita = [r for r in uscita if r["NOC"] == "ITA" and r["Posizione"] and r["Posizione"] <= 3]
    log(f"\nControllo a campione · podi italiani: {len(ita)}")
    for r in ita[:20]:
        log(f"  {r['Torneo'][:40]} | {r['Prova'][:40]} | {r['Posizione']}° {r['Riga']} {r['Punteggio']}")
    log(f"\nRichieste riuscite: {richieste['ok']} · non trovate (404): {richieste['404']} · fallite: {richieste['errori']}")
    if DRY_RUN:
        log("\nPROVA terminata: nessuna scrittura su Notion. File: prova_equestrian.csv, rapporto_equestrian.txt.")
    else:
        log(f"\nFatto. Righe scritte in Notion: {scritte}. Errori: {errori}. Minuti: {minuti():.0f}.")
    return 1 if errori or not uscita else 0


def main():
    log(f"Agente Equestrian {VERSIONE} · {'SOLO PROVA (non scrive su Notion)' if DRY_RUN else 'SCRITTURA su Notion'}"
        f" · {datetime.now():%d/%m/%Y %H:%M} · dal {DATA_INIZIO}")
    return esegui()


if __name__ == "__main__":
    codice = 1
    try:
        codice = main()
    except SystemExit as e:
        codice = e.code if isinstance(e.code, int) else 1
        if not isinstance(e.code, int):
            log(str(e.code))
    except Exception:                       # qualsiasi errore finisce nel rapporto
        import traceback
        log(traceback.format_exc())
    finally:
        (CARTELLA / "rapporto_equestrian.txt").write_text("\n".join(_righe_log) + "\n", encoding="utf-8")
    sys.exit(codice)
