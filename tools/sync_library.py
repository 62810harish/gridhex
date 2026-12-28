"""Rebuild the offline HTML's local search data using the same Python vocabulary."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'gridhex-ecc/scripts'
sys.path.insert(0,str(SCRIPTS))
from search_core import load_index


def embed(s):
    return json.dumps(s, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e')


def refresh():
    path = ROOT / 'GridHex ECC Library.html'
    html = path.read_text(encoding='utf8')
    info = json.loads((ROOT/'gridhex-ecc/references/catalog.json').read_text(encoding='utf8'))
    for key, value in [('info',info),('engine',load_index(info['guides']))]:
        head, sep, rest = html.partition('const '+key+'=')
        if not sep:
            raise ValueError("Missing data declaration for "+key)
        end = json.JSONDecoder().raw_decode(rest)[1]
        html = head + sep + embed(value) + rest[end:]
    path.write_text(html, encoding='utf8', newline='\n')


if __name__ == '__main__':
    refresh()
