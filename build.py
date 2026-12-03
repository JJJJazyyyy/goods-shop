"""쇼핑몰 HTML 만들기.

data/*.json(상품·후기·글·설정) + content/*.html(상세 설명·글 본문) + images/ 를 읽어
dist/ 폴더에 완성된 홈페이지를 만든다. 사용법은 README.md / CLAUDE.md 참고.

    python build.py            # dist/ 새로 만들기
    python build.py --check    # 만들지 않고 데이터 검사만
"""
import html
import json
import os
import re
import shutil
import sys
from datetime import date

try:
    from PIL import Image, ImageOps
except ImportError:  # pragma: no cover
    sys.exit('Pillow가 필요해요: pip install pillow')

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except AttributeError:  # pragma: no cover
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(ROOT, 'dist')
CHECK_ONLY = '--check' in sys.argv
PROBLEMS, WARNINGS = [], []


# ------------------------------------------------------------------ 데이터 읽기
def load(name):
    path = os.path.join(ROOT, 'data', name)
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        sys.exit('[오류] %s 형식이 깨졌어요 (%d번째 줄 근처): %s' % (name, e.lineno, e.msg))


def content(kind, key):
    path = os.path.join(ROOT, 'content', kind, key + '.html')
    if not os.path.exists(path):
        return ''
    with open(path, encoding='utf-8') as f:
        text = f.read().strip()
    # 본문 속 {{상호}} {{대표}} {{고객센터}} {{이메일}} {{브랜드}} 등은 site.json 값으로 바꾼다
    values = dict(S.get('biz', {}), 브랜드=S.get('brand', ''))
    return re.sub(r'\{\{([^{}]+)\}\}', lambda m: html.escape(str(values.get(m.group(1).strip(), m.group(0)))), text)


S = load('site.json')
CATS = load('categories.json')
PRODUCTS = [p for p in load('products.json') if not p.get('hidden')]
REVIEWS = load('reviews.json')
POSTS = [p for p in load('posts.json') if not p.get('hidden')]
PAGES = load('pages.json')

PCAT = {c['id']: c['name'] for c in CATS['products']}
BCAT = {c['id']: c['name'] for c in CATS['journal']}
PROD = {p['id']: p for p in PRODUCTS}
KAKAO = (S.get('kakao_url') or '').strip()
DOMAIN = (S.get('domain') or '').strip().lower().replace('https://', '').replace('http://', '').strip('/')
BASE = ('https://' + DOMAIN + '/') if DOMAIN else ''

# ------------------------------------------------------------------ 검사
ids = set()
for p in PRODUCTS:
    pid = p.get('id', '')
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', pid):
        PROBLEMS.append('상품 id "%s"는 영어 소문자·숫자·-만 쓸 수 있어요.' % pid)
    if pid in ids:
        PROBLEMS.append('상품 id "%s"가 두 번 있어요.' % pid)
    ids.add(pid)
    if p.get('category') not in PCAT:
        PROBLEMS.append('상품 %s: 카테고리 "%s"가 categories.json에 없어요.' % (pid, p.get('category')))
    if not p.get('images'):
        PROBLEMS.append('상품 %s: 사진이 한 장도 없어요.' % pid)
    for img in p.get('images', []):
        if not os.path.exists(os.path.join(ROOT, 'images', 'products', img)):
            PROBLEMS.append('상품 %s: 사진 파일 images/products/%s 이 없어요.' % (pid, img))
    if p.get('price') is None and not p.get('price_text'):
        WARNINGS.append('상품 %s: 가격도 가격 문구도 없어요.' % pid)
for r in REVIEWS:
    if r.get('product') not in PROD:
        WARNINGS.append('후기(%s)의 상품 "%s"를 찾을 수 없어 빼고 만들어요.' % (r.get('name'), r.get('product')))
for p in POSTS:
    if p.get('category') not in BCAT:
        PROBLEMS.append('글 %s: 분류 "%s"가 categories.json에 없어요.' % (p.get('id'), p.get('category')))
    if p.get('cover') and not os.path.exists(os.path.join(ROOT, 'images', 'journal', p['cover'])):
        PROBLEMS.append('글 %s: 대표 사진 images/journal/%s 이 없어요.' % (p.get('id'), p['cover']))
if not KAKAO:
    WARNINGS.append('카카오톡 주소(site.json kakao_url)가 비어 있어요. 주문 버튼이 "준비 중" 안내만 띄워요.')
if '000-00-00000' in json.dumps(S, ensure_ascii=False):
    WARNINGS.append('사업자 정보가 아직 예시값(000-00-00000)이에요.')

for w in WARNINGS:
    print('[확인] ' + w)
if PROBLEMS:
    for e in PROBLEMS:
        print('[오류] ' + e)
    sys.exit('오류 %d개를 고친 뒤 다시 실행해 주세요.' % len(PROBLEMS))
if CHECK_ONLY:
    print('검사 통과: 상품 %d · 후기 %d · 글 %d' % (len(PRODUCTS), len(REVIEWS), len(POSTS)))
    sys.exit(0)


# ------------------------------------------------------------------ 작은 도우미
def e(s):
    return html.escape(str(s or ''), quote=True)


def br(s):
    return '<br />\n'.join(e(x) for x in str(s or '').split('\n'))


def icon(name):
    paths = {
        'search': '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
        'menu': '<path d="M4 7h16M4 12h16M4 17h16"/>',
        'close': '<path d="M6 6l12 12M18 6L6 18"/>',
        'arrow': '<path d="M5 12h14M13 6l6 6-6 6"/>',
        'left': '<path d="M15 6l-6 6 6 6"/>',
        'right': '<path d="M9 6l6 6-6 6"/>',
        'play': '<path d="M8 5l11 7-11 7V5z" fill="currentColor"/>',
    }
    return ('<svg class="gs-i" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">%s</svg>' % paths[name])


KAKAO_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#191919" d="M12 3C6.48 3 2 6.54 2 10.9c0 2.8 1.86 5.27 4.66 6.67-.2.75-.74 2.72-.85 3.14-.13.52.19.51.4.37.17-.11 '
             '2.6-1.77 3.66-2.49.7.1 1.41.15 2.13.15 5.52 0 10-3.54 10-7.9S17.52 3 12 3z"/></svg>')


def kakao_attrs():
    return ('href="%s" target="_blank" rel="noopener"' % e(KAKAO)) if KAKAO else 'href="#" data-gs-kakao-missing'


def won(n):
    return ('<span class="woocommerce-Price-amount amount"><bdi>%s<span class="woocommerce-Price-currencySymbol">원</span></bdi></span>'
            % format(int(n), ','))


def price_html(p):
    if p.get('price_text'):
        return '<span class="gs-price-text">%s</span>' % e(p['price_text'])
    if p.get('sale_price') and p.get('price'):
        return ('<del aria-hidden="true">%s</del> <span class="screen-reader-text">원래 가격 %s원, 할인 가격 %s원</span>'
                '<ins aria-hidden="true">%s</ins>' % (won(p['price']), format(p['price'], ','), format(p['sale_price'], ','), won(p['sale_price'])))
    if p.get('price') is not None:
        return won(p['price'])
    return ''


def sort_price(p):
    if p.get('price_text'):
        return 999999999
    return p.get('sale_price') or p.get('price') or 999999999


def stars(r, cls=''):
    pct = max(0, min(100, round(float(r) * 20)))
    return ('<span class="gs-stars %s" style="--r:%d%%" role="img" aria-label="5점 만점에 %.1f점">★★★★★</span>'
            % (cls, pct, float(r)))


def reviews_of(pid):
    return [r for r in REVIEWS if r.get('product') == pid]


def avg(rs):
    return sum(int(r.get('rating', 5)) for r in rs) / len(rs) if rs else 0


def abs_url(path):
    return (BASE + path) if BASE else path


# ------------------------------------------------------------------ 사진 만들기
def make_img(src, dst, size, crop=False, quality=84):
    """src → dst. crop=True면 size 비율로 가운데를 잘라 채우고, 아니면 size 안에 들어가게 줄인다."""
    dst_full = os.path.join(DIST, dst)
    if os.path.exists(dst_full) and os.path.getmtime(dst_full) >= os.path.getmtime(src):
        return
    os.makedirs(os.path.dirname(dst_full), exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert('RGB')
        if crop:
            im = ImageOps.fit(im, size, Image.LANCZOS, centering=(0.5, 0.5))
        else:
            im.thumbnail(size, Image.LANCZOS)
        im.save(dst_full, 'JPEG', quality=quality, optimize=True, progressive=True)


IMG_CACHE = os.path.join(ROOT, '.img-cache')


def build_images():
    """사진은 .img-cache에 만들어 두고(다음 번엔 바뀐 것만 다시 만듦) dist로 복사한다."""
    global DIST
    real = DIST
    DIST = IMG_CACHE
    for p in PRODUCTS:
        for img in p['images']:
            src = os.path.join(ROOT, 'images', 'products', img)
            make_img(src, 'img/p/' + img, (1200, 1500))
            make_img(src, 'img/p/s/' + img, (600, 750), crop=True, quality=80)
    for p in POSTS:
        if p.get('cover'):
            src = os.path.join(ROOT, 'images', 'journal', p['cover'])
            make_img(src, 'img/j/' + p['cover'], (1600, 1600))
            make_img(src, 'img/j/s/' + p['cover'], (800, 600), crop=True, quality=80)
    home_dir = os.path.join(ROOT, 'images', 'home')
    for name in os.listdir(home_dir):
        if name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            out = os.path.splitext(name)[0] + '.jpg'
            make_img(os.path.join(home_dir, name), 'img/h/' + out, (2200, 2200))
    DIST = real
    shutil.copytree(os.path.join(IMG_CACHE, 'img'), os.path.join(DIST, 'img'))


def himg(name):
    return 'img/h/' + os.path.splitext(name)[0] + '.jpg' if name else ''


# ------------------------------------------------------------------ 공통 틀
def menu_html(drawer=False):
    out = ['<ul class="menu">']
    for m in S['menu']:
        kids = []
        if m.get('children') == 'product_categories':
            kids = [(c['name'], 'shop-%s.html' % c['id']) for c in CATS['products'] if any(p['category'] == c['id'] for p in PRODUCTS)]
        elif m.get('children') == 'journal_categories':
            kids = [(c['name'], 'journal-%s.html' % c['id']) for c in CATS['journal'] if any(p['category'] == c['id'] for p in POSTS)]
        cls = 'menu-item' + (' menu-item-has-children' if kids else '')
        out.append('<li class="%s"><a href="%s">%s</a>' % (cls, e(m['link']), e(m['label'])))
        if kids:
            out.append('<ul class="sub-menu">' + ''.join('<li class="menu-item"><a href="%s">%s</a></li>' % (e(l), e(n)) for n, l in kids) + '</ul>')
        out.append('</li>')
    out.append('</ul>')
    return '\n'.join(out)


def logo_html():
    """site.json의 logo(assets/ 안의 그림 파일)가 있으면 그림, 없으면 브랜드명 글자."""
    if S.get('logo') and os.path.exists(os.path.join(ROOT, 'assets', S['logo'])):
        return '<img src="assets/%s" alt="%s">' % (e(S['logo']), e(S['brand']))
    return '<span class="gs-logo__word">%s</span>%s' % (e(S['brand']), ('<span class="gs-logo__tag">%s</span>' % e(S['tagline'])) if S.get('tagline') else '')


def page(path, title, body, desc='', body_class='', og_image='', full_title=False):
    t = title if full_title else ('%s – %s' % (title, S['brand']) if title else S['brand'])
    desc = desc or S.get('description', '')
    og = abs_url(og_image) if og_image else ''
    canon = ('<link rel="canonical" href="%s">\n' % e(abs_url('' if path == 'index.html' else path))) if BASE else ''
    robots = '' if S.get('search_engines', True) else '<meta name="robots" content="noindex, nofollow">\n'
    biz = ''.join('<span>%s %s</span>' % (e(k), e(v)) for k, v in S.get('biz', {}).items() if v)
    foot_menu = ''.join('<li><a href="%s">%s</a></li>' % (e(m['link']), e(m['label'])) for m in S.get('footer_menu', []))
    kakao_float = ('<a class="gs-kakao" %s>%s<span>%s</span></a>' % (kakao_attrs(), KAKAO_SVG, e(S.get('kakao_label', '카톡 문의')))) if KAKAO else ''
    drawer_foot = ('<div class="gs-drawer__foot"><a %s>카카오톡 문의</a></div>' % kakao_attrs()) if KAKAO else ''
    doc = f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t)}</title>
<meta name="description" content="{e(desc)}">
{robots}{canon}<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(S['brand'])}">
<meta property="og:title" content="{e(t)}">
<meta property="og:description" content="{e(desc)}">
{('<meta property="og:image" content="%s">' % e(og)) if og else ''}
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400&amp;family=Noto+Serif+KR:wght@400;500;600&amp;family=Noto+Sans+KR:wght@400;500;600;700&amp;display=swap">
<link rel="stylesheet" href="assets/wc/css/woocommerce-layout.css">
<link rel="stylesheet" href="assets/wc/css/woocommerce-smallscreen.css" media="only screen and (max-width: 768px)">
<link rel="stylesheet" href="assets/wc/css/woocommerce.css">
<link rel="stylesheet" href="assets/style.css">
<link rel="stylesheet" href="assets/site.css">
</head>
<body class="{e(body_class)}">
<a class="skip-link screen-reader-text" href="#main">본문으로 건너뛰기</a>
<header class="gs-header" id="gs-header">
	<div class="gs-header__inner">
		<a class="gs-logo" href="index.html" aria-label="{e(S['brand'])} 홈">{logo_html()}</a>
		<nav class="gs-nav" aria-label="주 메뉴">
{menu_html()}
		</nav>
		<div class="gs-header__icons">
			<button class="gs-icon-btn" type="button" data-gs-open="search" aria-label="검색">{icon('search')}</button>
			<button class="gs-icon-btn gs-menu-btn" type="button" data-gs-open="drawer" aria-label="메뉴 열기">{icon('menu')}</button>
		</div>
	</div>
</header>
<div class="gs-overlay" id="gs-search" hidden>
	<button class="gs-overlay__close" type="button" data-gs-close aria-label="닫기">{icon('close')}</button>
	<form class="gs-search" role="search" method="get" action="shop.html">
		<label class="screen-reader-text" for="gs-search-input">검색</label>
		<input id="gs-search-input" type="search" name="q" placeholder="무엇을 찾으세요?">
		<button type="submit" aria-label="검색">{icon('search')}</button>
	</form>
</div>
<div class="gs-drawer" id="gs-drawer" hidden>
	<div class="gs-drawer__panel">
		<button class="gs-overlay__close" type="button" data-gs-close aria-label="닫기">{icon('close')}</button>
		<nav class="gs-drawer__nav" aria-label="모바일 메뉴">
{menu_html(True)}
		</nav>
		{drawer_foot}
	</div>
</div>
<main id="main">
{body}
</main>
<footer class="gs-footer">
	<div class="gs-container">
		<div class="gs-footer__top">
			<div>
				<div class="gs-footer__brand">{e(S['brand'])}</div>
				{('<p class="gs-footer__tag">%s</p>' % e(S['tagline'])) if S.get('tagline') else ''}
			</div>
			<ul class="menu">{foot_menu}</ul>
			<div class="gs-footer__cs">
				<p class="gs-footer__label">CUSTOMER SERVICE</p>
				{('<p>%s</p>' % e(S['hours'])) if S.get('hours') else ''}
				{('<p><a %s>카카오톡 상담 →</a></p>' % kakao_attrs()) if KAKAO else ''}
			</div>
		</div>
		<div class="gs-footer__biz">{biz}</div>
		<div class="gs-footer__copy">Copyright © {date.today().year} {e(S['brand'])}. All rights reserved.</div>
	</div>
</footer>
{kakao_float}
<div class="gs-modal" id="gs-video-modal" hidden>
	<button class="gs-overlay__close" type="button" data-gs-close aria-label="닫기">{icon('close')}</button>
	<div class="gs-modal__frame"></div>
</div>
<div class="gs-toast" id="gs-toast" role="status" aria-live="polite"></div>
<script src="assets/main.js" defer></script>
<script src="assets/site.js" defer></script>
</body>
</html>
'''
    with open(os.path.join(DIST, path), 'w', encoding='utf-8') as f:
        f.write(doc)
    SITEMAP.append(path)


SITEMAP = []


# ------------------------------------------------------------------ 상품 카드
def card(p, n=0, lazy=True):
    imgs = p['images']
    alt = ('<img src="img/p/s/%s" class="gs-thumb__alt" alt="" loading="lazy" width="600" height="750">' % e(imgs[1])) if len(imgs) > 1 else ''
    badge = ''
    if p.get('soldout'):
        badge = '<span class="onsale gs-soldout">SOLD OUT</span>'
    elif p.get('sale_price'):
        badge = '<span class="onsale">SALE</span>'
    cls = 'product' + (' outofstock' if p.get('soldout') else '') + (' sale' if p.get('sale_price') else '')
    return (f'<li class="{cls}" data-order="{n}" data-price="{sort_price(p)}" data-search="{e((p["name"] + " " + PCAT.get(p["category"], "") + " " + p.get("short", "")).lower())}">'
            f'<a href="product-{e(p["id"])}.html" class="woocommerce-LoopProduct-link woocommerce-loop-product__link">{badge}'
            f'<span class="gs-thumb{" gs-thumb--alt" if alt else ""}"><img src="img/p/s/{e(imgs[0])}" alt="{e(p["name"])}" width="600" height="750"{" loading=\"lazy\"" if lazy else ""}>{alt}</span>'
            f'<span class="gs-card-cat">{e(PCAT.get(p["category"], ""))}</span><h2 class="woocommerce-loop-product__title">{e(p["name"])}</h2>'
            f'<span class="price">{price_html(p)}</span></a></li>')


def cards(ps, cls='products columns-4', attrs=''):
    return '<ul class="%s"%s>%s</ul>' % (cls, attrs, '\n'.join(card(p, i, lazy=i >= 4) for i, p in enumerate(ps)))


# ------------------------------------------------------------------ 메인
def build_home():
    H = S['home']
    slides = H.get('slides', [])
    hero = ''
    if slides:
        parts = []
        for n, s in enumerate(slides):
            mob = ('<source media="(max-width: 767px)" srcset="%s">' % e(himg(s['image_mobile']))) if s.get('image_mobile') else ''
            parts.append(f'''<div class="gs-hero__slide{' is-active' if n == 0 else ''}" aria-hidden="{'false' if n == 0 else 'true'}">
<picture>{mob}<img src="{e(himg(s['image']))}" alt="" {'fetchpriority="high"' if n == 0 else 'loading="lazy"'}></picture>
<div class="gs-hero__copy">{('<h2 class="gs-hero__title">%s</h2>' % e(s['title'])) if s.get('title') else ''}{('<p class="gs-hero__sub">%s</p>' % br(s['sub'])) if s.get('sub') else ''}{('<a class="gs-hero__btn" href="%s">%s</a>' % (e(s['link']), e(s['button']))) if s.get('button') and s.get('link') else ''}</div>
</div>''')
        dots = ''
        if len(slides) > 1:
            dots = '<div class="gs-hero__dots" role="tablist">' + ''.join(
                '<button type="button" class="%s" aria-label="%d번 배너"></button>' % ('is-active' if n == 0 else '', n + 1) for n in range(len(slides))) + '</div>'
        hero = '<section class="gs-hero" data-gs-slider aria-roledescription="carousel" aria-label="메인 배너">%s%s</section>' % (''.join(parts), dots)

    v = H.get('video') or {}
    video = ''
    if v.get('items'):
        items = ''
        for i, it in enumerate(v['items'], 1):
            yt = youtube_embed(it.get('youtube', ''))
            items += ('<button type="button" class="gs-video__item"%s aria-label="영상 %d 재생"><img src="%s" alt="" loading="lazy"><span class="gs-video__play">%s</span></button>'
                      % ((' data-gs-video="%s"' % e(yt)) if yt else ' disabled', i, e(himg(it['image'])), icon('play')))
        video = f'''<section class="gs-section gs-video"><div class="gs-container gs-video__inner">
<div class="gs-video__copy"><p class="gs-eyebrow">{e(v.get('eyebrow'))}</p><h2 class="gs-h2">{br(v.get('title'))}</h2><p class="gs-lead">{br(v.get('text'))}</p>
{('<a class="gs-textlink" href="%s">%s 보기 %s</a>' % (e(v['link']), e(v.get('eyebrow')), icon('arrow'))) if v.get('link') else ''}</div>
<div class="gs-video__list">{items}</div></div></section>'''

    new = PRODUCTS[:int(H.get('new_count', 12))]
    rail = f'''<section class="gs-section gs-rail"><div class="gs-container">
<div class="gs-head gs-head--center"><h2 class="gs-display">{e(H.get('new_title', 'New Arrivals'))}</h2>
<div class="gs-rail__nav"><button type="button" data-gs-rail="-1" aria-label="이전">{icon('left')}</button><button type="button" data-gs-rail="1" aria-label="다음">{icon('right')}</button></div></div>
<div class="woocommerce">{cards(new, 'products gs-rail__track')}</div></div></section>''' if new else ''

    cat_secs = ''
    for c in CATS['products']:
        ps = [p for p in PRODUCTS if p['category'] == c['id']][:int(H.get('category_count', 4))]
        if not ps:
            continue
        cat_secs += f'''<section class="gs-section gs-cat"><div class="gs-container">
<div class="gs-head"><h2 class="gs-display gs-display--sm">{e(c['name'])}</h2><a class="gs-textlink" href="shop-{e(c['id'])}.html">View All {icon('arrow')}</a></div>
<div class="woocommerce columns-4">{cards(ps)}</div></div></section>'''

    journal = ''
    if POSTS:
        journal = f'''<section class="gs-section gs-journal"><div class="gs-container">
<div class="gs-head gs-head--center gs-head--stack"><p class="gs-eyebrow">JOURNAL</p><h2 class="gs-h2">{e(H.get('journal_title'))}</h2><p class="gs-lead">{e(H.get('journal_sub'))}</p></div>
<div class="gs-cards">{''.join(post_card(p) for p in posts_sorted()[:6])}</div>
<div class="gs-center"><a class="gs-btn gs-btn--line" href="journal.html">저널 전체 보기</a></div></div></section>'''

    st = H.get('story') or {}
    story = f'''<section class="gs-story"><div class="gs-story__img"><img src="{e(himg(st.get('image')))}" alt="" loading="lazy"></div>
<div class="gs-story__copy"><p class="gs-eyebrow gs-eyebrow--light">{e(st.get('eyebrow'))}</p><h2 class="gs-h2">{br(st.get('title'))}</h2><p class="gs-lead">{br(st.get('text'))}</p>
<ul class="gs-story__steps">{''.join('<li><b>%02d</b>%s</li>' % (i, e(x)) for i, x in enumerate(st.get('steps', []), 1))}</ul>
{('<a class="gs-textlink gs-textlink--light" href="%s">%s %s</a>' % (e(st['link']), e(st.get('button')), icon('arrow'))) if st.get('link') else ''}</div></section>''' if st else ''

    rv = H.get('review') or {}
    review = f'''<section class="gs-section gs-review-wrap"><div class="gs-container"><div class="gs-review">
<div class="gs-review__img"><img src="{e(himg(rv.get('image')))}" alt="" loading="lazy"></div>
<div class="gs-review__copy"><div class="gs-review__stars" aria-label="별점 5점">★★★★★</div><p class="gs-eyebrow gs-eyebrow--serif">{e(rv.get('eyebrow'))}</p><span class="gs-review__rule"></span>
<blockquote class="gs-review__quote">{br(rv.get('quote'))}</blockquote>
{('<a class="gs-textlink" href="%s">%s %s</a>' % (e(rv['link']), e(rv.get('button')), icon('arrow'))) if rv.get('link') else ''}</div></div></div></section>''' if rv else ''

    faq = ''
    if S.get('faq'):
        faq = f'''<section class="gs-section gs-faq-wrap" id="faq"><div class="gs-container gs-faq-grid">
<div class="gs-head gs-head--stack"><p class="gs-eyebrow">FAQ</p><h2 class="gs-h2">자주 묻는 질문</h2><p class="gs-lead">더 궁금한 점은 카카오톡으로 편하게 물어보세요.</p></div>
<div class="gs-faq">{''.join('<details><summary>%s</summary><div class="gs-faq__a">%s</div></details>' % (e(q), br(a)) for q, a in S['faq'])}</div></div></section>'''

    first = himg(slides[0]['image']) if slides else ''
    page('index.html', S['brand'] + (' – ' + S['tagline'] if S.get('tagline') else ''), hero + video + rail + cat_secs + journal + story + review + faq,
         body_class='home gs-has-hero woocommerce', og_image=first, full_title=True)


def youtube_embed(url):
    m = re.search(r'(?:youtu\.be/|v=|shorts/|embed/)([\w-]{11})', url or '')
    return 'https://www.youtube.com/embed/%s?autoplay=1&rel=0' % m.group(1) if m else ''


# ------------------------------------------------------------------ 상품 목록
def build_shop():
    chips = [('전체', 'shop.html', None)] + [(c['name'], 'shop-%s.html' % c['id'], c['id']) for c in CATS['products'] if any(p['category'] == c['id'] for p in PRODUCTS)]
    for name, path, cid in chips:
        ps = [p for p in PRODUCTS if cid is None or p['category'] == cid]
        title = '전체 상품' if cid is None else name
        nav = '<nav class="gs-blogcats gs-shopcats" aria-label="상품 분류">' + ''.join(
            '<a class="%s" href="%s">%s</a>' % ('is-active' if c[1] == path else '', e(c[1]), e(c[0])) for c in chips) + '</nav>'
        body = f'''<div class="gs-container gs-shop-main">
<h1 class="page-title">{e(title)}</h1>
{nav}
<div class="gs-shop-bar"><p class="woocommerce-result-count" data-gs-count>{len(ps)}개 상품</p>
<form class="woocommerce-ordering" onsubmit="return false"><select class="orderby" aria-label="정렬" data-gs-sort><option value="order">기본순</option><option value="low">낮은 가격순</option><option value="high">높은 가격순</option></select></form></div>
<p class="gs-search-note" data-gs-search-note hidden></p>
{cards(ps, attrs=' data-gs-list')}
<p class="gs-empty" data-gs-empty hidden>찾는 상품이 없어요. 다른 단어로 검색하거나 카카오톡으로 물어봐 주세요.</p>
</div>'''
        page(path, title, body, body_class='woocommerce woocommerce-page gs-shop',
             og_image=('img/p/s/' + ps[0]['images'][0]) if ps else '')


# ------------------------------------------------------------------ 상품 상세
def reviews_block(p):
    rs = reviews_of(p['id'])
    a = avg(rs)
    bars = ''
    for sc in (5, 4, 3, 2, 1):
        n = sum(1 for r in rs if int(r.get('rating', 5)) == sc)
        w = round(n * 100 / len(rs)) if rs else 0
        bars += ('<li><span class="gs-rv-bars__label">%d점</span><span class="gs-rv-bars__track"><span class="gs-rv-bars__fill" style="--w:%d%%"></span></span>'
                 '<span class="gs-rv-bars__n">%d</span></li>' % (sc, w, n))
    cta = ('<div class="gs-rv-cta"><p>구매하신 상품의 후기를<br>카카오톡으로 보내 주세요.</p><a class="gs-btn gs-btn--line" %s>후기 보내기</a></div>' % kakao_attrs())
    items = ''
    for r in rs:
        reply = ''
        if r.get('reply'):
            reply = ('<ul class="children"><li class="gs-rv gs-rv--reply"><div class="gs-rv__reply"><p class="gs-rv__reply-head"><b>판매자 답글</b></p>'
                     '<div class="gs-rv__text"><p>%s</p></div></div></li></ul>' % br(r['reply']))
        items += (f'<li class="review gs-rv"><article class="gs-rv__body"><div class="gs-rv__who"><span class="gs-rv__name">{e(r.get("name"))}</span>'
                  f'{"<span class=\"gs-rv__badge\">구매 확인</span>" if r.get("verified") else ""}<span class="gs-rv__date">{e(r.get("date"))}</span></div>'
                  f'<div class="gs-rv__main">{stars(r.get("rating", 5))}<div class="gs-rv__text"><p>{br(r.get("text"))}</p></div></div></article>{reply}</li>')
    lst = ('<div id="comments" class="gs-rv-list"><ol class="commentlist">%s</ol></div>' % items) if rs else '<p class="gs-rv-empty">아직 후기가 없어요.</p>'
    return f'''<div id="reviews" class="woocommerce-Reviews gs-rv-wrap">
<div class="gs-rv-head"><div class="gs-rv-score"><span class="gs-rv-score__num">{a:.1f}</span><div>{stars(a)}<p class="gs-rv-score__count">후기 {len(rs)}개</p></div></div>
<ul class="gs-rv-bars" aria-label="별점 분포">{bars}</ul>{cta}</div>
{lst}</div>'''


def build_products():
    for p in PRODUCTS:
        imgs = p['images']
        slides = ''.join('<figure class="gs-gallery__slide"><img src="img/p/%s" alt="%s%s" %s></figure>'
                         % (e(img), e(p['name']), '' if i == 0 else ' 사진 %d' % (i + 1), 'fetchpriority="high"' if i == 0 else 'loading="lazy"')
                         for i, img in enumerate(imgs))
        thumbs = ''
        if len(imgs) > 1:
            thumbs = '<ol class="flex-control-nav flex-control-thumbs">' + ''.join(
                '<li><img src="img/p/s/%s" alt="%d번 사진 보기"%s loading="lazy"></li>' % (e(img), i + 1, ' class="flex-active"' if i == 0 else '')
                for i, img in enumerate(imgs)) + '</ol>'
        arrows = ('<button type="button" class="gs-gallery__arrow gs-gallery__arrow--prev" data-gs-gal="-1" aria-label="이전 사진">%s</button>'
                  '<button type="button" class="gs-gallery__arrow gs-gallery__arrow--next" data-gs-gal="1" aria-label="다음 사진">%s</button>'
                  '<span class="gs-gallery__count" aria-hidden="true"><b>1</b> / %d</span>' % (icon('left'), icon('right'), len(imgs))) if len(imgs) > 1 else ''
        rs = reviews_of(p['id'])
        rating = ('<a class="gs-summary-rating" href="#tab-reviews" data-gs-tab-link="reviews">%s<span>후기 %d개</span></a>' % (stars(avg(rs)), len(rs))) if rs else ''
        url = abs_url('product-%s.html' % p['id'])
        order_text = '[주문 문의] %s%s' % (p['name'], (' / ' + url) if BASE else '')
        if p.get('soldout'):
            btn_label = S.get('soldout_button', '카카오톡으로 재입고 문의')
            order_text = '[재입고 문의] ' + p['name']
            sold = '<p class="gs-soldout-note">지금은 품절이에요. 재입고 소식은 카카오톡으로 알려 드려요.</p>'
        else:
            btn_label = S.get('order_button', '카카오톡으로 주문하기')
            sold = ''
        order = (f'{sold}<a class="gs-btn gs-btn--kakao gs-order" {kakao_attrs()} data-gs-order="{e(order_text)}">{KAKAO_SVG}<span>{e(btn_label)}</span></a>'
                 f'<p class="gs-order-hint">버튼을 누르면 상품 이름이 복사돼요. 카톡 창에 붙여 넣어 보내 주세요.</p>')
        notes = ''.join('<li>%s</li>' % e(n) for n in S.get('product_notes', []))
        desc = content('products', p['id'])
        tabs_li, panels = '', ''
        if desc:
            tabs_li += '<li class="description_tab active" role="presentation"><a href="#tab-description" role="tab" data-gs-tab="description">상세 정보</a></li>'
            panels += '<div class="woocommerce-Tabs-panel woocommerce-Tabs-panel--description panel entry-content wc-tab" id="tab-description" role="tabpanel">%s</div>' % desc
        tabs_li += ('<li class="reviews_tab%s" role="presentation"><a href="#tab-reviews" role="tab" data-gs-tab="reviews">후기 <span class="gs-tab-count">%d</span></a></li>'
                    % ('' if desc else ' active', len(rs)))
        panels += ('<div class="woocommerce-Tabs-panel woocommerce-Tabs-panel--reviews panel entry-content wc-tab" id="tab-reviews" role="tabpanel"%s>%s</div>'
                   % (' hidden' if desc else '', reviews_block(p)))
        related = [x for x in PRODUCTS if x['category'] == p['category'] and x['id'] != p['id']][:4]
        rel = ('<section class="related products"><h2>연관 상품</h2>%s</section>' % cards(related)) if related else ''
        body = f'''<div class="gs-container gs-shop-main">
<nav class="woocommerce-breadcrumb" aria-label="위치"><a href="index.html">홈</a>&nbsp;/&nbsp;<a href="shop-{e(p['category'])}.html">{e(PCAT[p['category']])}</a>&nbsp;/&nbsp;{e(p['name'])}</nav>
<div class="product{' outofstock' if p.get('soldout') else ''}">
<div class="images gs-gallery" data-gs-gallery><div class="gs-gallery__stage"><div class="gs-gallery__main">{slides}</div>{arrows}</div>{thumbs}</div>
<div class="summary entry-summary">
<h1 class="product_title entry-title">{e(p['name'])}</h1>
{rating}
<p class="price">{price_html(p)}</p>
{('<div class="woocommerce-product-details__short-description"><p>%s</p></div>' % br(p['short'])) if p.get('short') else ''}
{order}
<ul class="gs-product-notes">{notes}</ul>
</div>
<div class="woocommerce-tabs wc-tabs-wrapper"><ul class="tabs wc-tabs" role="tablist">{tabs_li}</ul>{panels}</div>
{rel}
</div></div>
<div class="gs-lightbox" id="gs-lightbox" hidden><button class="gs-overlay__close" type="button" data-gs-close aria-label="닫기">{icon('close')}</button>
<button type="button" class="gs-lightbox__arrow gs-lightbox__arrow--prev" data-gs-lb="-1" aria-label="이전 사진">{icon('left')}</button><img alt=""><button type="button" class="gs-lightbox__arrow gs-lightbox__arrow--next" data-gs-lb="1" aria-label="다음 사진">{icon('right')}</button></div>'''
        page('product-%s.html' % p['id'], p['name'], body, desc=p.get('short', ''),
             body_class='single-product woocommerce woocommerce-page', og_image='img/p/' + imgs[0])


# ------------------------------------------------------------------ 저널
def posts_sorted():
    return sorted(POSTS, key=lambda p: (p.get('date', ''), p['id']), reverse=True)


def post_card(p):
    img = ('<img src="img/j/s/%s" alt="" loading="lazy" width="800" height="600">' % e(p['cover'])) if p.get('cover') else ''
    return (f'<a class="gs-card" href="post-{e(p["id"])}.html"><span class="gs-card__img">{img}</span>'
            f'<span class="gs-card__cat">{e(BCAT.get(p["category"], ""))}</span><span class="gs-card__title">{e(p["title"])}</span>'
            f'<span class="gs-card__excerpt">{e(p.get("excerpt"))}</span></a>')


def build_journal():
    label = S.get('blog_label', 'Journal')
    chips = [('전체', 'journal.html', None)] + [(c['name'], 'journal-%s.html' % c['id'], c['id']) for c in CATS['journal'] if any(p['category'] == c['id'] for p in POSTS)]
    for name, path, cid in chips:
        ps = [p for p in posts_sorted() if cid is None or p['category'] == cid]
        nav = '<nav class="gs-blogcats" aria-label="글 분류">' + ''.join(
            '<a class="%s" href="%s">%s</a>' % ('is-active' if c[1] == path else '', e(c[1]), e(c[0])) for c in chips) + '</nav>'
        body = f'''<div class="gs-container gs-page"><header class="gs-page__head"><p class="gs-eyebrow">JOURNAL</p><h1 class="gs-page__title">{e(label if cid is None else name)}</h1></header>
{nav}<div class="gs-cards">{''.join(post_card(p) for p in ps)}</div></div>'''
        page(path, label if cid is None else name, body, body_class='blog')
    ordered = posts_sorted()
    for i, p in enumerate(ordered):
        newer = ordered[i - 1] if i > 0 else None
        older = ordered[i + 1] if i + 1 < len(ordered) else None
        nav = '<nav class="gs-post__nav"><span>%s</span><span>%s</span></nav>' % (
            ('<a href="post-%s.html" rel="prev">← %s</a>' % (e(older['id']), e(older['title']))) if older else '',
            ('<a href="post-%s.html" rel="next">%s →</a>' % (e(newer['id']), e(newer['title']))) if newer else '')
        cover = ('<div class="gs-container"><div class="gs-post__cover"><img src="img/j/%s" alt="" fetchpriority="high"></div></div>' % e(p['cover'])) if p.get('cover') else ''
        body = f'''<article class="gs-page"><div class="gs-container"><header class="gs-page__head">
<p class="gs-eyebrow" style="color:var(--gold)"><a href="journal-{e(p['category'])}.html">{e(BCAT.get(p['category'], ''))}</a></p>
<h1 class="gs-page__title gs-post__title">{e(p['title'])}</h1><p class="gs-post__meta">{e(p.get('date', '').replace('.', '. '))}</p></header></div>
{cover}<div class="gs-container"><div class="gs-rich gs-post__body">{content('posts', p['id'])}</div>{nav}</div></article>'''
        page('post-%s.html' % p['id'], p['title'], body, desc=p.get('excerpt', ''), body_class='single-post',
             og_image=('img/j/' + p['cover']) if p.get('cover') else '')


# ------------------------------------------------------------------ 후기 모음 · 안내 페이지 · 404
def build_reviews():
    rs = [r for r in REVIEWS if r.get('product') in PROD]
    a = avg(rs)
    items = ''
    for r in rs:
        p = PROD[r['product']]
        reply = ('<p class="gs-rcard__reply"><b>판매자 답글</b>%s</p>' % br(r['reply'])) if r.get('reply') else ''
        items += (f'<article class="gs-rcard"><div class="gs-rcard__top">{stars(r.get("rating", 5))}{"<span class=\"gs-rv__badge\">구매 확인</span>" if r.get("verified") else ""}</div>'
                  f'<p class="gs-rcard__text">{br(r.get("text"))}</p><p class="gs-rcard__who">{e(r.get("name"))} · {e(r.get("date"))}</p>{reply}'
                  f'<a class="gs-rcard__product" href="product-{e(p["id"])}.html"><span class="gs-rcard__thumb"><img src="img/p/s/{e(p["images"][0])}" alt="" loading="lazy"></span>'
                  f'<span class="gs-rcard__name">{e(p["name"])}</span>{icon("arrow")}</a></article>')
    summary = (f'<div class="gs-reviews-summary"><span class="gs-reviews-summary__num">{a:.1f}</span>{stars(a)}<span class="gs-reviews-summary__count">후기 {len(rs)}개</span></div>') if rs else ''
    body = f'''<div class="gs-container gs-page gs-reviews-page"><header class="gs-page__head"><p class="gs-eyebrow">CUSTOMER REVIEW</p><h1 class="gs-page__title">고객 후기</h1>{summary}</header>
<div class="gs-rcards">{items or '<p class="gs-empty">아직 후기가 없어요.</p>'}</div></div>'''
    page('reviews.html', '고객 후기', body, body_class='page')


def build_pages():
    for pg in PAGES:
        cover = ('<div class="gs-post__cover"><img src="%s" alt="" fetchpriority="high"></div>' % e(himg(pg['cover']))) if pg.get('cover') else ''
        body = f'''<div class="gs-container gs-page"><header class="gs-page__head"><h1 class="gs-page__title">{e(pg['title'])}</h1></header>{cover}
<div class="gs-page__content">{content('pages', pg['id'])}</div></div>'''
        page(pg['id'] + '.html', pg['title'], body, body_class='page')
    body = '''<div class="gs-container gs-page gs-404"><header class="gs-page__head"><p class="gs-eyebrow">404</p><h1 class="gs-page__title">페이지를 찾을 수 없어요</h1></header>
<p class="gs-center">주소가 바뀌었거나 없어진 페이지예요.</p><div class="gs-center"><a class="gs-btn" href="index.html">홈으로</a> <a class="gs-btn gs-btn--line" href="shop.html">전체 상품 보기</a></div></div>'''
    page('404.html', '페이지를 찾을 수 없어요', body, body_class='page')
    SITEMAP.remove('404.html')


def build_meta_files():
    with open(os.path.join(DIST, 'robots.txt'), 'w', encoding='utf-8') as f:
        if S.get('search_engines', True):
            f.write('User-agent: *\nAllow: /\n' + (('Sitemap: %ssitemap.xml\n' % BASE) if BASE else ''))
        else:
            f.write('User-agent: *\nDisallow: /\n')
    if BASE:
        today = date.today().isoformat()
        urls = ''.join('<url><loc>%s</loc><lastmod>%s</lastmod></url>' % (e(abs_url('' if p == 'index.html' else p)), today) for p in SITEMAP)
        with open(os.path.join(DIST, 'sitemap.xml'), 'w', encoding='utf-8') as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls)
        with open(os.path.join(DIST, 'CNAME'), 'w', encoding='utf-8') as f:
            f.write(DOMAIN + '\n')
    open(os.path.join(DIST, '.nojekyll'), 'w').close()


# ------------------------------------------------------------------ 실행
# dist 폴더 자체는 남기고 안만 비운다(미리보기 서버가 폴더를 열어 두고 있어도 되게)
os.makedirs(DIST, exist_ok=True)
for name in os.listdir(DIST):
    p = os.path.join(DIST, name)
    if os.path.isdir(p):
        shutil.rmtree(p)
    else:
        os.remove(p)
shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(DIST, 'assets'))
# 브라우저 탭 아이콘: 브랜드명 첫 글자
with open(os.path.join(DIST, 'assets', 'favicon.svg'), 'w', encoding='utf-8') as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1a1816"/>'
            '<text x="32" y="44" text-anchor="middle" font-family="Georgia,serif" font-size="34" fill="#f5f0e9">%s</text></svg>\n'
            % e((S.get('brand') or 'S').strip()[:1].upper()))
build_images()
build_home()
build_shop()
build_products()
build_journal()
build_reviews()
build_pages()
build_meta_files()
print('완성: dist/ (페이지 %d개, 상품 %d개, 후기 %d개, 글 %d개)' % (len(SITEMAP) + 1, len(PRODUCTS), len(REVIEWS), len(POSTS)))
