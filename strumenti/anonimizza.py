#!/usr/bin/env python3
"""Anonimizza i software del Liceo Musicale prima della pubblicazione.
Uso: python3 anonimizza.py CARTELLA_SORGENTI CARTELLA_SITO
Sorgenti attese: orario2627.html organico2627.html aule2627.html orario2728.html
Esce con codice 2 (e non scrive nulla) se resta anche un solo nome reale."""
import re,json,sys,hashlib,os
SRC,OUT=sys.argv[1],sys.argv[2]
FILES={'orario2627.html':'orario-2026-27.html','organico2627.html':'organico-2026-27.html',
       'aule2627.html':'aule-docenti-2026-27.html','orario2728.html':'orario-2027-28.html'}
def seed(f,name):
    s=open(os.path.join(SRC,f)).read(); m=re.search(r'const '+name+r' ?= ?',s)
    return json.JSONDecoder().raw_decode(s[m.end():])[0] if m else None
PART=('De','Del','Dal','Dalla','Della','Di','Da','Lo','La','Le','Li')
o=seed('orario2627.html','SEED') or {}; ro=seed('organico2627.html','ROSTER_SEED') or []
gr=seed('organico2627.html','GROUPS_SEED') or []; ca=seed('organico2627.html','CATTEDRE_SEED') or []
au=seed('aule2627.html','SEED') or {}
SUR=set(); FULL=set()
for t in o.get('teachers',[]):
    m=re.match(r'(.*?) ?\(',t)
    if m and m.group(1).strip() not in ('?','') and 'ore libere' not in t: SUR.add(m.group(1).strip())
for a in o.get('activities',[]):
    for k in ('student','teacher'):
        v=a.get(k) or ''; m=re.match(r"(.*?)\s*(?:[A-Z]\.)?\s*\(",v)
        if m and m.group(1).strip() not in ('?',''): SUR.add(m.group(1).strip())
for s in o.get('students',[]):
    l=re.sub(r'\s*\(.*$','',s['label']); l=re.sub(r' [A-Z]\.$','',l).strip()
    if l: SUR.add(l)
for t in au.get('teachers',[]): SUR.add(t['name'].strip())
for g in gr:
    if g.get('teacher'): SUR.add(g['teacher'].strip().title() if g['teacher'].isupper() else g['teacher'].strip())
    for mb in g.get('members',[]): FULL.add(mb['nome'])
for c in ca:
    if c.get('teacher'): FULL.add(c['teacher'])
    for st in c.get('students',[]): FULL.add(st['nome'])
for r in ro: FULL.add(r['nome'])
SUR={s for s in SUR if s and s!='?' and not re.search(r'\d',s)}
def split_full(n):
    toks=n.split(); 
    for k in range(len(toks),0,-1):
        c=' '.join(toks[:k])
        if c in SUR or c.title() in SUR: return c,toks[k:]
    k=2 if toks[0].title() in PART and len(toks)>2 else 1
    return ' '.join(toks[:k]),toks[k:]
for n in FULL:
    s,_=split_full(n); SUR.add(s.title() if s.isupper() else s)
SURPOOL="""Rossi Ferrari Esposito Bianchi Romano Colombo Ricci Marino Greco Gallo Costa Fontana Caruso Mancini Rizzo Lombardi Moretti Barbieri Testa Mariani Rinaldi Leone Longo Gentile Martinelli Vitale Lombardo Santoro Ferri Fabbri Villa Monti Grassi Parisi Bellini Cattaneo Ferrara Pellegrini Palumbo Sanna Farina Rizzi Marchetti Messina Silvestri Amato Martini Benedettini Riva Donati Valentini Neri Orlando Ruggiero Cristiani Guerra Fiore Marini Pagano Bernardi Ferraro Sala Basile Montanari Morelli Caputo Ventura Mazza Cirillo Silvestro Grasso Pace Mazzoni Galli Coppa Bianco Martino Sorrentino Bassani Ferrero Carbone Riccardi Valente Ruggeri Gatti Pastore Marchi Cocco Piccolo Rota Vitali Giuliani Cavalli Pellegrino Bertolini Rocca Fumagalli Orsini Ferretti Sartorelli Gualtieri Brambilla Melis Lodi Bonetti Tosi Guidi Vianello Bortolin Zennaro Pavan Baldan Trevisan Zanella Furlanetto Bortoletto Carlesso Visentin Scarpa Tonello Gallina Cesaro Moro Rizzato Toffanin Pegoraro Bettin Garbin Lazzarin Borella Sinigaglia Benetton Zampieri Perin Ceccato Varotto Marangon Michielin Peruzzo Fantin Tonin Barison Gobbo Pinton Bertin Righetto Zorzi Favaro Agostini Benvenuti Cappelletti Ottaviani Patrizi Paoletti Fioravanti Acerbi Albani Aldini Ambrosi Anselmi Ardito Aresi Arnaldi Avanzi Bacci Baglioni Baldini Barone Bartoli Battaglia Belli Benassi Berti Bettini Bolla Bonelli Bordin Borghi Bosco Botta Bracco Brera Brunetti Bucci Buzzi Calvi Campana Canale Cappelli Carli Carrara Casali Castelli Ceccarelli Cerri Ciani Colla Conte Corsi Cortese Crespi Damiani Dini Donà Fadda Falco Fava Fedele Ferrante Fiorini Fontanella Forti Franchi Gallo Garofalo Gelmini Ghidini Giorgi Grandi Gregori Guarnieri Lanza Lauro Lazzari Leoni Levi Liguori Lucchesi Maggi Magri Manzoni Marcon Marras Masi Mattei Meloni Merlo Milani Mirabella Molinari Monaco Montani Mori Motta Natali Negri Nobili Olivieri Orlandi Palma Parodi Pasini Pastori Pedrini Penna Pesce Piras Poggi Porta Prati Previti Pucci Quadri Raimondi Ranieri Rapetti Re Ricciardi Righi Rinaldo Roda Rossetti Ruggero Sacchi Salvi Santi Sarti Scotti Serafini Sereni Simonetti Soldati Spada Stella Tamburini Tedeschi Terzi Tirelli Tonelli Toscano Turco Valli Vanni Venturi Verri Viola Zanetti Zucchi""".split()
FNPOOL="""Luca Marta Giorgio Elena Matteo Chiara Paolo Silvia Alberto Laura Simone Anna Fabio Ilaria Nicola Irene Stefano Serena Roberto Valentina Marco Francesca Andrea Giulia Lorenzo Camilla Riccardo Beatrice Tommaso Martina Filippo Sara Davide Alessia Gabriele Noemi Leonardo Greta Mattia Bianca Samuele Elisa Emanuele Ginevra Jacopo Michele Arianna Enrico Rebecca Federico Aurora Pietro Ludovica Alessio Nicole Edoardo Caterina Diego Margherita Cristian Asia Daniele Gaia Giacomo Emma Manuel Sofia Ivan Nina Omar Lia Sebastiano Agata Elia Marianna Ettore Carlotta Vittorio Benedetta Ugo Livia""".split()
REALTOK={w.lower() for s in SUR for w in re.split(r"[ ’']",s)}
SURPOOL=[x for x in dict.fromkeys(SURPOOL) if x.lower() not in REALTOK]
used=set()
def h(x): return int(hashlib.sha1(x.encode()).hexdigest(),16)
def fake_sur(s):
    i=h(s)%len(SURPOOL)
    while SURPOOL[i] in used: i=(i+1)%len(SURPOOL)
    used.add(SURPOOL[i]); return SURPOOL[i]
SURMAP={s:fake_sur(s) for s in sorted(SUR)}
def fn(x): return FNPOOL[h(x)%len(FNPOOL)]
PH={}
for n in FULL:
    s,rest=split_full(n); key=s.title() if s.isupper() else s
    f=SURMAP.get(key) or SURMAP.setdefault(key,fake_sur(key))
    v=f+(' '+' '.join(fn(n+t) if re.fullmatch(r'[A-ZÀ-Ý][A-Za-zÀ-ÿ’\']+',t) else t for t in rest) if rest else '')
    PH[n]=v.upper() if n.isupper() else v
for s,f in SURMAP.items():
    for a,b in ((s,f),(s.upper(),f.upper())): PH[a]=b
    if '’' in s: PH[s.replace('’',"'")]=f; PH[s.replace('’',"'").upper()]=f.upper()
    if "'" in s: PH[s.replace("'",'’')]=f
B=r"(?<![A-Za-zÀ-ÿ])"; A=r"(?![A-Za-zÀ-ÿ])"
rx=re.compile(B+'('+'|'.join(map(re.escape,sorted(PH,key=len,reverse=True)))+')'+A)
# parole comuni che possono coincidere con un cognome in minuscolo nel testo
import os as _o
COMMON=set(_o.environ.get('PAROLE_COMUNI','').split(','))|{w for w in open(_o.path.join(_o.path.dirname(__file__),'parole_comuni.txt')).read().split()}
HEAD='<meta name="robots" content="noindex, nofollow">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n'
out={}; bad={}
for src,dst in FILES.items():
    p=os.path.join(SRC,src)
    if not os.path.exists(p): continue
    t=rx.sub(lambda m:PH[m.group(1)],open(p).read())
    for s in SUR:
        for v in {s,s.upper()}|({s.lower()} if s.lower() not in COMMON else set()):
            t=re.sub(B+re.escape(v)+A,lambda m:SURMAP[s].lower() if m.group(0).islower() else m.group(0),t) if v==s.lower() else t
            n=len(re.findall(B+re.escape(v)+A,t))
            if n: bad.setdefault(dst,{})[v]=n
    # svuota le note sugli allievi (es. esiti, DSA, BES): nel quadro allievi e nei membri dei gruppi
    t=re.sub(r'("nome":"[^"]*"(?:,"[a-z0-9]+":(?:"[^"]*"|null|\d+|true|false))*?,"note":)"[^"]*"',r'\1""',t)
    SENS=r'(?i)"(?:note|nota|notes)": ?"[^"]*\b(dsa|bes|bocciat\w*|ripetent\w*|disabil\w*|104|pei|pdp|certificat\w*|adhd|dislessi\w*|discalcul\w*|non ammess\w*|respint\w*)\b'
    for m in re.finditer(SENS,t): bad.setdefault(dst,{})['nota sensibile: '+m.group(1)]=1
    if '<meta name="robots"' not in t: t=re.sub(r'(<head[^>]*>)',lambda m:m.group(1)+'\n'+HEAD,t,count=1)
    out[dst]=t
if bad:
    print('NOMI REALI RIMASTI — pubblicazione bloccata:',json.dumps(bad,ensure_ascii=False)); sys.exit(2)
os.makedirs(OUT,exist_ok=True)
for d,t in out.items(): open(os.path.join(OUT,d),'w').write(t)
print('OK',len(out),'file,',len(SUR),'cognomi sostituiti')
