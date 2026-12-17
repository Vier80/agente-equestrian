# -*- coding: utf-8 -*-
"""
lettori_equestrian.py  ·  versione 0.6 (17/12/2026)  ·  Progetto LA28 di Gualtiero
==================================================================================

NOVITÀ DELLA 0.6 (17/12/2026)
  - Tre nuovi lettori di PDF a squadre, collaudati sui PDF veri portati da Gualtiero:
      leggi_scg_pdf()      (SCG_PDF)      Aquisgrana 2025, D7 dressage a squadre: 9 squadre, Germania 1ª (232.065)
      leggi_wst_pdf()      (WST_PDF)      Spruce Meadows 2026, Nations Cup 824: 9 squadre, Germania 1ª (4)
      leggi_blenheim_pdf() (BLENHEIM_PDF) Europei di completo 2025: 9 squadre, Germania 1ª (124.9)
  - Nazioni scritte per esteso → codice CIO (dizionario NAZIONI_NOC); «ELM» = eliminato (EL).

NOVITÀ DELLA 0.5 (14/12/2026)
  - Nuovo lettore LONGINES_PDF (leggi_longines_pdf): classifiche a squadre che Longines/Hippodata
    pubblica SOLO in PDF (Mondiali 2026 di salto a squadre). Riceve i BYTE del PDF e usa la libreria
    pdfplumber (in requirements.txt). Collaudato sul PDF vero dei Mondiali 2026: 31 squadre, 121 binomi,
    Germania 1ª (4.48), Belgio 2° (11.69), Gran Bretagna 3ª (12.98), Ungheria e Giappone eliminate.

NOVITÀ DELLA 0.4 (controllo di Gualtiero sul database Notion dell'08/12/2026)
  - Nuovo lettore RECHENSTELLE (live.rechenstelle.de): classifiche del completo di Burghley,
    Luhmühlen 2026, Maryland 2025 e dei Mondiali 2026 (individuale E a squadre).
  - Nuovo lettore STARTBOX (realtime5.startboxscoring.com): completo di Kentucky.
  - SCG: nel dressage il cavallo è nella riga SOTTO quella del cavaliere (prima restava vuoto);
    letta anche la classifica a squadre della Nations Cup di Aquisgrana (pagina «standing»).
  - WST: letti anche i cavalieri senza link FEI (completo di Pau); saltate le righe di dettaglio
    nascoste (res_indiv); il punteggio finale non viene più cancellato insieme al premio.
  - Badminton: il punteggio finale è il TOTALE (prima veniva preso l'ultimo valore, cioè il tempo).
  - Ogni lettore può indicare il punteggio finale nel campo «finale» del binomio.
  - 0.4.1 (prova a vuoto dell'08/12/2026): StartBox (Kentucky) dava 0 righe perché leggeva la prima
    tabella «competitors» della pagina, che è quella dei giudici: ora prende quella con i cavalieri.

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
  - leggi_rechenstelle() → Rechenstelle (live.rechenstelle.de), completo (0.4)
  - leggi_startbox()   → StartBox Scoring (realtime5.startboxscoring.com), completo (0.4)
  - leggi_longines_pdf() → classifiche a squadre Longines/Hippodata solo in PDF (0.5)
  - leggi_scg_pdf(), leggi_wst_pdf(), leggi_blenheim_pdf() → altri PDF a squadre (0.6)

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
    "finale": "",          # punteggio finale, se il lettore sa qual è (0.4); vuoto = l'ultimo valore
  }
"""

import re

from bs4 import BeautifulSoup, NavigableString

# Parole che indicano un binomio non classificato (ritirato, eliminato...)
# (le lettere singole «E» e «R» non si usano: sono ambigue, es. «R1» = primo giro)
STATI = {"RT", "EL", "WD", "DNS", "DNF", "RET", "DSQ", "DQ", "NS", "ELIM", "ELM",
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
SIGLE = {"DQ": "DSQ", "ELIMINATED": "EL", "ELIM": "EL", "ELM": "EL", "RETIRED": "RT",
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
            "noc": "", "cavallo": "", "id_cavallo": "", "punteggi": [], "squadra": "",
            "finale": ""}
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
# 0.4 · DRESSAGE: ogni binomio occupa DUE righe; nella prima ci sono posizione,
# cavaliere, voti dei giudici e percentuale, il cavallo (td.c-h) è nella seconda.
# 0.4 · SQUADRE (Nations Cup di Aquisgrana): pagina
# <sito>/show/<n>/event/<n>/championship/nation-cup/standing/ — una tabella senza
# classe con la riga della squadra (posizione in <strong>, «Team Germany», .flag-txt,
# punteggi dei giri, totale) e sotto le righe dei componenti (class «members…»).

def nome_cavallo_scg(cella):
    """Il nome del cavallo è il primo pezzo di testo «nudo» della cella td.c-h."""
    for pezzo in cella.contents:
        if isinstance(pezzo, NavigableString) and pulisci(pezzo):
            return pulisci(pezzo)
    return ""


def leggi_scg_squadre(soup, risultato):
    """Classifica a squadre SCG (pagina «standing»)."""
    tabella = soup.find("table")
    if tabella is None:
        return risultato
    intestazioni = [pulisci(c.get_text(" ")) for c in tabella.find("tr").find_all(["th", "td"])]
    risultato["colonne"] = intestazioni[2:]
    squadra = None
    for tr in tabella.find_all("tr")[1:]:
        classi = " ".join(tr.get("class") or [])
        celle = tr.find_all("td", recursive=False)
        if "members" in classi:
            if squadra is None:
                continue
            # Riga di un componente: [cella vuota (solo nel primo)], nome, giro 1, giro 2, spareggio, [vuota]
            testi = [pulisci(td.get_text(" ")) for td in celle if not td.get("rowspan")]
            if not testi or not testi[0]:
                continue
            squadra["componenti"].append(nuovo_binomio(
                posizione=squadra["posizione"], cavaliere=testi[0], noc=squadra.get("_noc", ""),
                punteggi=testi[1:], squadra=squadra["squadra"]))
            continue
        if len(celle) < 3 or tr.find("a") is None:
            continue
        noc = tr.find(class_="flag-txt")
        squadra = {"squadra": pulisci(tr.find("a").get_text(" ")).replace("Team ", "", 1),
                   "posizione": posizione_da_testo(celle[0].get_text()),
                   "componenti": [], "_noc": pulisci(noc.get_text()) if noc else "",
                   "punteggi": [pulisci(td.get_text(" ")) for td in celle[2:]],
                   "ordine": len(risultato["squadre"]) + 1}
        risultato["squadre"].append(squadra)
    for s_ in risultato["squadre"]:
        for c in s_["componenti"]:
            if c["stato"] == "NC" and s_["posizione"] is not None:
                c["stato"] = ""
    return risultato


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
        # 0.4: pagina della classifica a squadre (nessuna tabella «results»)
        return leggi_scg_squadre(soup, risultato)
    # Solo le righe della tabella principale (nel dressage ci sono tabelline dentro le celle)
    righe = [tr for tr in tabella.find_all("tr") if tr.find_parent("table") is tabella]
    intestazioni = [pulisci(c.get_text(" ")) for c in righe[0].find_all(["th", "td"])] if righe else []
    # Le colonne dei punteggi sono quelle dopo il premio (c-p)
    try:
        inizio = next(i for i, c in enumerate(righe[0].find_all(["th", "td"]))
                      if "c-p" in (c.get("class") or [])) + 1
    except StopIteration:
        inizio = 5
    risultato["colonne"] = intestazioni[inizio:]

    for i, tr in enumerate(righe[1:], start=1):
        celle = tr.find_all("td", recursive=False)
        cella_rider = tr.find("td", class_="c-r")
        if cella_rider is None or len(celle) <= inizio:
            continue
        # Nella riga del cavaliere le celle prima del premio sono: posizione, numero,
        # cavaliere, [cavallo]; la posizione del premio cambia tra salto e dressage
        try:
            dopo_premio = next(j for j, td in enumerate(celle) if "c-p" in (td.get("class") or [])) + 1
        except StopIteration:
            dopo_premio = inizio
        nome = cella_rider.find(class_=re.compile(r"col-xs-10"))
        noc = cella_rider.find(class_="flag-txt")
        cella_cavallo = tr.find("td", class_="c-h")
        if cella_cavallo is None and i + 1 < len(righe):
            # 0.4 · dressage: il cavallo è nella riga successiva
            cella_cavallo = righe[i + 1].find("td", class_="c-h")
        cavallo = nome_cavallo_scg(cella_cavallo) if cella_cavallo is not None else ""
        punteggi = []
        for td in celle[dopo_premio:]:
            for br in td.find_all("br"):
                br.replace_with(" ")
            punteggi.append(pulisci(td.get_text(" ")))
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
# 3. WORLD SPORT TIMING (CHI Ginevra, Spruce Meadows, Pau, gare francesi)
# ---------------------------------------------------------------------------
# Pagina: results.worldsporttiming.com/<anno>/<gara>/competition/<n>/result
# Righe <tr class="line_odd|line_even">: td.table-rk (posizione),
# td.table-number (testiera), div.rider con il link /event/<id>/rider/<ID FEI>,
# span.horse (cavallo), div.flag-XXX (nazione), poi i punteggi
# (td.table-round, td.table-jump-off, td.table-time...).
# Nelle prove a squadre la cella del cavaliere contiene solo «Equipe 8 TEAM ...».
# 0.4 · Completo (Pau): il cavaliere NON ha il link FEI (solo il nome dentro div.rider);
# sotto ogni riga c'è una riga nascosta di dettaglio (class «collapse res_indiv»)
# da saltare; il punteggio finale è dentro un <div class="font-weight-bold"> e il premio
# in <div class="… infos …">: si tolgono solo i div «infos» e «play_video».

def leggi_wst(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "colonne": [], "binomi": [], "squadre": []}

    # Titolo, es. «16 - ROLEX GRAND PRIX – PART OF THE ROLEX GRAND SLAM...» oppure «Show Jumping»
    for tag in soup.find_all(["h1", "h2", "h3", "h4"]):
        testo = pulisci(tag.get_text(" "))
        m = re.match(r"^([A-Z]?\d+)\s*-\s*(.+)$", testo)
        if m:
            risultato["numero"], risultato["prova"] = m.group(1), m.group(2)
            break
    if not risultato["prova"]:
        titoli = [pulisci(t.get_text(" ")) for t in soup.find_all(["h1", "h2", "h3", "h4"])]
        risultato["prova"] = " - ".join(t for t in titoli[:2] if t)

    tabella = soup.find("table")
    if tabella is None:
        return risultato
    prima = tabella.find("tr")
    intestazioni = [pulisci(c.get_text(" ")) for c in prima.find_all(["th", "td"])] if prima else []
    risultato["colonne"] = intestazioni[4:]

    for tr in tabella.find_all("tr", class_=re.compile(r"line_(odd|even)")):
        classi = tr.get("class") or []
        if "res_indiv" in classi or "collapse" in classi:
            continue                                  # riga nascosta di dettaglio (0.4)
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
        # Punteggi: le celle dopo il cavaliere, tranne quelle con la bandiera o il cavallo
        punteggi = []
        for td in celle[3:]:
            if td.find(class_=re.compile(r"\bflag\b")) or td.find("span", class_="horse"):
                continue
            for extra in td.find_all("div"):
                classi_div = " ".join(extra.get("class") or [])
                if "infos" in classi_div or "play_video" in classi_div or "gris" in classi_div:
                    extra.decompose()                  # premio in denaro, icone video
            for br in td.find_all("br"):
                br.replace_with(" ")
            punteggi.append(senza_premio(td.get_text(" ")))
        posizione = posizione_da_testo(celle[0].get_text())
        if link is None and rider is None:
            # Prova a squadre (riga senza cavaliere): la registro come squadra
            nome_squadra = pulisci(celle[2].get_text(" "))
            risultato["squadre"].append({"squadra": nome_squadra, "posizione": posizione,
                                         "componenti": [], "punteggi": punteggi})
            continue
        if link is not None:
            m = re.search(r"/rider/(\d+)", link["href"])
            nome, id_fei = pulisci(link.get_text(" ")), (m.group(1) if m else "")
        else:
            # 0.4 · cavaliere senza link: il nome è il testo di div.rider senza gli span «infos»
            for span in rider.find_all("span"):
                span.decompose()
            nome, id_fei = pulisci(rider.get_text(" ")), ""
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione,
            cavaliere=nome,
            id_fei=id_fei,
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
            finale=punteggi[0],                       # 0.4: il punteggio finale è il totale
            posizione=posizione_da_testo(valore(tr, "total", "place")),
            cavaliere=pulisci(nome.get_text(" ")) if nome else "",
            noc=(svg.get("title") or "").upper() if svg is not None else "",
            cavallo=nome_cavallo,
            punteggi=punteggi,
        ))
    return risultato


# ---------------------------------------------------------------------------
# 5. RECHENSTELLE (completo: Burghley, Luhmühlen 2026, Maryland, Mondiali 2026) · 0.4
# ---------------------------------------------------------------------------
# Classifica individuale: live.rechenstelle.de/<anno>/<gara>/leaderboard<NN>.html
#   righe <tr class="parent0|parent1"> (una per binomio): posizione («1.» o vuota),
#   numero, td.riderCell (span.riderName), bandiera (<img alt="GBR">), td.horseCell
#   (span.horseName), dressage (punti, %, punteggio, posizione), cross (penalità
#   ostacoli, tempo, punteggio, posizione), salto (penalità, tempo), td.borderCell = finale.
#   Sotto ogni riga c'è una riga di dettaglio («child-id…») con i voti dei giudici: si salta.
#   I non classificati hanno nella cella finale (o di una fase) «EL SJ», «RT XC», «NAbSJ»…
# Classifica a squadre: live.rechenstelle.de/<anno>/<gara>/nationcup<NN>.html
#   riga della squadra <tr class="parent…"> con td.ranking («1.»), bandiera, nome in <b>,
#   punteggi dopo dressage / cross / salto, td.totals = totale; sotto, le righe dei componenti
#   «child-id…» (numero, cavaliere, cavallo, punteggi; <s> = punteggio scartato).
# I decimali hanno la virgola («22,4»): li scrivo con il punto, come gli altri siti.

def decimali_col_punto(testo):
    """'22,4' → '22.4' (solo i numeri: le parole restano come sono)."""
    return re.sub(r"(\d),(\d)", r"\1.\2", testo or "")


def stato_rechenstelle(testi):
    """Stato di un binomio non classificato: «EL SJ» → EL, «RT XC» → RT,
    «NAbSJ» (non ammesso al salto dopo la visita veterinaria) → WD."""
    for t in testi:
        if re.search(r"\bNAb", t):
            return "WD"
    return stato_da_celle(testi)


def leggi_rechenstelle(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "colonne": [], "binomi": [], "squadre": []}
    titolo = soup.find("title")
    if titolo:
        # «LeaderBoard · Burghley 2025 · Defender Burghley CCI5*-L» → ultima parte
        risultato["prova"] = pulisci(titolo.get_text()).split("·")[-1].strip()

    righe = soup.find_all("tr", class_=re.compile(r"^parent"))
    squadre = soup.find("td", class_="ranking") is not None or soup.find("td", class_="totals") is not None

    if squadre:
        risultato["prova"] = (risultato["prova"] + " - Team").strip(" -")
        risultato["colonne"] = ["Dopo dressage", "Pos.", "Dopo cross", "Pos.", "Totale", "Pos."]
        for tr in righe:
            celle = tr.find_all("td", recursive=False)
            if len(celle) < 6:
                continue
            immagine = tr.find("img")
            testi = [decimali_col_punto(pulisci(td.get_text(" "))) for td in celle]
            totale = tr.find("td", class_="totals")
            # celle: 0 posizione, 1 bandiera, 2 nome della nazione (maiuscolo → «Great Britain»)
            squadra = {"squadra": pulisci(celle[2].get_text(" ")).title(),
                       "posizione": posizione_da_testo(celle[0].get_text()),
                       "componenti": [], "ordine": len(risultato["squadre"]) + 1,
                       "punteggi": testi[3:], "_noc": (immagine.get("alt") or "").upper() if immagine else ""}
            if totale is not None:
                squadra["finale"] = decimali_col_punto(pulisci(totale.get_text(" ")))
            # Componenti: le righe «child-id<…>» con lo stesso id della squadra
            ident = tr.get("id") or ""
            for figlio in soup.find_all("tr", class_=f"child-{ident}") if ident else []:
                c = figlio.find_all("td", recursive=False)
                if len(c) < 4:
                    continue
                valori = [decimali_col_punto(pulisci(td.get_text(" "))) for td in c[4:]]
                scartato = figlio.find("s") is not None
                squadra["componenti"].append(nuovo_binomio(
                    posizione=squadra["posizione"], cavaliere=pulisci(c[2].get_text(" ")),
                    noc=squadra["_noc"], cavallo=pulisci(c[3].get_text(" ")),
                    punteggi=[v for v in valori if v] + (["(scartato)"] if scartato else []),
                    squadra=squadra["squadra"]))
            risultato["squadre"].append(squadra)
        return risultato

    risultato["colonne"] = ["Dressage punti", "Dressage %", "Dressage", "Pos. dopo dressage",
                            "Cross ostacoli", "Cross tempo", "Dopo cross", "Pos. dopo cross",
                            "Salto ostacoli", "Salto tempo", "Finale"]
    for tr in righe:
        nome = tr.find("span", class_="riderName")
        if nome is None:
            continue
        cavallo = tr.find("span", class_="horseName")
        immagine = tr.find("img")
        celle = tr.find_all("td", recursive=False)
        punteggi = [decimali_col_punto(pulisci(td.get_text(" "))) for td in celle[5:]]
        finale = tr.find("td", class_="borderCell")
        testo_finale = decimali_col_punto(pulisci(finale.get_text(" "))) if finale else ""
        posizione = posizione_da_testo(celle[0].get_text())
        stato = "" if posizione is not None else (stato_rechenstelle(punteggi) or "NC")
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione, stato=stato,
            cavaliere=pulisci(nome.get_text(" ")),
            noc=(immagine.get("alt") or "").upper() if immagine else "",
            cavallo=pulisci(cavallo.get_text(" ")) if cavallo else "",
            punteggi=punteggi,
            finale=testo_finale if posizione is not None else "",
        ))
    return risultato


# ---------------------------------------------------------------------------
# 6. STARTBOX SCORING (completo: Kentucky) · 0.4
# ---------------------------------------------------------------------------
# Pagina «live» dell'ultima gara: realtime5.startboxscoring.com (ATTENZIONE: la stessa pagina
# viene riusata per la gara successiva; per questo in gare_extra.csv la riga ha la colonna
# «controllo» con un testo che deve esserci nella pagina, es. «defender20265»).
# Tabella <table class="competitors">: righe <tr class="parent"> con td#horse e td#rider,
# poi nazione, dressage (punti, %, errori, punteggio, posizione), cross (salto, tempo,
# punteggio, posizione), salto (ostacoli, tempo), finale (punteggio, posizione).
# Non classificati: nella posizione finale «E» (eliminato), «R» (ritirato), «W» (ritirato
# prima della visita), «RF» (caduta). Le righe di sezione («Eliminated On Cross-Country»)
# e le tabelline interne (proprietario, giudici) non hanno td#rider e si saltano.

SIGLE_STARTBOX = {"E": "EL", "EL": "EL", "R": "RT", "RT": "RT", "RET": "RT", "W": "WD", "WD": "WD",
                  "RF": "EL", "DSQ": "DSQ", "D": "DSQ"}


def leggi_startbox(html):
    soup = BeautifulSoup(html, "html.parser")
    risultato = {"prova": "", "numero": "", "binomi": [], "squadre": [],
                 "colonne": ["Dressage punti", "Dressage %", "Errori", "Dressage", "Pos.",
                             "Cross ostacoli", "Cross tempo", "Dopo cross", "Pos.",
                             "Salto ostacoli", "Salto tempo", "Finale", "Pos. finale"]}
    # 0.4.1: nella pagina ci sono DUE tabelle «competitors»: la prima (in alto) è quella dei giudici;
    # quella dei risultati è la tabella «competitors» che contiene le celle td#rider
    tabella = next((t for t in soup.find_all("table", class_="competitors") if t.find("td", id="rider")), None)
    if tabella is None:
        return risultato
    # Nome della prova: la riga di titolo sopra la tabella (es. «… Three Day Event CCI5*-L»)
    for t in soup.find_all(string=re.compile(r"CCI\d\*")):
        risultato["prova"] = pulisci(t)
        break
    for tr in tabella.find_all("tr", class_="parent"):
        rider = tr.find("td", id="rider", recursive=False)
        if rider is None:
            continue                       # righe di sezione e tabelline interne (proprietario, giudici)
        cavallo = tr.find("td", id="horse")
        celle = tr.find_all("td", recursive=False)
        testi = [pulisci(td.get_text(" ")) for td in celle]
        # celle: 0 numero, 1 cavallo, 2 cavaliere, 3 nazione, 4… punteggi; le ultime due = finale, posizione
        punteggi = [t.replace("--", "") for t in testi[4:]]
        ultima = testi[-1].replace("=", "").strip()
        posizione = posizione_da_testo(ultima)
        stato = ""
        if posizione is None:
            stato = SIGLE_STARTBOX.get(ultima.upper(), "") or stato_da_celle(punteggi) or "NC"
        risultato["binomi"].append(nuovo_binomio(
            posizione=posizione, stato=stato,
            cavaliere=pulisci(rider.get_text(" ")),
            noc=testi[3].upper() if len(testi) > 3 else "",
            cavallo=pulisci(cavallo.get_text(" ")) if cavallo else "",
            punteggi=punteggi,
            finale=testi[-2] if posizione is not None and len(testi) > 1 else "",
        ))
    return risultato


# Tabella che collega il nome del fornitore (come in gare_extra.csv) al lettore

# ---------------------------------------------------------------------------
# 7. LONGINES / HIPPODATA IN PDF (0.5): classifiche a squadre dei campionati
# ---------------------------------------------------------------------------
# Alcune classifiche esistono SOLO in PDF (es. Mondiali 2026 di salto a squadre:
# results.hippodata.de/2026/2696/docs/wc26_results_team_championship_final.pdf).
# Il PDF ha testo vero (non immagini), impaginato a blocchi, uno per squadra:
#   riga di testa:  «1   GERMANY (GER) - Chef d'Equipe: Otto Becker   1st Final ...»
#                   (il numero grande a sinistra è la POSIZIONE; la scritta «1st» è uguale per tutti
#                    e non serve; in qualche blocco il nome della nazione è un'immagine e manca)
#   per ogni binomio, due righe:
#       «Coolio 42            Marcus Ehning        LR: 128»           (cavallo a sinistra, cavaliere al centro)
#       «466  bay / 13y / G / ... / 105XB45   1.78   0   0»          (numero di testiera, dettagli con
#                                                                     l'ID FEI del cavallo, tempo, giro 1, giro 2)
#   riga finale:    «136.000 EUR  TEAM TOTAL  3.48  0  1  4.48»      (tempo, giro 1, giro 2, totale)
# I punteggi tra parentesi sono quelli scartati; «EL», «RT», «WD» = eliminato, ritirato, non partito.
# Il lettore usa la POSIZIONE delle parole nella pagina (colonne fisse), non solo il testo.

ID_CAVALLO = re.compile(r"^\d{3}[A-Z]{2}\d{2}$")          # es. 105XB45
NOC_TESTA = re.compile(r"\(([A-Z]{3})\)")


def _righe_di_parole(parole, tolleranza=2.5):
    """Raggruppa le parole della pagina in righe (stessa altezza, ±tolleranza)."""
    righe = []
    for w in sorted(parole, key=lambda w: (round(w["top"]), w["x0"])):
        if righe and abs(righe[-1][0] - w["top"]) <= tolleranza:
            righe[-1][1].append(w)
        else:
            righe.append([w["top"], [w]])
    return [(top, sorted(ws, key=lambda w: w["x0"])) for top, ws in righe]


def leggi_longines_pdf(dati):
    """Classifica a squadre in PDF (Longines/Hippodata). «dati» sono i BYTE del file PDF."""
    import io
    import pdfplumber                         # libreria per leggere il testo dei PDF (requirements.txt)
    risultato = {"prova": "", "numero": "", "colonne": ["Tempo", "Giro 1", "Giro 2", "Totale"],
                 "binomi": [], "squadre": []}
    parole = []                               # tutte le parole del PDF, pagina dopo pagina
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        for n, pagina in enumerate(pdf.pages):
            for w in pagina.extract_words(extra_attrs=["size"]):
                w["top"] += n * 10000         # le pagine una sotto l'altra, così l'ordine resta giusto
                parole.append(w)
    righe = _righe_di_parole(parole)
    # Nome della prova: le prime due righe del PDF (es. «FEI Jumping World Championship – Team ·
    # Overall Team Classification»)
    titolo = [pulisci(" ".join(w["text"] for w in ws)) for _, ws in righe[:2]]
    risultato["prova"] = " · ".join(t for t in titolo if t)[:250]
    squadra = None
    for top, ws in righe:
        testi = [w["text"] for w in ws]
        primo = ws[0]
        # --- inizio di una squadra: numero grande a sinistra (x < 50, carattere ≥ 10.5)
        if primo["x0"] < 50 and primo["text"].isdigit() and primo["size"] >= 10.5:
            testa = pulisci(" ".join(w["text"] for w in ws if 60 < w["x0"] < 420))
            m = NOC_TESTA.search(testa)
            nome = pulisci(testa[:m.start()]) if m else ""
            squadra = {"squadra": nome, "posizione": int(primo["text"]), "componenti": [],
                       "_noc": m.group(1) if m else "", "punteggi": [], "finale": "", "stato": ""}
            risultato["squadre"].append(squadra)
            continue
        if squadra is None:
            continue
        # --- riga del totale della squadra
        if "TOTAL" in testi and "TEAM" in testi:
            alto = next(w["top"] for w in ws if w["text"] == "TOTAL")
            dopo = [w for w in parole if abs(w["top"] - alto) <= 3 and w["x0"] > 420]
            tempo = " ".join(w["text"] for w in dopo if w["x0"] < 462)
            g1 = " ".join(w["text"] for w in dopo if 462 <= w["x0"] < 500)
            g2 = " ".join(w["text"] for w in dopo if 500 <= w["x0"] < 535)
            totale = " ".join(w["text"] for w in dopo if w["x0"] >= 535)
            squadra["punteggi"] = [tempo, g1, g2, totale]
            if totale.upper() in STATI:                 # es. «EL»: squadra eliminata, senza posizione
                squadra["stato"] = SIGLE.get(totale.upper(), totale.upper())
                squadra["posizione"] = None
            else:
                squadra["finale"] = totale
            squadra = None
            continue
        # --- riga dei dettagli di un binomio: numero di testiera a x ≈ 59
        if 50 <= primo["x0"] < 80 and primo["text"].isdigit():
            # cavallo e cavaliere sono nella riga appena sopra (8-18 punti più in alto)
            sopra = [w for t, r in righe if top - 18 <= t <= top - 6 for w in r]
            cavallo = pulisci(" ".join(w["text"] for w in sopra if 80 <= w["x0"] < 220))
            cavaliere = pulisci(" ".join(w["text"] for w in sopra if 220 <= w["x0"] < 375))
            id_cav = next((w["text"] for w in ws if ID_CAVALLO.match(w["text"])), "")
            # tempo e punteggi: parole a destra, alla stessa altezza del numero di testiera (±3 punti)
            # (si cercano tra TUTTE le parole: possono finire in una «riga» diversa da quella dei dettagli)
            vicine = [w for w in parole if abs(w["top"] - primo["top"]) <= 3 and w["x0"] >= 420]
            tempo = " ".join(w["text"] for w in vicine if w["x0"] < 462)
            g1 = " ".join(w["text"] for w in vicine if 462 <= w["x0"] < 500)
            g2 = " ".join(w["text"] for w in vicine if 500 <= w["x0"] < 540)
            punteggi = [tempo, g1, g2]
            stato = stato_da_celle([g1, g2])
            squadra["componenti"].append(nuovo_binomio(
                posizione=None, stato=stato or "-", cavaliere=cavaliere, cavallo=cavallo,
                id_cavallo=id_cav, punteggi=punteggi, squadra=squadra["squadra"]))
            # (stato «-» solo per non far scattare «NC» in nuovo_binomio: nei componenti non serve)
            if squadra["componenti"][-1]["stato"] == "-":
                squadra["componenti"][-1]["stato"] = ""
    # Controllo di sicurezza: se il PDF ha un formato diverso da quello atteso, meglio nessuna riga
    # che righe sbagliate. Si tengono solo le squadre con almeno 3 binomi e con la riga del totale.
    risultato["squadre"] = [q for q in risultato["squadre"]
                            if len(q["componenti"]) >= 3 and q["punteggi"]]
    return risultato


# ---------------------------------------------------------------------------
# 8. ALTRI PDF A SQUADRE (0.6): SCG (Aquisgrana), WST (Spruce Meadows), Blenheim
# ---------------------------------------------------------------------------
# Nazioni scritte per esteso nei PDF → codice CIO (serve quando il PDF non dà il codice)
NAZIONI_NOC = {
    "GERMANY": "GER", "IRELAND": "IRL", "FRANCE": "FRA", "SWITZERLAND": "SUI", "AUSTRIA": "AUT",
    "GREAT BRITAIN": "GBR", "BELGIUM": "BEL", "ITALY": "ITA", "SWEDEN": "SWE", "DENMARK": "DEN",
    "NETHERLANDS": "NED", "THE NETHERLANDS": "NED", "PORTUGAL": "POR", "SPAIN": "ESP",
    "UNITED STATES OF AMERICA": "USA", "USA": "USA", "CANADA": "CAN", "MEXICO": "MEX",
    "BRAZIL": "BRA", "ARGENTINA": "ARG", "AUSTRALIA": "AUS", "NEW ZEALAND": "NZL", "JAPAN": "JPN",
    "NORWAY": "NOR", "FINLAND": "FIN", "POLAND": "POL", "CZECH REPUBLIC": "CZE", "CZECHIA": "CZE",
    "HUNGARY": "HUN", "SAUDI ARABIA": "KSA", "EGYPT": "EGY", "ISRAEL": "ISR", "LUXEMBOURG": "LUX",
    "UNITED ARAB EMIRATES": "UAE", "CHINA": "CHN", "UKRAINE": "UKR", "COLOMBIA": "COL",
    "SOUTH AFRICA": "RSA", "TÜRKIYE": "TUR", "TURKEY": "TUR", "CHILE": "CHI", "QATAR": "QAT",
}


def _noc_da_nome(nome):
    return NAZIONI_NOC.get(pulisci(nome).upper(), "")


def _parole_pdf(dati, x_tolleranza=3):
    """Tutte le parole di un PDF (pagine una sotto l'altra) e il testo riga per riga."""
    import io
    import pdfplumber
    parole, testo = [], []
    with pdfplumber.open(io.BytesIO(dati)) as pdf:
        for n, pagina in enumerate(pdf.pages):
            for w in pagina.extract_words(x_tolerance=x_tolleranza):
                w["top"] += n * 10000
                parole.append(w)
            testo.extend((pagina.extract_text(x_tolerance=x_tolleranza) or "").splitlines())
    return parole, testo


def _tieni_squadre_valide(risultato):
    """Stesso controllo di sicurezza del lettore Longines: almeno 3 binomi e un totale."""
    risultato["squadre"] = [q for q in risultato["squadre"] if len(q["componenti"]) >= 3 and q["punteggi"]]
    return risultato


def _binomio_pdf(cavaliere, cavallo, punteggi, squadra, noc=""):
    """Un componente di squadra: lo stato (EL, RT, WD…) si cerca nei punteggi."""
    b = nuovo_binomio(posizione=None, stato=stato_da_celle(punteggi) or "-", cavaliere=pulisci(cavaliere),
                      noc=noc, cavallo=pulisci(cavallo), punteggi=punteggi, squadra=squadra)
    if b["stato"] == "-":
        b["stato"] = ""
    return b


# --- 8a. SCG Visual (Aquisgrana): «D7 Lambertz Nationenpreis · Team Classification»
#   «1 GERMANY Total: 232.065 € 11.500,00»
#   «305 DENOIX PCH - OLDBG Katharina HEMMER 75.413»     (numero, CAVALLO - libro genealogico, cavaliere, punteggio)
SCG_SQUADRA = re.compile(r"^(\d+)\s+(.+?)\s+Total:\s*([\d.,]+)")
SCG_BINOMIO = re.compile(r"^(\d{1,4})\s+(.+?)\s+-\s+([A-Z]{2,6})\s+(.+?)\s+(\(?[\d.,]+\)?|\(?[A-Z]{2,4}\)?)$")


def leggi_scg_pdf(dati):
    _, righe = _parole_pdf(dati)
    risultato = {"prova": "", "numero": "", "colonne": ["Totale"], "binomi": [], "squadre": []}
    risultato["prova"] = " · ".join(pulisci(r) for r in righe[:3] if pulisci(r))[:250]
    m0 = re.match(r"^([A-Z]{1,2}\d+)\s", righe[0] if righe else "")
    risultato["numero"] = m0.group(1) if m0 else ""
    squadra = None
    for r in righe:
        r = pulisci(r)
        m = SCG_SQUADRA.match(r)
        if m:
            nome = pulisci(m.group(2))
            squadra = {"squadra": nome, "posizione": int(m.group(1)), "componenti": [], "_noc": _noc_da_nome(nome),
                       "punteggi": [m.group(3)], "finale": m.group(3), "stato": ""}
            risultato["squadre"].append(squadra)
            continue
        m = SCG_BINOMIO.match(r)
        if m and squadra is not None:
            squadra["componenti"].append(_binomio_pdf(m.group(4), m.group(2), [m.group(5)], squadra["squadra"],
                                                      squadra["_noc"]))
    return _tieni_squadre_valide(risultato)


# --- 8b. World Sport Timing (Spruce Meadows): «824 - BMO Nations' Cup · International Ring Standings»
#   riga sopra la squadra: penalità «4 0 4» (giro 1, giro 2, totale; «EL» se eliminata)
#   «1. Germany - Chef d'Equipe: Otto BECKER»  (senza numero = squadra senza posizione)
#   «GER 208.64 211.00 211.00»                 (codice e tempi)
#   «606 PEPITA VAN T MEULENHOF BR Daniel DEUSSER 4 0»   (numero, CAVALLO, cavaliere, giro 1, giro 2)
def leggi_wst_pdf(dati):
    parole, righe_testo = _parole_pdf(dati, x_tolleranza=1)
    risultato = {"prova": "", "numero": "", "colonne": ["Giro 1", "Giro 2", "Totale"], "binomi": [], "squadre": []}
    risultato["prova"] = " · ".join(pulisci(r) for r in righe_testo[:2] if pulisci(r))[:250]
    m0 = re.match(r"^(\d+)\s", righe_testo[0] if righe_testo else "")
    risultato["numero"] = m0.group(1) if m0 else ""
    righe = _righe_di_parole(parole)
    squadra = None
    for i, (top, ws) in enumerate(righe):
        testi = [w["text"] for w in ws]
        if "Chef" in testi and any(t.startswith("d'Equipe") for t in testi):
            posizione = None
            if re.match(r"^\d+\.$", ws[0]["text"]) and ws[0]["x0"] < 60:
                posizione = int(ws[0]["text"][:-1])
            nome = pulisci(" ".join(w["text"] for w in ws if 60 < w["x0"] and w["x1"] < ws[testi.index("Chef")]["x0"]))
            nome = nome.rstrip(" -")
            # penalità: riga appena sopra (2-10 punti), parole a destra
            sopra = [w for t, r in righe[max(0, i - 2):i] if 1 <= top - t <= 10 for w in r if w["x0"] > 460]
            g1 = " ".join(w["text"] for w in sopra if w["x0"] < 500)
            g2 = " ".join(w["text"] for w in sopra if 500 <= w["x0"] < 535)
            tot = " ".join(w["text"] for w in sopra if w["x0"] >= 535)
            # codice della nazione: riga subito sotto, parola di 3 lettere maiuscole
            sotto = [w for t, r in righe[i + 1:i + 3] if 0 < t - top <= 14 for w in r]
            noc = next((w["text"] for w in sotto if re.fullmatch(r"[A-Z]{3}", w["text"])), "") or _noc_da_nome(nome)
            stato = ""
            if posizione is None:
                stato = "EL"
            squadra = {"squadra": nome, "posizione": posizione, "componenti": [], "_noc": noc,
                       "punteggi": [g1, g2, tot or ("EL" if stato else "")],
                       "finale": tot or ("EL" if stato else g1), "stato": stato}
            risultato["squadre"].append(squadra)
            continue
        if squadra is None:
            continue
        primo = ws[0]
        if primo["x0"] < 60 and re.fullmatch(r"\d{2,4}", primo["text"]) and len(ws) >= 3:
            # binomio: cavallo (maiuscolo) poi cavaliere; il cavaliere comincia dalla prima parola NON tutta
            # maiuscola (il nome proprio, es. «Daniel»); punteggi a destra (x > 460)
            centro = [w for w in ws[1:] if w["x0"] < 460]
            k = next((j for j, w in enumerate(centro) if re.search(r"[a-zà-ÿ]", w["text"])), len(centro))
            cavallo = " ".join(w["text"] for w in centro[:k]).replace(" - ", "-")
            cavaliere = " ".join(w["text"] for w in centro[k:])
            g1 = " ".join(w["text"] for w in ws if 460 <= w["x0"] < 500)
            g2 = " ".join(w["text"] for w in ws if 500 <= w["x0"] < 535)
            squadra["componenti"].append(_binomio_pdf(cavaliere, cavallo, [g1, g2], squadra["squadra"],
                                                      squadra["_noc"]))
    return _tieni_squadre_valide(risultato)


# --- 8c. Blenheim 2025 (Europei di completo): «Team Results - Final»
#   «GERMANY 124.9 1st» · «Chef d'Equipe: …» · intestazione «No Athlete Horse Dr XC SJ Score»
#   «6 Libussa LÜBBEKE CARAMIA 34 28.3 30.0 13.2 (71.5)»  → le colonne si prendono dalla posizione
#   delle parole dell'intestazione (Athlete, Horse, Dr, XC, SJ, Score)
BLENHEIM_SQUADRA = re.compile(r"^(.+?)\s+([\d.]+)\s+(\d+)(st|nd|rd|th)$")


def leggi_blenheim_pdf(dati):
    parole, righe_testo = _parole_pdf(dati)
    risultato = {"prova": "", "numero": "", "colonne": ["Dressage", "Cross", "Salto", "Totale"],
                 "binomi": [], "squadre": []}
    risultato["prova"] = " · ".join(pulisci(r) for r in righe_testo[:2] if pulisci(r))[:250]
    righe = _righe_di_parole(parole)
    colonne = None                                  # posizioni x delle colonne, dall'intestazione
    squadra = None
    for top, ws in righe:
        testo = pulisci(" ".join(w["text"] for w in ws))
        testi = [w["text"] for w in ws]
        if testi[:3] == ["No", "Athlete", "Horse"]:
            colonne = {w["text"]: w["x0"] for w in ws}
            continue
        m = BLENHEIM_SQUADRA.match(testo)
        if m and not testi[0].isdigit():
            nome = pulisci(m.group(1))
            squadra = {"squadra": nome, "posizione": int(m.group(3)), "componenti": [], "_noc": _noc_da_nome(nome),
                       "punteggi": [m.group(2)], "finale": m.group(2), "stato": ""}
            risultato["squadre"].append(squadra)
            continue
        if squadra is None or colonne is None or not testi[0].isdigit():
            continue
        x_cav, x_dr = colonne["Horse"] - 3, colonne["Dr"] - 8
        cavaliere = " ".join(w["text"] for w in ws[1:] if w["x0"] < x_cav)
        cavallo = " ".join(w["text"] for w in ws if x_cav <= w["x0"] < x_dr)
        def col(da, a):
            return " ".join(w["text"] for w in ws if da <= w["x0"] < a)
        dr = col(x_dr, colonne["XC"] - 8)
        if not re.fullmatch(r"\(?[\d.]+\)?|[A-Z]{2,4}", dr or "-"):
            continue                              # non è una riga di binomio (es. «9 Teams Technical Delegate…»)
        xc = col(colonne["XC"] - 8, colonne["SJ"] - 8)
        sj = col(colonne["SJ"] - 8, colonne["Score"] - 8)
        tot = col(colonne["Score"] - 8, 10000)
        squadra["componenti"].append(_binomio_pdf(cavaliere, cavallo, [dr, xc, sj, tot], squadra["squadra"],
                                                  squadra["_noc"]))
    return _tieni_squadre_valide(risultato)

LETTORI = {
    "LONGINES": leggi_longines,
    "SCG": leggi_scg,
    "WST": leggi_wst,
    "BADMINTON": leggi_badminton,
    "RECHENSTELLE": leggi_rechenstelle,      # 0.4
    "STARTBOX": leggi_startbox,              # 0.4
    "LONGINES_PDF": leggi_longines_pdf,      # 0.5: riceve i BYTE del PDF, non il testo HTML
    "SCG_PDF": leggi_scg_pdf,                # 0.6: squadre di Aquisgrana (dressage)
    "WST_PDF": leggi_wst_pdf,                # 0.6: Nations Cup di Spruce Meadows
    "BLENHEIM_PDF": leggi_blenheim_pdf,      # 0.6: Europei di completo 2025 a squadre
}
