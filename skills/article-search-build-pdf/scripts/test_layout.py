"""Offline synthetic layout fixtures. No scholarly claims."""
import tempfile
from pathlib import Path
import build_pdf as bp

def sample():
    a='The samples include MOF-5, IRMOF-10, IRMOF-14, UiO-66 and HKUST-1. The notation includes Ca²⁺, CO₃²⁻, HPO₄²⁻, ΔG, η, γ̇ and 25 °C.'
    z='测试样品包括 MOF-5、IRMOF-10、IRMOF-14、UiO-66 和 HKUST-1。排版符号包括 Ca²⁺、CO₃²⁻、HPO₄²⁻、ΔG、η、γ̇ 和 25 °C。'
    r=dict(year=2026,journal='Journal of Materials Chemistry A',title='Bilingual layout test for metal–organic frameworks and inorganic ions',authors='M. Example, Hélène Test',doi='10.0000/layout-test',pmid='123456',links=['https://example.org/paper'],abstract=a,abstract_zh=z,conclusion=a,conclusion_zh=z)
    short=dict(r,conclusion=None,conclusion_zh=None,conclusion_reason='test')
    long=dict(r,abstract=(a+' ')*9,abstract_zh=z*9,conclusion=(a+' ')*8,conclusion_zh=z*8)
    return [short,r,long]

def test():
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'layout.pdf'
        rows=sample()
        bp.build(rows,out)
        with bp.fitz.open(out) as doc:
            heights=[round(p.rect.height) for p in doc]
            assert heights[0]<heights[1]<heights[2]
            for p in doc:
                assert abs(p.rect.width-bp.W)<.01
                assert 'IRMOF-10' in p.get_text()
                assert len(p.get_links())>=3
        for bad in ['M O F - 5','bad\ufffd','bad\U0010ffff']:
            try: bp.build([dict(rows[0],title=bad)],out)
            except ValueError: pass
            else: raise AssertionError('bad glyph accepted')
        print('OK',heights)
if __name__=='__main__': test()
