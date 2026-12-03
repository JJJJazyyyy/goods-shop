"""상품 하나를 맨 앞에 추가한다. 사진은 images/products/ 로 옮기면서 JPG로 바꾸고 크기를 줄인다.

    python tools/add_product.py --name "데일리 토트 32 — 카멜" --category bags --price 389000 \
        --short "한 줄 소개" --photos 사진1.jpg 사진2.jpg 사진3.jpg

    가격 대신 문구:   --price-text "가격 문의"
    할인가:          --price 299000 --sale-price 269000
    상세 설명 글:     --desc-file 설명.html  (없으면 사진만 있는 상품)
    id 직접 정하기:   --id p13  (안 주면 p01, p02 … 다음 번호)
"""
import argparse
import json
import os
import re
import shutil
import sys

from PIL import Image, ImageOps

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:
    pass
try:
    import pillow_heif  # 아이폰 HEIC 사진용 (있으면 씀)
    pillow_heif.register_heif_opener()
except ImportError:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ap = argparse.ArgumentParser()
ap.add_argument('--name', required=True)
ap.add_argument('--category', required=True)
ap.add_argument('--price', type=int)
ap.add_argument('--sale-price', type=int)
ap.add_argument('--price-text', default='')
ap.add_argument('--short', default='')
ap.add_argument('--photos', nargs='+', required=True)
ap.add_argument('--desc-file')
ap.add_argument('--id')
ap.add_argument('--soldout', action='store_true')
a = ap.parse_args()

with open(os.path.join(ROOT, 'data', 'categories.json'), encoding='utf-8') as f:
    cats = {c['id']: c['name'] for c in json.load(f)['products']}
if a.category not in cats:
    sys.exit('[오류] 카테고리 "%s"가 없어요. 있는 것: %s' % (a.category, ', '.join('%s(%s)' % kv for kv in cats.items())))
if a.price is None and not a.price_text:
    sys.exit('[오류] --price 또는 --price-text 중 하나는 있어야 해요.')

path = os.path.join(ROOT, 'data', 'products.json')
with open(path, encoding='utf-8') as f:
    products = json.load(f)
used = {p['id'] for p in products}
pid = a.id
if not pid:
    n = max([int(m.group(1)) for p in products for m in [re.fullmatch(r'p(\d+)', p['id'])] if m] + [0]) + 1
    pid = 'p%02d' % n
if pid in used:
    sys.exit('[오류] id "%s"는 이미 있어요.' % pid)

names = []
for i, src in enumerate(a.photos):
    if not os.path.exists(src):
        sys.exit('[오류] 사진 파일이 없어요: %s' % src)
    dst = pid + ('' if i == 0 else '-%d' % (i + 1)) + '.jpg'
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        im.thumbnail((2000, 2500), Image.LANCZOS)
        im.save(os.path.join(ROOT, 'images', 'products', dst), 'JPEG', quality=88, optimize=True)
    names.append(dst)

if a.desc_file:
    shutil.copyfile(a.desc_file, os.path.join(ROOT, 'content', 'products', pid + '.html'))

products.insert(0, {
    'id': pid, 'name': a.name, 'category': a.category, 'price': a.price, 'sale_price': a.sale_price,
    'price_text': a.price_text, 'short': a.short, 'images': names, 'soldout': a.soldout, 'hidden': False,
})
with open(path, 'w', encoding='utf-8') as f:
    json.dump(products, f, ensure_ascii=False, indent=2)
    f.write('\n')
print('추가했어요: %s "%s" (사진 %d장). 이제 python build.py 로 확인하세요.' % (pid, a.name, len(names)))
