# -*- coding: utf-8 -*-
"""
lettori_equestrian.py  ·  versione 0.3 (07/12/2026)  ·  Progetto LA28 di Gualtiero
==================================================================================

NOVITÀ DELLA 0.3 (seconda prova su GitHub del 07/12/2026)
  - Squadre senza numero (Mondiali 2026: le 3 a medaglia senza numero, poi 4, 5…): la squadra
    senza numero ma con il totale prende la posizione della squadra precedente + 1.

NOVITÀ DELLA 0.2 (dopo la prima prova su GitHub del 07/12/2026: 164 classifiche, 5.322 righe)
  - Campionati (Mondiali 2026, Europei 2025): i binomi «Placed competitors» possono non avere
    la posizione scritta (medaglie o classifica senza numeri): ora si numerano in ordine.
  - Squadre senza posizione (es. «D1A-T Final Team Standings» dei Mondiali 2026): la posizione è
    l'ordine della squadra nella pagina; il totale della squadra (riga «Total») va nei punteggi.
  - I premi in denaro (es. «31.800,00 EUR») vengono tolti dalle celle dei punteggi.
  - Gli stati scritti per esteso diventano sigle: DQ → DSQ, ELIMINATED → EL, RETIRED → RT…

COSA CONTIENE
-------------
I «lettori» delle pagine dei cronometristi: ogni funzione riceve il testo
HTML di UNA classifica e restituisce i risultati in una forma unica,
uguale per tutti i siti. L'agente vero (sessione 2) userà queste funzioni
e scriverà le righe in Notion.

Fornitori (verificati il 07/12/2026, sonda 0.2 da GitHub: tutti rispondono):
  - leggi_longines()   → Longines Timing / Hippodata (results.hippodata.de)
  - leggi_scg()        → SCG Visual (data.chioaachen.de, result.scgvisual.com)
  - leggi_wst()        → World Sport Timing (results.worldsporttiming.com)
  - leggi_badminton()  → sito di Badminton (badminton-horse.co.uk)

FORMA DEL RISULTATO (uguale per tutti)
--------------------------------------
Ogni lettore restituisce un dizionario:
  {
    "prova":  "Rolex Grand Prix ...",     # nome della prova come sul sito
    "numero": "S18",                       # numero della prova (se c'è)
    "colonne": ["Round A", "Round B", ...],# nomi delle colonne dei punteggi
    "binomi": [ {...}, {...} ],            # una voce per cavaliere + cavallo
    "squadre": [ {...} ],                  # solo nelle prove a squadre
  }
Ogni binomio:
  {
    "posizione": 1,        # numero intero, oppure None se non classificato
    "stato": "",           # "" se classificato, altrimenti es. "RT", "EL", "WD"
    "cavaliere": "Martin Fuchs",
    "id_fei": "10030545",  # "" se il sito non lo dà
    "noc": "SUI",
    "cavallo": "Leone Jei",
    "id_cavallo": "106DX29",
    "punteggi": ["0", "0", "50.29"],   # le celle dei punteggi, in ordine
    "squadra": "",         # nome della squadra (prove a squadre)
  }
"""

import re

from bs4 import BeautifulSoup, NavigableString

# Parole che indicano un binomio non classificato (ritirato, eliminato...)
# (le lettere singole «E» e «R» non si usano: sono ambigue, es. «R1» = primo giro)
STATI = {"RT", "EL", "WD", "DNS", "DNF", "RET", "DSQ", "DQ", "NS", "ELIM",
         "RETIRED", "ELIMINATED", "WITHDRAWN", "WFR"}


# ---------------------------------------------------------------------------
# Funzioni di aiuto comuni
# ---------------------------------------------------------------------------

def pulisci(testo):
    """Toglie spazi doppi, a capo e spazi speciali."""
    return re.sub(r"\s+", " ", (testo or "").replace("\xa0", " ")).strip()


def posizione_da_testo(testo):
    """'1.' → 1 · '12' → 12 · '' o 'RT' → None"""
    m = re.match(r"^\s*(\d+)\.?\s*$", testo or "")
    return int(m.group(1)) if m else None


# Stati scritti in modi diversi dai siti → una sola sigla (le opzioni di «Stato» in Notion)
SIGLE = {"DQ": "DSQ", "ELIMINATED": "EL", "ELIM": "EL", "RETIRED": "RT",
         "WITHDRAWN": "WD", "WFR": "WD", "NS": "DNS"}


def stato_da_celle(celle):
    """Cerca nelle celle dei punteggi una parola di stato (RT, EL, WD...) e la riporta alla sigla."""
    for c in celle:
        for parola in re.findall(r"[A-Za-z]+", c):
            if parola.upper() in STATI:
                return SIGLE.get(parola.upper(), parola.upper())
    return ""


# Premi in denaro dentro le celle (es. «31.800,00 EUR», «EUR 400,000.00», «$15,000»)
# Due passaggi: prima la valuta DAVANTI all'importo («EUR 400,000.00», «$15,000»), poi DOPO
# («31.800,00 EUR»); in un solo passaggio «40.04 EUR 400,000.00» perdeva il tempo e teneva il premio.
PREMIO_PRIMA = re.compile(r"(EUR|CHF|USD|GBP|€|\$)\s?[\d.,]+", re.I)
PREMIO_DOPO = re.compile(r"[\d.,]+\s?(EUR|CHF|USD|GBP|€)", re.I)


def senza_premio(testo):
    """Toglie gli importi in denaro e le barre rimaste vuote: «0 / 2299,03 EUR» → «0»."""
    t = PREMIO_DOPO.sub("", PREMIO_PRIMA.sub("", testo or ""))
    t = re.sub(r"(\s*/\s*)+$", "", t)          # barra finale rimasta sola
    return pulisci(t)


def nuovo_binomio(**valori):
    """Crea un binomio con tutti i campi, anche quelli vuoti."""
    base = {"posizione": None, "stato": "", "cavaliere": "", "id_fei": "",
            "noc": "", "cavallo": "", "id_cavallo": "", "punteggi": [], "squadra": ""}
    base.update(valori)
    if base["posizione"] is None and not base["stato"]:
        base["stato"] = stato_da_celle(base["punteggi"]) or "NC"   # NC = non classificato
    return base


# ---------------------------------------------------------------------------
# 1. LONGINES TIMING / HIPPODATA
# ---------------------------------------------------------------------------
# Pagina: results.hippodata.de/<anno>/<id>/html/en/longinestiming/resultlist_<n>.html
# Ogni binomio è una riga con le celle: hd_startnr (posizione), hd_cnr
# (numero di testiera), hd_horsename (data-horse-fei-id), hd_ridername
# (data-rider-fei-id), hd_flag (nazione in minuscolo), hd_result (punteggi).
# I titoli <h4> dividono la pagina in sezioni:
#   - salto: «Placed competitors», «Other, non-placed competitors»;
#   - completo (pagine «live»): «Last competitor», «Current competitor»
#     (copie di righe: vanno saltate), poi la classifica intera;
#   - squadre: il nome della nazione («Great Britain») sopra i suoi binomi.

SEZIONI_NORMALI = ("placed competitors", "other, non-placed competitors",
                   "non-placed competitors", "")
SEZIONI_DA_SALTARE = ("last competitor", "current competitor")


def testo_con_a_capo(cella):
    """Le celle Longines usano <br> tra penalità e tempo: li trasformo in ' / '."""
    for br in cella.find_all("br"):
        br.replace_with(" / ")
    return senza_premio(cella.get_text(" "))


def leggi_longines(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "colonne": [], "binomi": [], "squadre": []}

    # Intestazione: numero, sponsor e nome della prova
    numero = soup.find(class_="hd_header_nr")
    risultato["numero"] = pulisci(numero.get_text()) if numero else ""
    parti = [pulisci(soup.find(class_=c).get_text(" ")) for c in
             ("hd_header_sponsor", "hd_header_name") if soup.find(class_=c)]
    risultato["prova"] = " - ".join(p for p in parti if p)

    # Nomi delle colonne dei punteggi (intestazioni <th class="hd_result">)
    risultato["colonne"] = [pulisci(th.get_text(" ")) for th in soup.find_all("th")
                            if "hd_result" in (th.get("class") or [])]

    sezione = ""                 # ultimo titolo <h4> incontrato
    squadra_corrente = None      # dizionario della squadra in corso
    visti = set()                # numeri di testiera già letti (contro i doppioni)
    da_saltare = 0               # righe «copia» delle sezioni live ancora da saltare
    ultima_posizione = 0         # per numerare i classificati senza numero (campionati)

    for tr in soup.find_all("tr"):
        h4 = tr.find("h4")
        if h4 is not None:
            sezione = pulisci(h4.get_text())
            chiave = sezione.lower()
            if chiave in SEZIONI_DA_SALTARE:
                # «Last competitor» e «Current competitor» contengono UNA sola
                # riga (copia di una riga della classifica): salto solo quella.
                # Subito dopo, senza titolo, comincia la classifica intera.
                da_saltare = 1
                squadra_corrente = None
            elif chiave not in SEZIONI_NORMALI and not chiave.startswith("total"):
                # Un titolo che non è una sezione nota è il NOME DI UNA SQUADRA
                squadra_corrente = {"squadra": sezione, "posizione": None, "componenti": [],
                                    "punteggi": [], "ordine": len(risultato["squadre"]) + 1}
                risultato["squadre"].append(squadra_corrente)
            else:
                squadra_corrente = None
            continue

        # Riga «Total» di una squadra (es. «= 235.063»): è il punteggio della squadra
        totale = tr.find("td", class_="hd_total")
        if totale is not None and squadra_corrente is not None:
            celle_tot = [td for td in tr.find_all("td") if "hd_result" in (td.get("class") or [])]
            if celle_tot:
                squadra_corrente["punteggi"] = [testo_con_a_capo(celle_tot[-1]).replace("=", "").strip()]
            continue

        cella_pos = tr.find("td", class_="hd_startnr")
        cella_num = tr.find("td", class_="hd_cnr")
        if cella_pos is None or cella_num is None:
            continue
        if da_saltare > 0:
            da_saltare -= 1
            continue
        numero_testiera = pulisci(cella_num.get_text())
        if not numero_testiera:
            continue

        cavallo = tr.find("td", class_="hd_horsename")
        cavaliere = tr.find("td", class_="hd_ridername")
        bandiera = tr.find("td", class_="hd_flag")
        punteggi = [testo_con_a_capo(td) for td in tr.find_all("td")
                    if "hd_result" in (td.get("class") or [])]
        nome = pulisci(cavaliere.get_text(" ")) if cavaliere else ""
        nome = re.sub(r"\(LR Rank:[^)]*\)", "", nome).strip()   # tolgo «(LR Rank: 7)»
        posizione = posizione_da_testo(cella_pos.get_text())
        # Classificati senza numero (medaglie dei campionati o classifiche senza posizione):
        # nella sezione «Placed competitors» la posizione è il numero d'ordine.
        if squadra_corrente is None and sezione.lower() == "placed competitors":
            if posizione is None and not stato_da_celle(punteggi):
                posizione = ultima_posizione + 1
            if posizione is not None:
                ultima_posizione = posizione

        if squadra_corrente is not None:
            # Nelle squadre la posizione è scritta solo sul primo binomio
            if posizione is not None and squadra_corrente["posizione"] is None:
                squadra_corrente["posizione"] = posizione
            posizione = squadra_corrente["posizione"]
        else:
            if numero_testiera in visti:
                continue
            visti.add(numero_testiera)

        binomio = nuovo_binomio(
            posizione=posizione,
            cavaliere=nome,
            id_fei=(cavaliere.get("data-rider-fei-id") or "") if cavaliere else "",
            noc=pulisci(bandiera.get_text()).upper() if bandiera else "",
            cavallo=pulisci(cavallo.get_text(" ")) if cavallo else "",
            id_cavallo=(cavallo.get("data-horse-fei-id") or "") if cavallo else "",
            punteggi=punteggi,
            squadra=squadra_corrente["squadra"] if squadra_corrente else "",
        )
        risultato["binomi"].append(binomio)
        if squadra_corrente is not None:
            squadra_corrente["componenti"].append(binomio)

    # Squadre senza posizione scritta (0.3): ai Mondiali 2026 le 3 squadre a medaglia non hanno
    # il numero, poi si va da 4 in su. Una squadra senza numero ma con il totale («Total») prende
    # la posizione della squadra prima + 1; senza totale (squadra incompleta) resta non classificata.
    precedente = 0
    for s in risultato["squadre"]:
        if s["posizione"] is None and s.get("punteggi"):
            s["posizione"] = precedente + 1
            for c in s["componenti"]:
                c["posizione"] = s["posizione"]
                c["stato"] = "" if c["stato"] == "NC" else c["stato"]
        if s["posizione"] is not None:
            precedente = s["posizione"]
    return risultato


# ---------------------------------------------------------------------------
# 2. SCG VISUAL (CHIO Aachen, Dutch Masters)
# ---------------------------------------------------------------------------
# Pagina: <sito>/en/show/<anno>/<luogo>/competition/<codice>/result/
# Tabella <table class="results">: prima riga = intestazioni; poi una riga
# per binomio: td.c-rk (posizione), numero, td.c-r (cavaliere: nome in
# .col-xs-10, nazione in .flag-txt), td.c-h (cavallo, razza in span.breed),
# td.c-p (premio), poi i punteggi.

def leggi_scg(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "colonne": [], "binomi": [], "squadre": []}

    # Titolo: la prima riga del testo è «S18: Rolex Grand Prix, ...»
    for tag in soup.find_all(["h1", "h2", "h3"]):
        testo = pulisci(tag.get_text(" "))
        m = re.match(r"^([A-Z]{0,2}\d+[a-z]?)\s*:\s*(.+)$", testo)
        if m:
            risultato["numero"], risultato["prova"] = m.group(1), m.group(2)
            break

    tabella = soup.find("table", class_="results")
    if tabella is None:
        return risultato
    righe = tabella.find_all("tr")
    intestazioni = [pulisci(c.get_text(" ")) for c in righe[0].find_all(["th", "td"])] if righe else []
    # Le colonne dei punteggi sono quelle dopo il premio (c-p)
    try:
        inizio = next(i for i, c in enumerate(righe[0].find_all(["th", "td"]))
                      if "c-p" in (c.get("class") or [])) + 1
    except StopIteration:
        inizio = 5
    risultato["colonne"] = intestazioni[inizio:]

    for tr in righe[1:]:
        celle = tr.find_all("td", recursive=False)
        cella_rider = tr.find("td", class_="c-r")
        if cella_rider is None or len(celle) <= inizio:
            continue
        nome = cella_rider.find(class_=re.compile(r"col-xs-10"))
        noc = cella_rider.find(class_="flag-txt")
        cella_cavallo = tr.find("td", class_="c-h")
        cavallo = ""
        if cella_cavallo is not None:
            # Il nome del cavallo è il primo pezzo di testo «nudo» della cella
            for pezzo in cella_cavallo.contents:
                if isinstance(pezzo, NavigableString) and pulisci(pezzo):
                    cavallo = pulisci(pezzo)
                    break
        punteggi = [pulisci(td.get_text(" ")) for td in celle[inizio:]]
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione_da_testo(tr.find("td", class_="c-rk").get_text()
                                         if tr.find("td", class_="c-rk") else ""),
            cavaliere=pulisci(nome.get_text(" ")) if nome else "",
            noc=pulisci(noc.get_text()) if noc else "",
            cavallo=cavallo,
            punteggi=punteggi,
        ))
    return risultato


# ---------------------------------------------------------------------------
# 3. WORLD SPORT TIMING (CHI Ginevra, gare francesi)
# ---------------------------------------------------------------------------
# Pagina: results.worldsporttiming.com/<anno>/<gara>/competition/<n>/result
# Righe <tr class="line_odd|line_even">: td.table-rk (posizione),
# td.table-number (testiera), div.rider con il link /event/<id>/rider/<ID FEI>,
# span.horse (cavallo), div.flag-XXX (nazione), poi i punteggi
# (td.table-round, td.table-jump-off, td.table-time...).
# Nelle prove a squadre la cella del cavaliere contiene solo «Equipe 8 TEAM ...».

def leggi_wst(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "colonne": [], "binomi": [], "squadre": []}

    # Titolo, es. «16 - ROLEX GRAND PRIX – PART OF THE ROLEX GRAND SLAM...»
    for tag in soup.find_all(["h1", "h2", "h3", "h4"]):
        testo = pulisci(tag.get_text(" "))
        m = re.match(r"^([A-Z]?\d+)\s*-\s*(.+)$", testo)
        if m:
            risultato["numero"], risultato["prova"] = m.group(1), m.group(2)
            break

    tabella = soup.find("table")
    if tabella is None:
        return risultato
    prima = tabella.find("tr")
    intestazioni = [pulisci(c.get_text(" ")) for c in prima.find_all(["th", "td"])] if prima else []
    risultato["colonne"] = intestazioni[5:]

    for tr in tabella.find_all("tr", class_=re.compile(r"line_(odd|even)")):
        celle = tr.find_all("td", recursive=False)
        if len(celle) < 5:
            continue
        rider = tr.find(class_="rider")
        link = rider.find("a", href=re.compile(r"/rider/")) if rider else None
        cavallo = tr.find("span", class_="horse")
        bandiera = tr.find("div", class_=re.compile(r"\bflag-[A-Z]{3}\b"))
        noc = ""
        if bandiera is not None:
            m = re.search(r"flag-([A-Z]{3})", " ".join(bandiera.get("class")))
            noc = m.group(1) if m else ""
        # Punteggi: dalla 6ª cella in poi, senza il premio (in div.gris)
        punteggi = []
        for td in celle[5:]:
            for extra in td.find_all("div"):
                extra.decompose()
            punteggi.append(senza_premio(td.get_text(" ")))
        posizione = posizione_da_testo(celle[0].get_text())
        if link is None:
            # Prova a squadre (o riga senza cavaliere): la registro come squadra
            nome_squadra = pulisci(celle[2].get_text(" "))
            risultato["squadre"].append({"squadra": nome_squadra, "posizione": posizione,
                                         "componenti": [], "punteggi": punteggi})
            continue
        m = re.search(r"/rider/(\d+)", link["href"])
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione,
            cavaliere=pulisci(link.get_text(" ")),
            id_fei=m.group(1) if m else "",
            noc=noc,
            cavallo=pulisci(cavallo.get_text(" ")) if cavallo else "",
            punteggi=punteggi,
        ))
    return risultato


# ---------------------------------------------------------------------------
# 4. SITO DI BADMINTON (completo 5 stelle)
# ---------------------------------------------------------------------------
# Pagina: badminton-horse.co.uk/final-results-<anno>/
# Tabella <table class="bht-results">: una riga per binomio con
# td.place (posizione), td.rider_horse_info (span.rider_name, nazione nel
# title dello <svg>, a.horse_info_toggle = cavallo), td.total.pens (totale),
# td.dressage.pens, td.xc.pens, td.showjump.jump, td.showjump.time.

def leggi_badminton(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "CCI5*-L", "numero": "", "binomi": [], "squadre": [],
                 "colonne": ["Totale", "Dressage", "Cross country", "Salto (ostacoli)", "Salto (tempo)"]}
    titolo = soup.find("title")
    if titolo:
        risultato["prova"] = pulisci(titolo.get_text()).split("|")[-1].strip() or "CCI5*-L"
    tabella = soup.find("table", class_="bht-results")
    if tabella is None:
        return risultato

    def valore(tr, *classi):
        """Testo della cella che ha TUTTE le classi indicate."""
        for td in tr.find_all("td"):
            if all(c in (td.get("class") or []) for c in classi):
                return pulisci(td.get_text(" "))
        return ""

    for tr in tabella.find_all("tr"):
        info = tr.find("td", class_="rider_horse_info")
        if info is None:
            continue
        nome = info.find(class_="rider_name")
        svg = info.find("svg")
        cavallo = info.find("a", class_="horse_info_toggle")
        nome_cavallo = ""
        if cavallo is not None:
            nome_cavallo = pulisci("".join(t for t in cavallo.contents if isinstance(t, NavigableString)))
        punteggi = [valore(tr, "total", "pens"), valore(tr, "dressage", "pens"),
                    valore(tr, "xc", "pens"), valore(tr, "showjump", "jump"),
                    valore(tr, "showjump", "time")]
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione_da_testo(valore(tr, "total", "place")),
            cavaliere=pulisci(nome.get_text(" ")) if nome else "",
            noc=(svg.get("title") or "").upper() if svg is not None else "",
            cavallo=nome_cavallo,
            punteggi=punteggi,
        ))
    return risultato


# Tabella che collega il nome del fornitore (come in gare_extra.csv) al lettore
LETTORI = {
    "LONGINES": leggi_longines,
    "SCG": leggi_scg,
    "WST": leggi_wst,
    "BADMINTON": leggi_badminton,
}
