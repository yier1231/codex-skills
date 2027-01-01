import tempfile, sqlite3
from pathlib import Path
import field_guard as c
from copy import deepcopy

def test():
    db=sqlite3.connect(':memory:')
    a='An abstract with two different observations in solution.'
    b='The conclusion includes an independent second observation.'
    row=dict(title='One paper',doi='10.1234/example',year=2025,journal='Test Journal',authors='R. Doe')
    data=f'<html><head><meta name="citation_doi" content="10.1234/example"></head><body><h2>Abstract</h2><p>{a}</p><h2>4. Conclusions and Outlook</h2><p>{b}</p><h2>References</h2><p>other</p></body></html>'.encode()
    xml=f'<article><front><article-meta><abstract><sec><title>Conclusions</title><p>{a}</p></sec></abstract></article-meta></front><body><sec><title>Concluding remarks</title><p>{b}</p></sec></body></article>'.encode()
    assert c.sections(xml,True)[1]['conclusion']==b
    assert c.sections(data)[1]==dict(abstract=a,conclusion=b)
    calls=[]
    def get(url):
        calls.append(url)
        if 'doi.org' in url: return data
        raise TimeoutError
    r=deepcopy(row)
    r['abstract']=a
    out,_=c.run([r],db,True,get)
    assert list(out['review'][0]['candidates'])==['conclusion']
    assert not any('crossref' in u for u in calls)
    out,_=c.run([dict(row,doi='10.1234/other')],db,True,get)
    assert len(out['browser'][0]['missing'])==2
    r.update(abstract_zh='这是摘要。',conclusion=b,conclusion_zh='这是结论。')
    calls.clear()
    c.run([r],db,True,get)
    out,hits=c.run([deepcopy(row)],db,True,get)
    assert hits==4 and not calls and not out['translate']
    r2=dict(r,abstract=a+' Changed.')
    out,_=c.run([r2],db,True,get)
    assert [x['field'] for x in out['translate']]==['abstract'] and not calls
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'p.pdf'
        for omit in ('','abstract_zh','conclusion'):
            doc=c.fitz.open()
            p=doc.new_page()
            for i,(key,val) in enumerate(r.items()):
                if key==omit or key.endswith('_hash'): continue
                p.insert_text((50,50+i*24),str(val),fontname='china-s' if key.endswith('_zh') else 'helv')
            p.insert_link({'kind':c.fitz.LINK_URI,'uri':'https://doi.org/'+row['doi'],'from':c.fitz.Rect(40,60,200,85)})
            doc.save(path)
            doc.close()
            assert c.audit([r],path)==([[1,omit]] if omit else [])
    print('OK')
if __name__=='__main__': test()
