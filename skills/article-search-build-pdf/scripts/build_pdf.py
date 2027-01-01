"""Fixed-width bilingual layout. Output is published only after audit."""
import argparse, json, os, re, tempfile, unicodedata
from pathlib import Path
from functools import lru_cache
from io import BytesIO
from itertools import groupby
from urllib.parse import urlsplit
import fitz
import matplotlib
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from field_guard import audit, valid, norm

W, M = 210*mm, 14*mm
END = W-M
TEAL, NAVY, INK = '#007972','#132F40','#23323B'
FONTS=Path(matplotlib.get_data_path())/'fonts'/'ttf'
for name,path in [('Latin',FONTS/'DejaVuSans.ttf'),('Strong',FONTS/'DejaVuSans-Bold.ttf'),
                  ('Han',BytesIO(fitz.Font('china-s').buffer))]:
    fm.registerFont(TTFont(name,str(path) if isinstance(path,Path) else path))
if os.environ.get('ARTICLE_EXTRA_TTF'):
    fm.registerFont(TTFont('Extra',os.environ['ARTICLE_EXTRA_TTF']))

@lru_cache(None)
def face(ch,bold):
    if ch in '\ufffd\u25a1\u25af\ufffe' or unicodedata.category(ch) in ('Cc','Cs','Co'):
        raise ValueError('Invalid input U+%04X'%ord(ch))
    for f in (['Strong','Latin'] if bold else ['Latin'])+['Han','Extra']:
        if f in fm.getRegisteredFontNames() and fm.getFont(f).face.charToGlyph.get(ord(ch)):
            return f
    raise ValueError('Missing glyph U+%04X; supply ARTICLE_EXTRA_TTF'%ord(ch))

def prepare(s):
    s=unicodedata.normalize('NFC',str(s or ''))
    if re.search(r'(?<![A-Za-z])(?:[A-Z] ){2,}[A-Z] *- *[0-9]',s):
        raise ValueError('Check source for artificial spaces in identifiers')
    return ' '.join(re.sub('[\u200b\ufeff\u00ad]','',s).split())

@lru_cache(32768)
def advance(c,size,bold):
    return fm.stringWidth(c,face(c,bold),size)

def measure(s,size,bold):
    return sum(advance(c,size,bold) for c in s)

# Latin identifiers and chemical formulae stay together whenever they fit.
TOK=re.compile(r"[A-Za-z0-9À-ɏΑ-Ͽµ₀-₉⁰-⁹⁺⁻²³¹]+(?:[-./:‑–_’'][A-Za-z0-9À-ɏΑ-Ͽµ₀-₉⁰-⁹⁺⁻²³¹]+)*|.",re.S)
def wrap(s,width,size,bold):
    line=''
    used=0
    for token in TOK.findall(prepare(s)):
        if token==' ' and not line: continue
        w=measure(token,size,bold)
        if used+w>width and line:
            carry=''
            if token[0] in '，。：；！？、）】》”’％,.;:!?)]' or line[-1] in '（【《“‘(':
                last=TOK.findall(line.rstrip())[-1]
                if len(last)<len(line.rstrip()) and measure(last,size,bold)+w<=width:
                    carry=last
                    line=line.rstrip()[:-len(last)]
            yield line.rstrip()
            line=carry
            used=measure(line,size,bold)
            if token==' ': continue
        if w>width:
            for c in token:
                cw=measure(c,size,bold)
                if used+cw>width:
                    yield line
                    line,used='',0
                line+=c
                used+=cw
        else:
            line+=token
            used+=w
    if line.strip(): yield line.rstrip()

def article_links(r):
    out={}
    def add(url,label):
        if not url: return
        if urlsplit(url).scheme not in ('http','https') or not urlsplit(url).hostname:
            raise ValueError('Invalid article link')
        out.setdefault(url,label)
    if r.get('doi'): add('https://doi.org/'+r['doi'],'DOI  '+r['doi'])
    if r.get('pmid'): add('https://pubmed.ncbi.nlm.nih.gov/'+str(r['pmid'])+'/','PMID  '+str(r['pmid']))
    if r.get('arxiv'): add('https://arxiv.org/abs/'+r['arxiv'],'arXiv  '+r['arxiv'])
    for url in r.get('links',[]):
        if url in out: continue
        add(url,'原文 ↗' if '原文 ↗' not in out.values() else '原文 '+str(len(out)+1)+' ↗')
    return out

def layout(r):
    lines=[]
    y=M
    def put(x,top,s,size,bold=False,color=INK,url=None):
        lines.append((x,top+size,s,size,bold,color,url))
    def block(s,size=10.5,bold=False,color=INK,leading=14.6,x=M):
        nonlocal y
        for line in wrap(s,END-x,size,bold):
            put(x,y,line,size,bold,color)
            y+=leading
    if r.get('year'): put(M,y,str(r['year']),13,True,TEAL)
    start=y
    if r.get('journal'):
        y+=2.5
        block(r['journal'],10,False,NAVY,14,M+57 if r.get('year') else M)
    y=max(y,start+16)+5 if y>start or r.get('year') else y
    block(r['title'],15,True,NAVY,19.8)
    y+=6
    authors=r.get('authors','')
    block(', '.join(authors) if isinstance(authors,list) else authors,9.6,leading=13.3)
    y+=5
    x=M
    for url,label in article_links(r).items():
        if x>M and x+measure(label,9.3,False)>END:
            x=M
            y+=13.5
        for n,line in enumerate(wrap(label,END-M,9.3,False)):
            if n: y+=13.5; x=M
            put(x,y,line,9.3,False,TEAL,url)
            x+=measure(line,9.3,False)+16
    if x>M: y+=13.5
    for k,en,zh in [('abstract','Abstract','摘要'),('conclusion','Conclusions','结论')]:
        if not valid(r.get(k)):
            if not r.get(k+'_reason'): raise ValueError(k+' requires verification')
            y+=9
            block(k.capitalize()+' unavailable',10,False,TEAL)
            continue
        for field,label in ((k,en),(k+'_zh',zh)):
            if not valid(r.get(field)): raise ValueError('Missing '+field)
            y+=8
            block(label,10.6,True,TEAL,15.5)
            for j,para in enumerate(re.split(r'\n\s*\n',r[field].strip())):
                if j: y+=5
                block(para)
    if y+M>14400: raise ValueError('Page exceeds PDF viewer height limit; do not shrink')
    return lines,y+M

def draw(canvas,lines,h):
    canvas.setPageSize((W,h))
    for x,b,s,size,bold,color,url in lines:
        left=x
        canvas.setFillColor(color)
        for font,chars in groupby(s,lambda c:face(c,bold)):
            part=''.join(chars)
            canvas.setFont(font,size)
            canvas.drawString(x,h-b,part)
            x+=fm.stringWidth(part,font,size)
        if x>END+.01: raise ValueError('Horizontal overflow')
        if url: canvas.linkURL(url,(left,h-b-2.2,x,h-b+size),relative=0,thickness=0)
    canvas.showPage()

def inspect_pdf(path,plans):
    with fitz.open(path) as pdf:
        if len(pdf)!=len(plans): raise ValueError('Page count')
        for i,(p,(lines,h)) in enumerate(zip(pdf,plans),1):
            if abs(p.rect.width-W)>.01 or abs(p.rect.height-h)>.01: raise ValueError('Page size')
            if any(not f[1] or f[1]=='n/a' for f in p.get_fonts() if f[2]!='Type1'):
                raise ValueError('Unembedded font')
            if norm(p.get_text())!=norm(''.join(l[2] for l in lines)):
                raise ValueError(f'Page {i}: text mismatch')
            expected=sum(len(line[2]) for line in lines)
            got=[]
            for run in p.get_texttrace():
                for uc,gid,(x,y),rect in run['chars']:
                    if gid==0 or uc==65533: raise ValueError(f'Page {i}: invalid glyph')
                    got.append((uc,x,y,run['size']))
            if len(got)!=expected: raise ValueError(f'Page {i}: character count')
            pos=0
            for x,b,s,size,bold,_,_ in lines:
                for c in s:
                    uc,actual,baseline,fs=got[pos]
                    if uc!=ord(c) or abs(x-actual)>.12 or abs(b-baseline)>.05 or abs(fs-size)>.02:
                        raise ValueError(f'Page {i}: character {pos} font or spacing mismatch')
                    x+=advance(c,size,bold)
                    pos+=1
            p.get_pixmap(matrix=fitz.Matrix(.6,.6))

def build(rows,path):
    if not rows: raise ValueError('Empty input')
    path=Path(path)
    plans=[]
    for index,row in enumerate(rows,1):
        try: plans.append(layout(row))
        except ValueError as exc: raise ValueError(f'Page {index}: {exc}') from exc
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        tmp=Path(td)/'candidate.pdf'
        c=Canvas(str(tmp),pagesize=(W,842),pageCompression=1,initialFontName='Latin')
        for lines,h in plans: draw(c,lines,h)
        c.save()
        inspect_pdf(tmp,plans)
        problems=audit(rows,tmp)
        if problems: raise ValueError(str(problems[:5]))
        os.replace(tmp,path)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('ready')
    ap.add_argument('output')
    a=ap.parse_args()
    rows=json.loads(Path(a.ready).read_text(encoding='utf-8-sig'))
    build(rows,a.output)
    print('Verified pages:',len(rows))
