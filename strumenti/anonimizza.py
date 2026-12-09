#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Anonimizza i software del Liceo Musicale prima della pubblicazione.

Uso: python3 anonimizza.py CARTELLA_SORGENTI CARTELLA_SITO

Sorgenti attese in CARTELLA_SORGENTI (quelle che mancano vengono saltate,
tranne dove indicato):
    orario2627.html     orario, anno in corso        (obbligatoria)
    organico2627.html   organico, anno in corso      (obbligatoria)
    aule2627.html       aule docenti                 (obbligatoria)
    organico2728.html   organico, anno prossimo
    orario2728.html     simulazione gia' con nomi inventati

Come funziona, in breve
-----------------------
1. Raccoglie i nomi veri da TUTTE le sorgenti, non solo da quelle
   dell'anno in corso: un allievo nuovo del 2027/28 non deve poter
   sfuggire solo perche' non c'era l'anno prima.
2. Costruisce due vocabolari: cognome vero -> cognome inventato
   (sempre lo stesso, cosi' le schede restano coerenti fra loro) e
   nome di battesimo vero -> nome inventato.
3. Sostituisce prima i nomi interi, poi i singoli pezzi rimasti. Le
   particelle (Dalla, De, Di...) non si sostituiscono da sole, se no
   si rovinerebbe il testo italiano del programma.
4. Svuota ogni campo di annotazione (note, nota, consNota, statoNota):
   sono testo libero e potrebbero contenere qualunque cosa.
5. Prima di scrivere alcunche' esegue due controlli. Se uno dei due
   fallisce NON scrive nulla ed esce con codice 2.
     A) nessun pezzo di nome vero sopravvive in nessun file;
     B) a maglie chiuse: ogni parola dei nomi di persona nei file
        prodotti deve venire dai serbatoi di fantasia.
"""
import re, json, sys, hashlib, os

SRC, OUT = sys.argv[1], sys.argv[2]

# sorgente -> (file pubblicato, tipo, obbligatoria)
FILES = {
    'orario2627.html':   ('orario-2026-27.html',       'orario',       True),
    'organico2627.html': ('organico-2026-27.html',     'organico',     True),
    'aule2627.html':     ('aule-docenti-2026-27.html', 'aule',         True),
    'organico2728.html': ('organico-2027-28.html',     'organico',     False),
    # gia' costruita con nomi inventati: si controlla soltanto che non
    # contenga nomi veri, non le si impone il serbatoio
    'orario2728.html':   ('orario-2027-28.html',       'simulazione',  False),
}

PART = {'de','del','dal','dalla','delle','della','degli','dei','di','da','do','lo','la',
        'le','li','dall','dell','nell','sull','all','coll','san','santa','santo',
        'van','von','mac','di\u2019',"dell'","dall'","nell'","sull'","all'"}

# ----------------------------------------------------------------- lettura
def leggi(f):
    p = os.path.join(SRC, f)
    return open(p, encoding='utf-8').read() if os.path.exists(p) else None

def seed(testo, nome):
    m = re.search(r'const ' + nome + r' ?= ?', testo)
    if not m: return None
    try: return json.JSONDecoder().raw_decode(testo[m.end():])[0]
    except Exception: return None

def pulisci(v):
    """toglie la parentesi con lo strumento e la sigla di classe"""
    return re.sub(r'\s*\(.*$', '', str(v or '')).strip()

NON_PERSONE = {'?', '', 'ore libere', 'quinte ore libere', 'da assegnare', 'vacante'}

def e_persona(v):
    if not v: return False
    b = v.strip().lower()
    return b not in NON_PERSONE and 'ore libere' not in b and not re.search(r'\d', b)

# --------------------------------------------- raccolta dei nomi veri
INTERI = set()     # nomi completi, come scritti
SOLO_COGNOME = set()

for f, (dst, tipo, _ob) in FILES.items():
    if tipo == 'simulazione': continue        # i suoi nomi sono gia' inventati
    t = leggi(f)
    if t is None: continue
    S = seed(t, 'SEED') or {}
    for x in S.get('teachers', []) or []:
        v = pulisci(x.get('name') if isinstance(x, dict) else x)
        if e_persona(v): SOLO_COGNOME.add(v)
    for x in S.get('students', []) or []:
        v = pulisci(x.get('label') if isinstance(x, dict) else x)
        v = re.sub(r' [A-Z]\.$', '', v).strip()
        if e_persona(v): SOLO_COGNOME.add(v)
    for a in S.get('activities', []) or []:
        for k in ('student', 'teacher'):
            v = pulisci(a.get(k))
            v = re.sub(r' [A-Z]\.$', '', v).strip()
            if e_persona(v): SOLO_COGNOME.add(v)
    for r in seed(t, 'ROSTER_SEED') or []:
        if e_persona(r.get('nome')): INTERI.add(r['nome'].strip())
    for g in seed(t, 'GROUPS_SEED') or []:
        v = (g.get('teacher') or '').strip()
        if e_persona(v): SOLO_COGNOME.add(v.title() if v.isupper() else v)
        for mb in g.get('members', []) or []:
            if e_persona(mb.get('nome')): INTERI.add(mb['nome'].strip())
    for c in seed(t, 'CATTEDRE_SEED') or []:
        if e_persona(c.get('teacher')): INTERI.add(c['teacher'].strip())
        for st in c.get('students', []) or []:
            if e_persona(st.get('nome')): INTERI.add(st['nome'].strip())

if not INTERI and not SOLO_COGNOME:
    print('NESSUN NOME TROVATO nelle sorgenti: non pubblico nulla.'); sys.exit(2)

# --------------------------------- separare cognome e nome di battesimo
COGNOMI = set()          # stringhe cognome, anche composte ("Dalla Rosa")
NOMI = set()             # pezzi di nome di battesimo

for v in SOLO_COGNOME:
    COGNOMI.add(v)

def spezza(n):
    """cognome (eventualmente composto) + resto, usando i cognomi gia' noti"""
    tk = [x for x in re.split(r'\s+', n.strip()) if x]
    if not tk: return n, []
    for k in range(len(tk), 0, -1):
        c = ' '.join(tk[:k])
        if c in COGNOMI or c.title() in COGNOMI: return c, tk[k:]
    k = 2 if tk[0].lower() in PART and len(tk) > 2 else 1
    return ' '.join(tk[:k]), tk[k:]

for n in INTERI:
    c, resto = spezza(n)
    COGNOMI.add(c.title() if c.isupper() else c)
    for x in resto:
        if re.fullmatch(r"[A-Za-zÀ-ÿ'’]{2,}", x):
            NOMI.add(x.title() if x.isupper() else x)

COGNOMI = {c for c in COGNOMI if c and not re.search(r'\d', c)}
NOMI = {x for x in NOMI if x.lower() not in {c.lower() for c in COGNOMI}}

# ------------------------------------------- il vocabolario del programma
# Strumenti, materie, famiglie, sigle, etichette: parole che il software
# usa per conto suo e che non sono nomi di persona, anche quando per caso
# coincidono con un cognome (Viola, Monti...). Non si sostituiscono da
# sole: i nomi interi che le contengono passano lo stesso dal vocabolario
# dei nomi completi, quindi "Viola Marco" diventa comunque un altro nome.
VOCAB = set()
COSTANTI_VOCAB = re.compile(
    r'const ((?:BASE_)?INSTRUMENTS|INSTR_[A-Z]+|FAM[A-Z_]*|LAB[A-Z_]*|LB[A-Z_]*|'
    r'CLASSI_SIDI|CDC[A-Z_]*|COLS|LARGHE|LM_ORDER|STATI|ALL_KEYS|CHIAVI_DATI|'
    r'CLS|KIND_[A-Z]+|LEADER_[A-Z]+|COL_ADD|FILL_SET|BASE) ?= ?')
for f in FILES:
    t = leggi(f)
    if t is None: continue
    for m in COSTANTI_VOCAB.finditer(t):
        try: v = json.JSONDecoder().raw_decode(t[m.end():])[0]
        except Exception: continue
        for parola in re.findall(r"[A-Za-zÀ-ÿ'’]{3,}", json.dumps(v, ensure_ascii=False)):
            VOCAB.add(parola.lower())
VOCAB |= {'arpa','chitarra','clarinetto','fisarmonica','percussioni','pianoforte',
          'sassofono','tromba','trombone','corno','flauto','oboe','fagotto','violino',
          'viola','violoncello','contrabbasso','canto','organo','clavicembalo','tuba',
          'eufonio','basso','batteria','strumenti','strumentale','musicale','musicali',
          'esecuzione','interpretazione','teoria','analisi','composizione','storia',
          'tecnologie','musicologia','armonia','solfeggio','ritmica','corale',
          'chiara','chiaro','scura','scuro','azzurra','azzurro','ambra','verde',
          'rossa','rosso','gialla','giallo','grigia','grigio','bianca','bianco',
          'disposizione','disposizioni','vacante','supplente','ruolo','potenziamento',
          'sostegno','completamento','cattedra','cattedre','laboratorio','laboratori',
          'allievo','allievi','docente','docenti','classe','classi','strumento',
          'lezione','lezioni','musica','insieme','coro','orchestra','banda','teoria',
          'analisi','composizione','storia','tecnologie','esecuzione','interpretazione',
          'lunedi','martedi','mercoledi','giovedi','venerdi','sabato','domenica',
          'gennaio','febbraio','marzo','aprile','maggio','giugno','luglio','agosto',
          'settembre','ottobre','novembre','dicembre','ritirato','trasferito',
          'ammesso','frequentante','sospeso','giudizio','note','nota','liberatoria',
          'consenso','riepilogo','totale','fabbisogno','organico','orario','aula','aule'}

# ------------------------------------------------------- i serbatoi
SURPOOL = """Rossi Ferrari Esposito Bianchi Romano Colombo Ricci Marino Greco Gallo Costa Fontana Caruso Mancini Rizzo Lombardi Moretti Barbieri Testa Mariani Rinaldi Leone Longo Gentile Martinelli Vitale Lombardo Santoro Ferri Fabbri Villa Monti Grassi Parisi Bellini Cattaneo Ferrara Pellegrini Palumbo Sanna Farina Rizzi Marchetti Messina Silvestri Amato Martini Benedettini Riva Donati Valentini Neri Orlando Ruggiero Cristiani Guerra Fiore Marini Pagano Bernardi Ferraro Sala Basile Montanari Morelli Caputo Ventura Mazza Cirillo Silvestro Grasso Pace Mazzoni Galli Coppa Bianco Martino Sorrentino Bassani Ferrero Carbone Riccardi Valente Ruggeri Gatti Pastore Marchi Cocco Piccolo Rota Vitali Giuliani Cavalli Pellegrino Bertolini Rocca Fumagalli Orsini Ferretti Sartorelli Gualtieri Brambilla Melis Lodi Bonetti Tosi Guidi Vianello Bortolin Zennaro Pavan Baldan Trevisan Zanella Furlanetto Bortoletto Carlesso Visentin Scarpa Tonello Gallina Cesaro Moro Rizzato Toffanin Pegoraro Bettin Garbin Lazzarin Borella Sinigaglia Benetton Zampieri Perin Ceccato Varotto Marangon Michielin Peruzzo Fantin Tonin Barison Gobbo Pinton Bertin Righetto Zorzi Favaro Agostini Benvenuti Cappelletti Ottaviani Patrizi Paoletti Fioravanti Acerbi Albani Aldini Ambrosi Anselmi Ardito Aresi Arnaldi Avanzi Bacci Baglioni Baldini Barone Bartoli Battaglia Belli Benassi Berti Bettini Bolla Bonelli Bordin Borghi Bosco Botta Bracco Brera Brunetti Bucci Buzzi Calvi Campana Canale Cappelli Carli Carrara Casali Castelli Ceccarelli Cerri Ciani Colla Conte Corsi Cortese Crespi Damiani Dini Donà Fadda Falco Fava Fedele Ferrante Fiorini Fontanella Forti Franchi Garofalo Gelmini Ghidini Giorgi Grandi Gregori Guarnieri Lanza Lauro Lazzari Leoni Levi Liguori Lucchesi Maggi Magri Manzoni Marcon Marras Masi Mattei Meloni Merlo Milani Mirabella Molinari Monaco Montani Mori Motta Natali Negri Nobili Olivieri Orlandi Palma Parodi Pasini Pastori Pedrini Penna Pesce Piras Poggi Porta Prati Previti Pucci Quadri Raimondi Ranieri Rapetti Ricciardi Righi Rinaldo Roda Rossetti Ruggero Sacchi Salvi Santi Sarti Scotti Serafini Sereni Simonetti Soldati Spada Stella Tamburini Tedeschi Terzi Tirelli Tonelli Toscano Turco Valli Vanni Venturi Verri Viola Zanetti Zucchi Albertini Amadori Angeli Argenti Baroni Bellotti Beltrame Bergamo Bertoldi Biasin Bonato Bonvicini Brasola Busatto Callegari Camporese Canazza Capuzzo Carraro Casagrande Cavinato Cecchin Celeghin Chinellato Cibin Codato Comin Corò Cusinato Danese Destro Doro Fabris Faggian Falcaro Fasolo Favero Franceschini Frasson Gabrieli Galeazzo Gardin Gasparini Geremia Giacomin Girardi Gottardo Granzotto Griggio Guzzo Lago Lanzoni Lievore Lion Longato Lovato Magagna Maggiolo Malvestio Manfrin Marcato Mardegan Masiero Mason Mattiello Menegazzo Milan Modolo Montin Morandi Munari Nardo Negrisolo Nicoletti Padovan Pagin Palmieri Panizzolo Pasqualin Pattaro Pavanello Penzo Perozzo Piva Polato Ponchio Prearo Quaggio Ragazzo Rampazzo Rasia Rebellato Rigoni Rossato Rubin Ruffato Sabbadin Saggin Salmaso Sandon Santinello Sartori Savio Scapin Schiavon Segato Sgarbossa Simioni Soranzo Sperandio Squizzato Stecca Stocco Tasca Tognon Tomasi Toniolo Torresan Trentin Turato Vallese Vedovato Verza Zaggia Zanchin Zandonà Zanin Zaramella Zilio Zoppelletto""".split()

FNPOOL = """Luca Marta Giorgio Elena Matteo Chiara Paolo Silvia Alberto Laura Simone Anna Fabio Ilaria Nicola Irene Stefano Serena Roberto Valentina Marco Francesca Andrea Giulia Lorenzo Camilla Riccardo Beatrice Tommaso Martina Filippo Sara Davide Alessia Gabriele Noemi Leonardo Greta Mattia Bianca Samuele Elisa Emanuele Ginevra Jacopo Michele Arianna Enrico Rebecca Federico Aurora Pietro Ludovica Alessio Nicole Edoardo Caterina Diego Margherita Cristian Asia Daniele Gaia Giacomo Emma Manuel Sofia Ivan Nina Omar Lia Sebastiano Agata Elia Marianna Ettore Carlotta Vittorio Benedetta Ugo Livia Adele Amedeo Azzurra Celeste Cesare Cloe Corrado Dafne Delia Dora Egidio Fiamma Gloria Guido Ida Igor Ines Isabella Ivo Lavinia Leandro Linda Loris Maurizio Melania Mirko Morena Nadia Oliviero Ornella Oscar Patrizio Perla Quirino Raoul Rita Rosalia Rudy Selene Sibilla Siro Tamara Tiziano Ubaldo Valerio Vera Viola Walter Zeno Zoe""".split()

# una parola del serbatoio non deve coincidere con un pezzo di nome vero
PEZZI_VERI = {w.lower() for c in COGNOMI for w in re.split(r"[ '’]", c)} | \
             {x.lower() for x in NOMI}
SURPOOL = [x for x in dict.fromkeys(SURPOOL) if x.lower() not in PEZZI_VERI]
FNPOOL  = [x for x in dict.fromkeys(FNPOOL)  if x.lower() not in PEZZI_VERI]
if len(SURPOOL) < len(COGNOMI):
    print('SERBATOIO COGNOMI TROPPO PICCOLO: %d inventati per %d veri'
          % (len(SURPOOL), len(COGNOMI))); sys.exit(2)
if not FNPOOL:
    print('SERBATOIO NOMI VUOTO'); sys.exit(2)

def h(x): return int(hashlib.sha1(x.encode('utf-8')).hexdigest(), 16)

usati = set()
def inventa_cognome(c):
    i = h(c) % len(SURPOOL)
    while SURPOOL[i] in usati: i = (i + 1) % len(SURPOOL)
    usati.add(SURPOOL[i]); return SURPOOL[i]

SURMAP = {c: inventa_cognome(c) for c in sorted(COGNOMI)}
FNMAP  = {x: FNPOOL[h('nome:' + x.lower()) % len(FNPOOL)] for x in sorted(NOMI)}
POOL = {w.lower() for w in SURPOOL} | {w.lower() for w in FNPOOL}

# ------------------------------------------- vocabolario di sostituzione
def con_caso(orig, nuovo):
    if orig.isupper(): return nuovo.upper()
    if orig.islower(): return nuovo.lower()
    return nuovo

PH = {}
def registra(vero, finto):
    # anche la forma tutta minuscola: compare nelle parole chiave della
    # guida e in qualche identificativo. Le parole italiane comuni
    # vengono poi tolte piu' sotto, quando si costruisce l'espressione.
    for v in {vero, vero.upper(), vero.title(), vero.lower()}:
        PH.setdefault(v, con_caso(v, finto))
    for a, b in (('’', "'"), ("'", '’')):
        if a in vero:
            PH.setdefault(vero.replace(a, b), finto)
            PH.setdefault(vero.replace(a, b).upper(), finto.upper())

# 1) nomi interi (cosi' "Rossi Mario Luigi" resta coerente)
for n in INTERI:
    c, resto = spezza(n)
    chiave = c.title() if c.isupper() else c
    f = SURMAP.get(chiave) or SURMAP.get(c) or inventa_cognome(chiave)
    SURMAP.setdefault(chiave, f)
    pezzi = []
    for x in resto:
        if re.fullmatch(r"[A-Za-zÀ-ÿ'’]{2,}", x):
            k = x.title() if x.isupper() else x
            pezzi.append(con_caso(x, FNMAP.get(k) or FNMAP.setdefault(k, FNPOOL[h('nome:' + k.lower()) % len(FNPOOL)])))
        else:
            pezzi.append(x)
    registra(n, (f + (' ' + ' '.join(pezzi) if pezzi else '')))

# 2) cognomi da soli (mai una particella isolata, mai una parola del programma)
for c, f in SURMAP.items():
    if c.lower() in PART or c.lower() in VOCAB: continue
    registra(c, f)
# 2b) i pezzi dei cognomi composti: senza questo, in "Dalla Rosa" la
#     parola "Rosa" da sola resterebbe in giro
for c, f in SURMAP.items():
    pezzi = [x for x in re.split(r"[ \u2019']", c) if x]
    if len(pezzi) < 2: continue
    for x in pezzi:
        if x.lower() in PART or x.lower() in VOCAB or len(x) < 3: continue
        registra(x, f)

# 3) nomi di battesimo da soli
for x, f in FNMAP.items():
    if x.lower() in PART or x.lower() in VOCAB: continue
    registra(x, f)

COMUNI = {w.strip().lower() for w in
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            'parole_comuni.txt'), encoding='utf-8').read().split()
          if w.strip()}
COMUNI |= {w.strip().lower() for w in os.environ.get('PAROLE_COMUNI', '').split(',') if w.strip()}

# la forma minuscola si sostituisce solo se non e' una parola italiana comune
CHIAVI = [k for k in PH if not (k.islower() and (k.lower() in COMUNI or k.lower() in VOCAB))]
B, A = r"(?<![A-Za-zÀ-ÿ'’])", r"(?![A-Za-zÀ-ÿ'’])"
rx = re.compile(B + '(' + '|'.join(map(re.escape, sorted(CHIAVI, key=len, reverse=True))) + ')' + A)

# --------------------------------------------------- note da svuotare
CAMPI_NOTA = re.compile(r'"([A-Za-z]*[Nn]ot[ae]s?)"\s*:\s*"(?:[^"\\]|\\.)*"')

# Dentro un campo nome capita un appunto fra parentesi ("(spostata da...)"):
# e' testo libero e puo' contenere qualunque cosa, quindi va via. Le
# parentesi buone sono quelle di una parola sola: "(pf)", "(3AM)".
PARENTESI_LIBERA = re.compile(
    r'("(?:nome|teacher|student|label)"\s*:\s*"[^"]*?)\s*\([^)"]*\s[^)"]*\)')
SENSIBILI = re.compile(r'(?i)\b(dsa|bes|bocciat\w*|ripetent\w*|disabil\w*|'
                       r'legge ?104|pei|pdp|adhd|dislessi\w*|discalcul\w*|'
                       r'non ammess\w*|respint\w*|certificazione)\b')

HEAD = ('<meta name="robots" content="noindex, nofollow">\n'
        '<meta name="apple-mobile-web-app-capable" content="yes">\n'
        '<meta name="mobile-web-app-capable" content="yes">\n')

# ------------------------------------------------------- elaborazione
prodotti, problemi = {}, {}

for f, (dst, tipo, obbl) in FILES.items():
    t = leggi(f)
    if t is None:
        if obbl:
            print('SORGENTE OBBLIGATORIA MANCANTE: ' + f); sys.exit(2)
        continue
    t = rx.sub(lambda m: PH[m.group(1)], t)
    t = CAMPI_NOTA.sub(lambda m: '"%s":""' % m.group(1), t)
    for _ in range(3):
        t2 = PARENTESI_LIBERA.sub(r'\1', t)
        if t2 == t: break
        t = t2
    if '<meta name="robots"' not in t:
        t = re.sub(r'(<head[^>]*>)', lambda m: m.group(1) + '\n' + HEAD, t, count=1)
    prodotti[dst] = (t, tipo)

# ------------------------------------- controllo A: nessun pezzo vero
DA_CERCARE = {w for c in COGNOMI for w in re.split(r"[ '’]", c)} | set(NOMI)
DA_CERCARE = {w for w in DA_CERCARE
              if len(w) >= 3 and w.lower() not in PART
              and w.lower() not in COMUNI and w.lower() not in VOCAB}

for dst, (t, tipo) in prodotti.items():
    basso = t.lower()
    for w in DA_CERCARE:
        if re.search(B + re.escape(w.lower()) + A, basso):
            problemi.setdefault(dst, []).append(
                'pezzo di nome vero %s·%d' % (w[0].upper(), len(w)))

# --------------------------- controllo B: a maglie chiuse sui nomi usciti
AMMESSE = POOL | PART | VOCAB | {'ore','libere','quinte','str','lez','big','band',
                                 'assegnare','della','nessun','nessuna'}

def persone_nel_testo(t, tipo):
    fuori = []
    S = seed(t, 'SEED') or {}
    voci = []
    for x in S.get('teachers', []) or []:
        voci.append(pulisci(x.get('name') if isinstance(x, dict) else x))
    for x in S.get('students', []) or []:
        voci.append(pulisci(x.get('label') if isinstance(x, dict) else x))
    for a in S.get('activities', []) or []:
        voci += [pulisci(a.get('student')), pulisci(a.get('teacher'))]
    for r in seed(t, 'ROSTER_SEED') or []: voci.append(pulisci(r.get('nome')))
    for g in seed(t, 'GROUPS_SEED') or []:
        voci.append(pulisci(g.get('teacher')))
        voci += [pulisci(m.get('nome')) for m in (g.get('members') or [])]
    for c in seed(t, 'CATTEDRE_SEED') or []:
        voci.append(pulisci(c.get('teacher')))
        voci += [pulisci(s.get('nome')) for s in (c.get('students') or [])]
    for v in voci:
        for tok in re.split(r"[\s/.,]+", v or ''):
            tok = tok.strip("'’\"-")
            if len(tok) < 3 or not re.fullmatch(r"[A-Za-zÀ-ÿ'’]+", tok): continue
            if tok.lower() in AMMESSE: continue
            fuori.append(tok)
    return fuori

for dst, (t, tipo) in prodotti.items():
    if tipo == 'simulazione':          # nomi inventati da un'altra fonte
        continue
    fuori = persone_nel_testo(t, tipo)
    for tok in sorted(set(fuori)):
        problemi.setdefault(dst, []).append(
            'parola fuori serbatoio %s·%d' % (tok[0].upper(), len(tok)))

# ------------------------------- controllo C: annotazioni sensibili rimaste
for dst, (t, tipo) in prodotti.items():
    for m in CAMPI_NOTA.finditer(t):
        if len(m.group(0)) > len(m.group(1)) + 6:
            problemi.setdefault(dst, []).append('annotazione non svuotata')
            break
    # le parole sensibili si cercano SOLO dentro i campi di annotazione,
    # non nel testo del programma, che parla legittimamente di bocciati
    for m in CAMPI_NOTA.finditer(t):
        if SENSIBILI.search(m.group(0)):
            problemi.setdefault(dst, []).append('dato sensibile in un\'annotazione')
            break

# ------------------------------------------------------------- esito
if problemi:
    print('PUBBLICAZIONE BLOCCATA — residui reali:')
    for dst, lista in problemi.items():
        conta = {}
        for x in lista: conta[x] = conta.get(x, 0) + 1
        print('  %s: %s' % (dst, '; '.join('%s (x%d)' % (k, v) if v > 1 else k
                                           for k, v in sorted(conta.items()))))
    sys.exit(2)

os.makedirs(OUT, exist_ok=True)
for dst, (t, _tipo) in prodotti.items():
    open(os.path.join(OUT, dst), 'w', encoding='utf-8').write(t)
print('OK: %d file prodotti, %d cognomi e %d nomi sostituiti'
      % (len(prodotti), len(SURMAP), len(FNMAP)))
