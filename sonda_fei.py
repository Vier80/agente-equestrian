# -*- coding: utf-8 -*-
"""
sonda_fei.py  ·  versione 0.1 (07/12/2026)  ·  Progetto LA28 di Gualtiero
=========================================================================

COSA FA (in parole semplici)
----------------------------
È uno script di PROVA ("sonda"), non ancora l'agente vero.
Serve a rispondere a una sola domanda:

    «Il database FEI (data.fei.org) risponde ai server di GitHub,
     oppure il sistema anti-robot DataDome li blocca?»

Dal browser dell'app il sito funziona; uno script invece potrebbe ricevere
una pagina di blocco (errore 403 con un captcha). Lo script:

  1. legge robots.txt di data.fei.org e www.fei.org (le regole per i robot);
  2. apre la pagina di ricerca del calendario e prova una ricerca vera
     (CHIO Aachen 2025) come farebbe una persona premendo «Search»;
  3. apre 4 classifiche già verificate dal browser il 07/12/2026:
       - Rolex Grand Prix di Aachen 2025 (salto ostacoli individuale)
       - Nations Cup di Aachen 2025 (salto ostacoli a squadre)
       - CCI5*-L di Badminton 2025 (completo / eventing)
       - Grand Prix Freestyle degli Europei di dressage 2025 (Crozet)
  4. per ogni pagina dice: codice di risposta, dimensione, se c'è DataDome,
     se la pagina è intera, e legge le prime righe della classifica;
  5. scrive tutto in rapporto_sonda.txt e salva le pagine HTML nella cartella
     pagine/ (servono nella sessione 2 per scrivere il lettore definitivo).

NON scrive nulla in Notion e NON prova ad aggirare blocchi: si presenta
con un nome chiaro (User-Agent) e fa 1 richiesta ogni 2 secondi.
Regola del progetto (README §4 punto 5): se il sito blocca, non si aggira.
"""

import os
import re
import sys
import time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

# ---------------------------------------------------------------------------
# 1. IMPOSTAZIONI
# ---------------------------------------------------------------------------

VERSIONE = "0.1"

# Nome con cui lo script si presenta al sito (onesto: non finge di essere un browser)
USER_AGENT = ("LA28-agente-equestrian/" + VERSIONE +
              " (progetto personale non commerciale; github.com/vier80)")

PAUSA = 2.0          # secondi di attesa tra una richiesta e l'altra (cortesia)
TIMEOUT = 40         # secondi massimi di attesa per una risposta

BASE = "https://data.fei.org"
PAGINA_RICERCA = BASE + "/Calendar/Search.aspx"

# Le 4 classifiche verificate dal browser dell'app il 07/12/2026.
# Il parametro p=... è il codice cifrato della FEI: funziona anche aprendo
# il link direttamente (verificato dal browser).
CLASSIFICHE_DI_PROVA = [
    ("Rolex Grand Prix Aachen 2025 (jumping individuale)",
     BASE + "/Result/ResultList.aspx?p=ABE1E7971D15B510AD4C7EE527605F97C420CB2965032736E815DCB1839EFC9B",
     "FUCHS"),       # vincitore atteso
    ("Nations Cup Aachen 2025 (jumping a squadre)",
     BASE + "/Result/ResultList.aspx?p=398EA69F2050286DBEFDF8B5DE81BDCFC420CB2965032736E815DCB1839EFC9B",
     "USA"),
    ("CCI5*-L Badminton 2025 (eventing individuale)",
     BASE + "/Result/ResultList.aspx?p=8E5220F10EF83C3A426DC54450317B9FC420CB2965032736E815DCB1839EFC9B",
     "CANTER"),
    ("Europei dressage Crozet 2025 - Grand Prix Freestyle",
     BASE + "/Result/ResultList.aspx?p=C5A09FB65FFABCDDABB3700D74E32E21F13933E580CDE44D97CDF6FAC519CB20",
     "VERBOOMEN"),
]

# Pagina della gara CSIO5* di Aachen 2025 (elenco delle prove con i link ai risultati)
GARA_DI_PROVA = BASE + "/Calendar/EventDetail.aspx?p=D4020AC6A7C9D506E0E251C660D995C0"

# Cartella dove salvare le pagine scaricate (diventa un Artifact di GitHub)
CARTELLA_PAGINE = "pagine"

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
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en",
})

conteggio_richieste = 0


def diagnosi(risposta):
    """
    Guarda una risposta e dice se sembra un blocco di DataDome.
    Segnali tipici di DataDome:
      - intestazione 'x-datadome' o cookie 'datadome';
      - testo con 'captcha-delivery.com' (la pagina del captcha);
      - codice 403 con una pagina molto piccola.
    """
    testo = risposta.text or ""
    intestazioni = {k.lower(): v for k, v in risposta.headers.items()}
    segnali = []
    if "x-datadome" in intestazioni or "x-dd-b" in intestazioni:
        segnali.append("intestazione x-datadome")
    if "datadome" in intestazioni.get("set-cookie", "").lower():
        segnali.append("cookie datadome")
    if "captcha-delivery.com" in testo:
        segnali.append("pagina captcha (captcha-delivery.com)")
    bloccato = (risposta.status_code in (401, 403, 405, 429)
                or "captcha-delivery.com" in testo)
    intera = testo.rstrip().lower().endswith("</html>")
    return bloccato, intera, segnali


def scarica(url, metodo="GET", dati=None, nome_file=None):
    """
    Scarica una pagina, aspetta PAUSA secondi, stampa la diagnosi.
    Restituisce (risposta, bloccato). Se c'è un errore di rete: (None, True).
    """
    global conteggio_richieste
    time.sleep(PAUSA)
    conteggio_richieste += 1
    try:
        if metodo == "POST":
            r = sessione.post(url, data=dati, timeout=TIMEOUT)
        else:
            r = sessione.get(url, timeout=TIMEOUT)
    except requests.RequestException as errore:
        scrivi(f"   ✗ errore di rete: {errore}")
        return None, True

    bloccato, intera, segnali = diagnosi(r)
    stato = "BLOCCATO" if bloccato else "ok"
    scrivi(f"   → {metodo} codice {r.status_code} · {len(r.text):,} caratteri · "
           f"pagina intera: {'sì' if intera else 'NO'} · {stato}"
           + (f" · segnali DataDome: {', '.join(segnali)}" if segnali else ""))

    # Salviamo la pagina per poterla studiare (anche se è la pagina di blocco)
    if nome_file:
        os.makedirs(CARTELLA_PAGINE, exist_ok=True)
        with open(os.path.join(CARTELLA_PAGINE, nome_file), "w", encoding="utf-8") as f:
            f.write(r.text)
    return r, bloccato


# ---------------------------------------------------------------------------
# 3. LETTURA DELLE PAGINE FEI (versione di prova del lettore)
# ---------------------------------------------------------------------------

def pulisci(testo):
    """Toglie spazi doppi e a capo."""
    return re.sub(r"\s+", " ", testo or "").strip()


def leggi_intestazione(soup):
    """
    In cima a ogni classifica c'è una tabella 'form' con coppie
    etichetta → valore (Event, Competition Name, Date, Result Status...).
    """
    info = {}
    tabella = soup.find("table", class_="form")
    if not tabella:
        return info
    for riga in tabella.find_all("tr"):
        celle = riga.find_all("td", recursive=False)
        if len(celle) >= 2:
            etichetta = pulisci(celle[0].get_text())
            valore = pulisci(celle[1].get_text())
            if etichetta:
                info[etichetta] = valore
    # Il codice della prova (es. 2025_CI_0064_S_S_01_13) sta nella 3ª cella della riga Event
    for riga in tabella.find_all("tr"):
        celle = riga.find_all("td", recursive=False)
        if len(celle) >= 3 and pulisci(celle[0].get_text()) == "Event":
            info["Codice prova"] = pulisci(celle[2].get_text())
    return info


def testo_titolo(cella):
    """
    I nomi lunghi nella tabella sono tagliati con «...», ma il nome intero
    sta nell'attributo title dello <span>. Se c'è, usiamo quello.
    """
    span = cella.find("span", title=True)
    if span and span["title"].strip():
        return pulisci(span["title"])
    return pulisci(cella.get_text())


def leggi_classifica(soup):
    """
    Legge la tabella dei risultati: id che finisce con 'IResults'
    (individuale) o 'TResults' (squadre); in mancanza, la tabella 'resgrid'.
    Ogni riga di dati ha la classe 'row' oppure 'altrow'.
    Restituisce (tipo, righe) dove ogni riga è un dizionario semplice.
    """
    griglia = soup.find("table", id=re.compile(r"IResults$"))
    tipo = "individuale"
    if griglia is None:
        griglia = soup.find("table", id=re.compile(r"TResults$"))
        tipo = "squadre"
    if griglia is None:
        griglia = soup.find("table", class_="resgrid")
        tipo = "sconosciuto"
    if griglia is None:
        return None, []

    righe = []
    for tr in griglia.find_all("tr", recursive=False) + griglia.select("tbody > tr"):
        if tr.get("class") and tr["class"][0] in ("row", "altrow"):
            if tr in [r["_tr"] for r in righe]:
                continue      # la stessa riga trovata due volte
            celle = tr.find_all("td", recursive=False)
            if not celle:
                continue
            riga = {"_tr": tr, "pos": pulisci(celle[0].get_text())}
            if tipo == "individuale" and len(celle) >= 5:
                riga["id_fei"] = testo_titolo(celle[1])
                riga["atleta"] = testo_titolo(celle[2])
                riga["id_cavallo"] = testo_titolo(celle[3])
                riga["cavallo"] = testo_titolo(celle[4])
            else:
                riga["testo"] = pulisci(tr.get_text(" "))[:120]
            riga["ultima_cella"] = pulisci(celle[-1].get_text(" "))[:40]
            righe.append(riga)
    for r in righe:
        r.pop("_tr", None)
    return tipo, righe


def campi_nascosti(soup):
    """
    Le pagine ASP.NET hanno campi nascosti (__VIEWSTATE, __EVENTVALIDATION...)
    che vanno rimandati al sito quando si preme un pulsante.
    """
    dati = {}
    for campo in soup.find_all("input", type="hidden"):
        if campo.get("name"):
            dati[campo["name"]] = campo.get("value", "")
    return dati


# ---------------------------------------------------------------------------
# 4. LE PROVE
# ---------------------------------------------------------------------------

def prova_robots():
    scrivi("1) robots.txt (regole per i robot)")
    for url in ("https://data.fei.org/robots.txt", "https://www.fei.org/robots.txt"):
        scrivi(f" · {url}")
        r, bloccato = scarica(url)
        if r is not None and not bloccato and r.status_code == 200:
            righe = [l for l in r.text.splitlines() if l.strip()][:15]
            for l in righe:
                scrivi("     " + l[:100])
    scrivi()


def prova_ricerca():
    """Apre la ricerca e simula il pulsante «Search» per Aachen 2025."""
    scrivi("2) Ricerca nel calendario FEI (Aachen, anno 2025, solo gare con risultati)")
    r, bloccato = scarica(PAGINA_RICERCA, nome_file="01_ricerca.html")
    if bloccato or r is None:
        scrivi("   ✗ la pagina di ricerca non si apre: prova saltata")
        scrivi()
        return False
    soup = BeautifulSoup(r.text, "html.parser")
    dati = campi_nascosti(soup)
    if "__VIEWSTATE" not in dati:
        scrivi("   ✗ manca __VIEWSTATE: la pagina non è quella attesa")
        scrivi()
        return False
    # I nomi dei campi sono quelli letti dal browser il 07/12/2026
    dati.update({
        "ctl00$PlaceHolderMain$rblCritDateMode": "1",   # 1 = «Between dates» (verificato)
        "ctl00$PlaceHolderMain$rblCritIndoorOutdoor": "3",  # 3 = «Both» (verificato)
        "ctl00$PlaceHolderMain$dtCritDateFrom$txtDate": "01/01/2025",
        "ctl00$PlaceHolderMain$dtCritDateTo$txtDate": "31/12/2025",
        "ctl00$PlaceHolderMain$txtCritVenue": "Aachen",
        "ctl00$PlaceHolderMain$ddlCritResultStatus": "3",  # 3 = With results
        "ctl00$PlaceHolderMain$ddlCritWorldCup": "1",
        "ctl00$PlaceHolderMain$ddlCritOfficialTeam": "1",
        "ctl00$PlaceHolderMain$ddlCritWorldCupQualifier": "1",
        "ctl00$PlaceHolderMain$btnSearch": "Search",
    })
    r2, bloccato2 = scarica(PAGINA_RICERCA, "POST", dati, nome_file="02_ricerca_aachen.html")
    if bloccato2 or r2 is None:
        scrivi("   ✗ la ricerca è stata bloccata")
        scrivi()
        return False
    soup2 = BeautifulSoup(r2.text, "html.parser")
    righe = []
    griglia = soup2.find("table", id=re.compile(r"gvcRes$"))
    if griglia:
        for tr in griglia.find_all("tr"):
            if tr.find("a", href=re.compile(r"ShowDetail")):
                righe.append(pulisci(tr.get_text(" "))[:110])
    scrivi(f"   manifestazioni trovate: {len(righe)} (attese 5 dal browser)")
    for riga in righe:
        scrivi("     · " + riga)
    scrivi()
    return len(righe) > 0


def prova_gara():
    scrivi("3) Pagina di una gara (CSIO5* Aachen 2025: elenco delle prove)")
    r, bloccato = scarica(GARA_DI_PROVA, nome_file="03_gara_aachen_csio.html")
    if bloccato or r is None:
        scrivi()
        return False
    soup = BeautifulSoup(r.text, "html.parser")
    link = soup.find_all("a", href=re.compile(r"ResultList\.aspx"))
    scrivi(f"   link alle classifiche: {len(link)} (attesi circa 20)")
    scrivi()
    return len(link) > 0


def prova_classifiche():
    scrivi("4) Classifiche verificate dal browser")
    riuscite = 0
    for numero, (nome, url, atteso) in enumerate(CLASSIFICHE_DI_PROVA, start=1):
        scrivi(f" · {nome}")
        r, bloccato = scarica(url, nome_file=f"1{numero}_classifica.html")
        if bloccato or r is None:
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        info = leggi_intestazione(soup)
        for chiave in ("Event", "Codice prova", "Competition Name", "Date", "Result Status"):
            if chiave in info:
                scrivi(f"     {chiave}: {info[chiave][:100]}")
        tipo, righe = leggi_classifica(soup)
        scrivi(f"     tabella: {tipo} · righe lette: {len(righe)}")
        for riga in righe[:3]:
            scrivi("     " + str(riga)[:160])
        trovato = any(atteso in str(riga).upper() for riga in righe[:1])
        scrivi(f"     primo classificato atteso ({atteso}): {'✓' if trovato else '✗'}")
        if righe:
            riuscite += 1
    scrivi()
    return riuscite


# ---------------------------------------------------------------------------
# 5. PROGRAMMA PRINCIPALE
# ---------------------------------------------------------------------------

def main():
    scrivi(f"SONDA FEI {VERSIONE} · {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC")
    scrivi(f"User-Agent: {USER_AGENT}")
    scrivi("=" * 70)
    scrivi()

    prova_robots()
    ricerca_ok = prova_ricerca()
    gara_ok = prova_gara()
    classifiche_ok = prova_classifiche()

    scrivi("=" * 70)
    scrivi(f"Richieste fatte: {conteggio_richieste}")
    scrivi(f"Ricerca nel calendario: {'✓' if ricerca_ok else '✗'}")
    scrivi(f"Pagina della gara:      {'✓' if gara_ok else '✗'}")
    scrivi(f"Classifiche lette:      {classifiche_ok} su {len(CLASSIFICHE_DI_PROVA)}")
    if ricerca_ok and gara_ok and classifiche_ok == len(CLASSIFICHE_DI_PROVA):
        scrivi("VERDETTO: data.fei.org RISPONDE ai server di GitHub → si può fare l'agente su FEI.")
    elif classifiche_ok > 0:
        scrivi("VERDETTO: risposta PARZIALE → leggere il rapporto riga per riga.")
    else:
        scrivi("VERDETTO: data.fei.org BLOCCA i server di GitHub (DataDome) → serve il piano B.")

    with open("rapporto_sonda.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(rapporto) + "\n")
    # Lo script finisce sempre «verde»: è una diagnosi, il risultato è nel rapporto
    return 0


if __name__ == "__main__":
    sys.exit(main())
