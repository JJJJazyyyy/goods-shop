"""dist/ 안의 모든 페이지를 훑어 깨진 링크·사진을 찾는다.  python tools/check_links.py"""
import os
import re
import sys
from urllib.parse import unquote, urlsplit

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:
    pass

DIST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'dist')
bad = []
pages = [f for f in os.listdir(DIST) if f.endswith('.html')]
for f in pages:
    s = open(os.path.join(DIST, f), encoding='utf-8').read()
    for ref in re.findall(r'(?:href|src|srcset)="([^"]+)"', s):
        if ref.startswith(('http', 'mailto:', 'tel:', '#', 'data:')):
            continue
        path = unquote(urlsplit(ref).path)
        if not path:
            continue
        if not os.path.exists(os.path.join(DIST, path)):
            bad.append((f, ref))
for f, ref in bad:
    print('[깨짐] %s → %s' % (f, ref))
print('페이지 %d개 검사, 깨진 링크 %d개' % (len(pages), len(bad)))
sys.exit(1 if bad else 0)
