# 쇼핑몰 홈페이지 (HTML) — Claude 작업 설명서

이 폴더는 가죽 굿즈 쇼핑몰 홈페이지예요. 워드프레스 없이 **HTML 파일**로 돌아가고,
GitHub에 올리면(push) **1~2분 뒤 실제 사이트에 자동 반영**돼요(`.github/workflows/deploy.yml`).

- 주문·결제·문의는 전부 **카카오톡**으로 받아요. 장바구니·회원가입·로그인은 없어요.
- 상품·글·후기를 바꾸는 건 사람이 Claude에게 말로 부탁하면 Claude가 아래 순서대로 해요.
- 부탁하는 사람은 웹 전문가가 아니에요. **쉬운 한국어**로, 전문 용어 없이 답해요.

## 폴더 구조
| 위치 | 내용 |
|---|---|
| `data/products.json` | 상품 목록. **위에 있을수록 먼저 보여요**(새 상품은 맨 위). |
| `data/reviews.json` | 후기. `product`에 상품 id, `reply`에 판매자 답글. |
| `data/posts.json` | 저널(블로그) 글 목록. 본문은 `content/posts/<id>.html`. |
| `data/categories.json` | 상품 카테고리(`products`)·글 분류(`journal`). 순서 = 메뉴 순서. |
| `data/site.json` | 브랜드명, **카톡 주소(kakao_url)**, 사업자 정보, 메인 배너, FAQ, 도메인. |
| `data/pages.json` | 안내 페이지(About·배송·약관·개인정보). 본문은 `content/pages/<id>.html`. |
| `content/products/<id>.html` | 상품 상세 설명(없으면 사진만 있는 상품). |
| `images/products/` | 상품 사진. `<id>.jpg`가 대표, `<id>-2.jpg`, `<id>-3.jpg` … 순서대로. |
| `images/journal/`, `images/home/` | 글 대표 사진, 메인 화면 사진(배너 hero1.jpg·모바일용 hero1m.jpg 등). |
| `assets/` | 디자인(style.css·site.css)·동작(main.js·site.js). 디자인 수정 요청이 아니면 건드리지 않아요. |
| `dist/` | `build.py`가 만든 완성본. 직접 고치지 않아요(매번 새로 만들어져요). |

## 매번 지키는 순서
1. 데이터를 고친다(아래 작업별 방법).
2. `python build.py` — 오류가 나오면 그 문장대로 고친다. `[확인]` 줄은 경고라 그대로 진행해도 돼요.
3. `python tools/check_links.py` — 깨진 링크 0개인지 본다.
4. 눈으로 확인: `python -m http.server 9500 --directory dist` 후 http://localhost:9500 (바뀐 페이지를 PC·휴대폰 폭으로).
5. 무엇을 바꿨는지 쉬운 말로 요약하고, **"사이트에 올릴까요?"** 하고 확인받는다.
6. 확인받으면 `git add -A` → `git commit -m "상품 추가: ○○"` → `git push`. 1~2분 뒤 실제 사이트에 반영돼요.
   반영 결과는 `gh run list --limit 1`로 확인(✓면 성공).

## 작업별 방법
### 상품 올리기
```
python tools/add_product.py --name "상품 이름" --category bags --price 389000 \
  --short "한 줄 소개" --photos 대표사진.jpg 사진2.jpg 사진3.jpg
```
- 카테고리 id는 `data/categories.json`의 `products`에서 고른다(예: bags=백, small-leather=스몰 레더).
- 가격 대신 문구: `--price-text "가격 문의"` / 할인: `--price 299000 --sale-price 269000` / 품절: `--soldout`
- 상세 설명이 있으면 HTML로 써서 `--desc-file 설명.html` (기존 `content/products/p01.html` 형식 참고: `<h3>`, `<p>`, `<ul>`).
- 사진은 **세로 4:5**가 가장 예뻐요. 다른 비율이면 목록에서는 가운데 기준으로 잘려 보여요. 첫 사진이 대표 사진.
- 아이폰 HEIC 사진이 안 열리면 `pip install pillow-heif` 후 다시 실행.

### 상품 고치기 · 품절 · 숨기기 · 지우기
`data/products.json`에서 그 상품을 찾아 고친다.
- 가격 `price`, 할인가 `sale_price`(없으면 null), 가격 문구 `price_text`, 소개 `short`
- 품절 `"soldout": true` → "SOLD OUT" 표시 + 버튼이 "재입고 문의"로 바뀜
- 잠깐 숨기기 `"hidden": true` (지우지 않고 안 보이게)
- 순서 바꾸기 = 목록에서 위치를 옮긴다
- 완전히 지우기: 목록에서 빼고, `images/products/<id>*.jpg`, `content/products/<id>.html`, 그 상품 후기도 정리(지우기 전에 사람에게 확인).
- 사진 추가·순서 변경: `images`에 파일 이름을 순서대로 적는다(파일은 `images/products/`에).

### 후기 올리기 · 답글
`data/reviews.json`에 추가: `{"product": "p01", "name": "김*연", "date": "2026.12.03", "rating": 5, "text": "…", "verified": true, "reply": ""}`
- 이름은 가운데를 `*`로 가린다. 카톡으로 받은 후기는 손님 동의를 받은 것만 올린다.
- 판매자 답글은 `reply`에 쓴다.

### 저널(블로그) 글 쓰기
1. `data/posts.json`에 `{"id": "07", "title": "…", "category": "guide", "date": "2026.12.03", "excerpt": "목록에 보일 한 줄", "cover": "07.jpg", "hidden": false}` 추가
2. 대표 사진 `images/journal/07.jpg` (가로 사진), 본문 `content/posts/07.html` (`<p>`, `<h2>`, `<img src="img/…">`는 쓰지 말고 사진은 아래처럼)
3. 본문에 사진을 넣고 싶으면 `assets/posts/`에 사진을 넣고 `<p class="gs-img-p"><img class="gs-img-l" src="assets/posts/파일.jpg" alt=""></p>`
- 글은 날짜가 최신인 것부터 보여요.

### 카테고리 추가
`data/categories.json`의 `products`(상품) 또는 `journal`(글)에 `{"id": "영어소문자", "name": "보일 이름"}` 추가. 메뉴에 자동으로 생겨요(상품·글이 1개 이상일 때).

### 브랜드명 바꾸기
`data/site.json` 한 곳만 바꾸면 사이트 전체(머리글·바닥글·탭 제목·약관·개인정보처리방침)에 반영돼요.
- `brand`: 로고 자리에 보이는 이름(영문 권장), `tagline`: 로고 아래 작은 글씨(비우면 안 보임)
- `biz.상호`: 법적 상호(약관·개인정보처리방침 문장에 자동으로 들어감)
- `description`: 검색·공유 미리보기에 나오는 한두 줄 소개
- 로고 그림이 있으면 `assets/`에 넣고 `"logo": "logo.png"` (투명 배경 PNG·SVG 권장, 높이 44px로 보임)
- 바꾼 뒤 `grep -rn "예전이름" data content`로 남은 곳이 없는지 확인. 소개 글(`content/pages/about.html`, 메인 문구 `home`)에 브랜드 이야기를 직접 쓴 부분은 사람에게 물어보고 고친다.

### 카톡 주소 · 사업자 정보 · 배너 · FAQ
`data/site.json`
- `kakao_url`: 개인 카톡 QR 링크나 1:1 오픈채팅 주소(https://open.kakao.com/o/…). **비어 있으면 주문 버튼이 "준비 중" 안내만 띄워요.**
- `biz`: 상호·대표·사업자등록번호·통신판매업신고 등(사이트 맨 아래 표시, 법으로 꼭 필요).
- `home.slides`: 메인 배너(사진은 `images/home/`, PC용 가로 + 모바일용 세로).
- `home.video.items[].youtube`: 유튜브 주소를 넣으면 메인 영상 칸에서 재생돼요.
- `faq`: [질문, 답] 목록.
- `domain`: 도메인을 연결했으면 `example.com` 형식으로. 넣으면 CNAME·sitemap.xml이 자동으로 만들어져요.
- `search_engines`: false면 검색엔진에 안 나오게.

## 새 컴퓨터에서 처음 시작할 때
- `git clone https://github.com/JJJJazyyyy/goods-shop.git` → `pip install pillow`
- 올리기 권한: `gh auth login`(GitHub CLI) 또는 git push 때 뜨는 브라우저 로그인으로 **사람이 직접** 로그인한다.
- 작업 전에는 항상 `git pull`로 최신 상태를 받는다(사장님·관리자 둘이 고칠 수 있으므로).
- 사람이 처음이면 `관리자_시작안내.md`를 쉬운 말로 안내한다.

## 되돌리기
- "방금 올린 거 되돌려줘" → `git log --oneline -5`로 보여 주고, 확인받은 뒤 `git revert <커밋>` → `git push`.

## 꼭 지킬 것
- 명품 브랜드명·모델명, "정품 비교자료" 같은 표현은 쓰지 않는다(상품명·글·후기 모두).
- 가격·사업자 정보는 사람이 말한 값만 쓴다. 지어내지 않는다.
- 비밀번호·토큰·계좌 비밀번호는 묻지도, 파일에 적지도 않는다. 입금 계좌는 카톡으로 안내하므로 사이트에 안 적는다.
- `git push`(실제 사이트 반영)와 파일 삭제는 사람에게 먼저 확인받는다.
- `dist/`, `.img-cache/`는 올리지 않는다(.gitignore에 있음).
