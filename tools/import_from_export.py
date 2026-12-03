"""한 번만 쓰는 도구: 워드프레스에서 내보낸 static-preview 화면에서
상품·후기·저널 글·안내 페이지 내용을 꺼내 site/data, site/content 로 옮긴다.

    python -I site/tools/import_from_export.py <static-preview 폴더> <site 폴더>
"""
import html
import json
import os
import re
import shutil
import sys

SRC, SITE = sys.argv[1], sys.argv[2]
THEME_SAMPLE = os.path.join(os.path.dirname(os.path.abspath(SRC)), 'goods-shop-theme', 'assets', 'sample')

PCATS = [('bags', '백'), ('small-leather', '스몰 레더'), ('accessories', '액세서리'), ('objet', '오브제')]
BCATS = [('guide', '가이드'), ('care', '관리'), ('style', '스타일'), ('atelier', '아틀리에'), ('objet', '오브제')]
BCAT_BY_NAME = {n: s for s, n in BCATS}


def read(name):
    with open(os.path.join(SRC, name), encoding='utf-8') as f:
        return f.read()


def main_of(s):
    return s[s.find('<main'):s.find('</main>')]


def text(h):
    h = re.sub(r'<br\s*/?>\s*', '\n', h)
    h = re.sub(r'<[^>]+>', '', h)
    return html.unescape(h).strip()


def won(h):
    m = re.search(r'<bdi>([\d,]+)', h)
    return int(m.group(1).replace(',', '')) if m else None


def clean_html(h):
    h = h.strip()
    h = re.sub(r'\n{2,}', '\n', h)
    return h + '\n'


os.makedirs(os.path.join(SITE, 'data'), exist_ok=True)
for d in ('products', 'posts', 'pages'):
    os.makedirs(os.path.join(SITE, 'content', d), exist_ok=True)
for d in ('products', 'journal', 'home'):
    os.makedirs(os.path.join(SITE, 'images', d), exist_ok=True)

# ---------- 상품 (전체 상품 페이지 순서 그대로) ----------
shop = main_of(read('shop.html'))
order = re.findall(r'<a href="(product-[0-9a-f]+\.html)" class="woocommerce-LoopProduct-link', shop)
products, reviews = [], []
for n, fname in enumerate(order, 1):
    m = main_of(read(fname))
    key = 'p%02d' % n
    name = text(re.search(r'<h1 class="product_title entry-title">(.*?)</h1>', m, re.S).group(1))
    cat = re.search(r'<div id="product-\d+" class="[^"]*product_cat-([a-z-]+)', m).group(1)
    price_html = re.search(r'<p class="price">(.*?)</p>', m, re.S).group(1)
    if '<del' in price_html:
        price = won(re.search(r'<del.*?</del>', price_html, re.S).group(0))
        sale = won(re.search(r'<ins.*?</ins>', price_html, re.S).group(0))
    else:
        price, sale = won(price_html), None
    short = text(re.search(r'woocommerce-product-details__short-description">(.*?)</div>', m, re.S).group(1))
    desc = re.search(r'aria-labelledby="tab-title-description">(.*?)</div>\s*<div class="woocommerce-Tabs-panel', m, re.S).group(1)
    imgs = []
    for k in re.findall(r'<a href="wp-content/uploads/[^"]*?sample-(p\d\d(?:-\d)?)\.jpg">', m):
        if k not in imgs:
            imgs.append(k)
    new_imgs = []
    for i, k in enumerate(imgs):
        dst = key + ('' if i == 0 else '-%d' % (i + 1)) + '.jpg'
        shutil.copyfile(os.path.join(THEME_SAMPLE, k + '.jpg'), os.path.join(SITE, 'images', 'products', dst))
        new_imgs.append(dst)
    with open(os.path.join(SITE, 'content', 'products', key + '.html'), 'w', encoding='utf-8') as f:
        f.write(clean_html(desc))
    products.append({
        'id': key, 'name': name, 'category': cat, 'price': price, 'sale_price': sale, 'price_text': '',
        'short': short, 'images': new_imgs, 'soldout': False, 'hidden': False,
    })
    for li in re.findall(r'<li class="review[^"]*gs-rv" id="li-comment-\d+">(.*?)</li><!-- #comment-## -->', m, re.S):
        who = text(re.search(r'gs-rv__name">(.*?)</span>', li).group(1))
        date = text(re.search(r'<time[^>]*>(.*?)</time>', li).group(1))
        r = float(re.search(r'--r:(\d+)%', li).group(1)) / 20
        body = text(re.search(r'gs-rv__text">(.*?)</div>', li, re.S).group(1))
        reviews.append({'product': key, 'name': who, 'date': date, 'rating': int(round(r)), 'text': body,
                        'verified': 'gs-rv__badge' in li, 'reply': ''})

# ---------- 저널 글 (오래된 글부터 번호) ----------
journal = main_of(read('journal.html'))
cards = re.findall(r'<a class="gs-card" href="(post-[0-9a-f]+\.html)">.*?gs-card__excerpt">(.*?)</span>', journal, re.S)
posts = []
for fname, excerpt in reversed(cards):
    m = main_of(read(fname))
    n = len(posts) + 1
    slug = '%02d' % n
    cat_name = text(re.search(r'<p class="gs-eyebrow"[^>]*>(.*?)</p>', m).group(1))
    title = text(re.search(r'<h1 class="gs-page__title"[^>]*>(.*?)</h1>', m, re.S).group(1))
    date = text(re.search(r'gs-post__meta">(.*?)</p>', m).group(1)).replace(' ', '')
    cover = re.search(r'sample-(journal\d)\.jpg', m).group(1)
    shutil.copyfile(os.path.join(THEME_SAMPLE, cover + '.jpg'), os.path.join(SITE, 'images', 'journal', slug + '.jpg'))
    body = re.search(r'<div class="gs-rich gs-post__body">(.*?)</div>\s*<nav class="gs-post__nav">', m, re.S).group(1)
    with open(os.path.join(SITE, 'content', 'posts', slug + '.html'), 'w', encoding='utf-8') as f:
        f.write(clean_html(body))
    posts.append({'id': slug, 'title': title, 'category': BCAT_BY_NAME[cat_name], 'date': date.rstrip('.'),
                  'excerpt': text(excerpt), 'cover': slug + '.jpg', 'hidden': False})

# ---------- 안내 페이지 ----------
pages = []
for slug in ('about', 'shipping-return', 'terms', 'privacy-policy'):
    m = main_of(read(slug + '.html'))
    title = text(re.search(r'<h1 class="gs-page__title"[^>]*>(.*?)</h1>', m, re.S).group(1))
    body = re.search(r'<div class="gs-page__content[^"]*">(.*)</div>\s*</div>\s*$', m, re.S).group(1)
    cover = ''
    if 'sample-story' in m:
        cover = 'about.jpg'
        shutil.copyfile(os.path.join(THEME_SAMPLE, 'story.jpg'), os.path.join(SITE, 'images', 'home', 'about.jpg'))
    with open(os.path.join(SITE, 'content', 'pages', slug + '.html'), 'w', encoding='utf-8') as f:
        f.write(clean_html(body))
    pages.append({'id': slug, 'title': title, 'cover': cover})

# ---------- 메인 화면 사진 ----------
for k in ('hero1', 'hero1m', 'hero2', 'hero2m', 'hero3', 'hero3m', 'video1', 'video2', 'video3', 'story', 'review'):
    shutil.copyfile(os.path.join(THEME_SAMPLE, k + '.jpg'), os.path.join(SITE, 'images', 'home', k + '.jpg'))


def dump(name, obj):
    with open(os.path.join(SITE, 'data', name), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')


dump('products.json', products)
dump('reviews.json', reviews)
dump('posts.json', posts)
dump('pages.json', pages)
dump('categories.json', {
    'products': [{'id': s, 'name': n} for s, n in PCATS],
    'journal': [{'id': s, 'name': n} for s, n in BCATS],
})
print('products', len(products), 'reviews', len(reviews), 'posts', len(posts), 'pages', len(pages))
