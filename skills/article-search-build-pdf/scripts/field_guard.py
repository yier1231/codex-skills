"""Local field recovery, translation queue and PDF audit. No model calls."""
import argparse, hashlib, ipaddress, json, re, socket, sqlite3, time, unicodedata
from pathlib import Path
from urllib.parse import urlsplit, quote, urlencode
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError
from lxml import html, etree
import fitz

FIELDS = ('abstract','conclusion')
def norm(s):
    return re.sub(r'[\s\u00ad\u200b\ufeff]+','',unicodedata.normalize('NFKC',str(s or '')))
def doi(s):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(s or '').strip().lower())
def valid(s):
    return isinstance(s,str) and bool(s.strip()) and not re.fullmatch(
        r'(?:(?:abstract|conclusions?)\s+)?(?:unavailable|not available|n/?a|none|null|missing|暂无|未获取|[-—.]+)',s.strip(),re.I)
def digest(s):
    return hashlib.sha256(s.strip().encode()).hexdigest()
def clean(s):
    return ' '.join(s.split())
def text(node):
    return clean(''.join(node.itertext()))
def paragraphs(node):
    parts=node.xpath('.//p|.//title|.//h2|.//h3|.//h4|.//h5|.//h6')
    return '\n\n'.join(text(x) for x in parts if text(x)) or text(node)
def heading(s):
    s=re.sub(r'^[\d.\s:()IVX-]+','',clean(s)).strip(' .:').lower()
    if s=='abstract': return 'abstract'
    if re.fullmatch(r'conclusions?(?: (?:and|&) (?:outlook|perspectives|future directions))?|concluding remarks|summary (?:and|&) conclusions?',s):
        return 'conclusion'

def sections(data,xml=False):
    if xml:
        doc=etree.fromstring(data,etree.XMLParser(resolve_entities=False,no_network=True))
        for el in doc.iter():
            if isinstance(el.tag,str): el.tag=etree.QName(el).localname
    else:
        doc=html.fromstring(data.decode('utf-8','replace'))
    for n in doc.xpath('//script|//style|//nav|//footer|//aside'):
        n.getparent().remove(n)
    ids=doc.xpath('//article-meta/article-id[@pub-id-type="doi"]/text()|//meta[@name="citation_doi"]/@content')
    out={}
    for n in doc.xpath('//article-meta/abstract[not(@abstract-type)]'):
        out.setdefault('abstract',paragraphs(n))
    for h in doc.xpath('//body//sec/title|//h1|//h2|//h3|//h4|//h5|//h6'):
        k=heading(text(h))
        if not k or k in out: continue
        if k=='conclusion' and h.xpath('ancestor::abstract|ancestor::*[contains(translate(@id,"ABSTRACT","abstract"),"abstract")]'): continue
        if h.tag=='title':
            body=paragraphs(h.getparent()).removeprefix(text(h)).strip()
        else:
            chunks=[]
            for n in h.itersiblings():
                if not isinstance(n.tag,str): continue
                if re.fullmatch('h[1-6]',n.tag) and n.tag<=h.tag: break
                if n.tag in ('section','sec') and n.xpath('./h2|./h3|./title'): break
                if n.tag in ('p','div','section','ul','ol','h3','h4','h5','h6'): chunks.append(paragraphs(n))
            body='\n\n'.join(chunks).strip()
        if valid(body): out[k]=body
    return ids,out

def pdf_sections(data):
    with fitz.open(stream=data,filetype='pdf') as pdf:
        pages=[p.get_text(sort=True) for p in pdf]
    lines='\n'.join(pages).splitlines()
    out={}
    for i,line in enumerate(lines):
        k=heading(line)
        if not k or k in out: continue
        stop=(r'keywords?|introduction|background' if k=='abstract' else
              r'acknowledg[e]?ments?|references|author contributions|funding|conflicts? of interest|associated content|supporting information|data availability|declaration of competing interest|bibliography')
        for j in range(i+1,len(lines)):
            if re.match(r'^\s*(?:[\d.]+\s*)?(?:'+stop+r')\b',lines[j],re.I):
                out[k]='\n'.join(lines[i+1:j]).strip()
                break
    return pages[0] if pages else '',out

def safe(url):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username or u.port not in (443,None): raise ValueError('unsafe URL')
    if any(not ipaddress.ip_address(x[4][0]).is_global for x in socket.getaddrinfo(u.hostname,443)): raise ValueError('nonpublic')
class Redirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        safe(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)
last={}
def fetch(url):
    safe(url)
    host=urlsplit(url).hostname
    now=time.time()
    wait=last.get(host,0)-now
    if wait>3: raise ValueError('cooldown')
    if wait>0: time.sleep(wait)
    last[host]=time.time()+1.1
    try:
        with build_opener(Redirect()).open(Request(url,headers={'User-Agent':'ArticleSearchPDF/1.0'}),timeout=14) as f:
            data=f.read(32*1024*1024+1)
            if len(data)>32*1024*1024: raise ValueError('large')
            return data
    except HTTPError as e:
        if e.code==429:
            delay=e.headers.get('Retry-After','')
            last[host]=time.time()+(max(1,int(delay)) if delay.isdigit() else 120)
        raise

def recover(row,need,record,fetcher=fetch):
    d=doi(row.get('doi'))
    q=quote(d,safe='/')
    pmc=str(row.get('pmcid') or '').upper()
    full=row.get('full_text',True)
    skipped=set(row.get('attempted',[]))
    def request(label,url,parser):
        if label in skipped or not need: return
        record['attempted'].append(label)
        try:
            found=parser(fetcher(url))
            for k in tuple(need):
                v=found.get(k)
                if valid(v) and len(v.strip())>=35 and not v.rstrip().endswith(('...','…')) and '\ufffd' not in v:
                    record['candidates'][k]={'source':label,'text':v.strip()}
                    need.remove(k)
        except Exception as ex:
            record['errors'][label]=getattr(ex,'code',type(ex).__name__)
    def cross(data):
        m=json.loads(data)['message']
        if doi(m['DOI'])!=d or not m.get('abstract'): return {}
        return {'abstract':paragraphs(html.fromstring('<div>'+m['abstract'].replace('jats:','')+'</div>'))}
    def europe(data):
        nonlocal pmc
        for m in json.loads(data)['resultList']['result']:
            if (d and doi(m.get('doi'))==d) or (not d and m.get('source')=='MED' and str(m['id'])==str(row['pmid'])):
                pmc=pmc or str(m.get('pmcid') or '')
                if m.get('abstractText'): return {'abstract':paragraphs(html.fromstring('<div>'+m['abstractText']+'</div>'))}
        return {}
    def article(data):
        if data.startswith(b'%PDF'):
            first,parts=pdf_sections(data)
            if norm(row['title']).casefold() not in norm(first).casefold(): return {}
            return parts
        xml=data.lstrip().startswith((b'<?xml',b'<article ',b'<article>'))
        ids,parts=sections(data,xml)
        if d and d not in [doi(x) for x in ids]: return {}
        if not d and norm(row['title']).casefold() not in norm(data.decode('utf8','ignore')).casefold(): return {}
        return parts
    if d and 'abstract' in need: request('crossref','https://api.crossref.org/works/'+q,cross)
    if (d or row.get('pmid')) and ('abstract' in need or (full and not pmc)):
        query='DOI:"'+d+'"' if d else 'EXT_ID:'+str(row['pmid'])+' AND SRC:MED'
        request('epmc','https://www.ebi.ac.uk/europepmc/webservices/rest/search?'+urlencode(dict(query=query,resultType='core',format='json')),europe)
    if not full: return
    if re.fullmatch('PMC[0-9]+',pmc):
        request('xml','https://www.ebi.ac.uk/europepmc/webservices/rest/'+pmc+'/fullTextXML',article)
    if d: request('doi','https://doi.org/'+q,article)
    for i,url in enumerate(row.get('public_urls',[])[:2]):
        request('public'+str(i),url,article)

def audit(rows,path):
    errors=[]
    with fitz.open(path) as doc:
        if len(doc)!=len(rows): errors.append([0,'page_count'])
        for i,(r,page) in enumerate(zip(rows,doc),1):
            s=norm(page.get_text())
            links={x.get('uri') for x in page.get_links()}
            for k in ('title','year','journal','authors','doi'):
                value=r.get(k)
                if isinstance(value,list): value=''.join(value)
                if value and norm(value) not in s: errors.append([i,k])
            if not valid(r.get('title')): errors.append([i,'no_title'])
            for link in r.get('links',[]):
                if link not in links: errors.append([i,'link'])
            if r.get('doi') and not any(doi(x)==doi(r['doi']) for x in links if x): errors.append([i,'doi_link'])
            pos=0
            for k in FIELDS:
                if not valid(r.get(k)):
                    if valid(r.get(k+'_zh')): errors.append([i,k+'_orphan'])
                    if not r.get(k+'_reason'): errors.append([i,k+'_unchecked'])
                    if norm(k.capitalize()+' unavailable') not in s: errors.append([i,k+'_placeholder'])
                    continue
                for f in (k,k+'_zh'):
                    v=r.get(f)
                    at=s.find(norm(v),pos) if valid(v) else -1
                    if at<0: errors.append([i,f])
                    else: pos=at+len(norm(v))
            if '\ufffd' in s: errors.append([i,'glyph'])
            if any(not page.rect.contains(fitz.Rect(b[:4])) for b in page.get_text('blocks')): errors.append([i,'bounds'])
    return errors

def run(rows,db,probe=False,fetcher=fetch):
    db.execute('CREATE TABLE IF NOT EXISTS fields (id TEXT, field TEXT, body TEXT, stamp INT, PRIMARY KEY(id,field))')
    review,translate,browser=[],{},[]
    hits=0
    for i,r in enumerate(rows):
        key=json.dumps([doi(r.get('doi')) or str(r.get('pmid') or r.get('arxiv') or ''), norm(r['title']).casefold(),r.get('version',''),str(r.get('year',''))])
        cache=bool(r.get('cache',True) and (doi(r.get('doi')) or r.get('pmid') or r.get('arxiv')))
        need=set()
        for k in FIELDS:
            z=k+'_zh'
            if not valid(r.get(k)):
                r.pop(z,None)
                if r.get(k+'_reason'): continue
            if cache and not valid(r.get(k)) and not r.get('refresh') and (k=='abstract' or r.get('full_text',True)):
                x=db.execute('SELECT body FROM fields WHERE id=? AND field=? AND stamp>?',(key,k,time.time()-30*86400)).fetchone()
                if x:
                    r[k]=x[0]
                    r.pop(z,None)
                    hits+=1
            if not valid(r.get(k)):
                need.add(k)
                continue
            h=digest(r[k])
            if r.get(z+'_hash') not in (None,h): r.pop(z,None)
            if cache:
                db.execute('INSERT OR REPLACE INTO fields VALUES(?,?,?,?)',(key,k,r[k],int(time.time())))
                if not valid(r.get(z)):
                    x=db.execute('SELECT body FROM fields WHERE id=? AND field=?',(h,z)).fetchone()
                    if x: r[z]=x[0]; hits+=1
            if valid(r.get(z)):
                r[z+'_hash']=h
                if cache: db.execute('INSERT OR REPLACE INTO fields VALUES(?,?,?,?)',(h,z,r[z],int(time.time())))
            else:
                translate.setdefault((h,k),{'rows':[],'field':k,'text':r[k]})['rows'].append(i)
        if need:
            item={'row':i,'attempted':[],'errors':{},'candidates':{}}
            if probe: recover(r,need,item,fetcher)
            if item['candidates'] or item['errors']: review.append(item)
            if need: browser.append(dict(row=i,doi=r.get('doi'),title=r['title'],missing=sorted(need)))
    db.commit()
    return {'ready':rows,'review':review,'browser':browser,'translate':list(translate.values())},hits

def main():
    a=argparse.ArgumentParser()
    a.add_argument('action',choices=['probe','queue','audit'])
    a.add_argument('input',type=Path)
    a.add_argument('pdf',nargs='?')
    a.add_argument('--cache',type=Path)
    args=a.parse_args()
    rows=json.loads(args.input.read_text(encoding='utf-8-sig'))
    if not isinstance(rows,list) or not rows: a.error('nonempty JSON array required')
    folder=args.input.parent
    def save(name,data):
        path=folder/(name+'.json')
        tmp=path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data,ensure_ascii=False,indent=1),encoding='utf8')
        tmp.replace(path)
    if args.action=='audit':
        if not args.pdf: a.error('PDF required')
        problems=audit(rows,args.pdf)
        save('issues',problems)
        print(json.dumps({'errors':len(problems),'first':problems[:5]}))
        return int(bool(problems))
    db=sqlite3.connect(args.cache or folder/'fields.sqlite')
    result,hits=run(rows,db,args.action=='probe')
    db.close()
    for name,data in result.items(): save(name,data)
    print(json.dumps(dict({k:len(v) for k,v in result.items()},cache_hits=hits)))
    return 0
if __name__=='__main__':
    raise SystemExit(main())
