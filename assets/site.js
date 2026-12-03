/* HTML 쇼핑몰 전용 동작: 상품 사진 넘기기·크게 보기, 상세/후기 탭, 카톡 주문 버튼(상품명 복사), 상품 정렬·검색 */
(function () {
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var root = document.documentElement;

  /* ---------- 알림 (화면 아래 잠깐 뜨는 글) ---------- */
  var toast = $('#gs-toast'), toastT;
  function say(msg) {
    if (!toast) return;
    toast.textContent = msg;
    toast.classList.add('is-show');
    clearTimeout(toastT);
    toastT = setTimeout(function () { toast.classList.remove('is-show'); }, 3600);
  }

  /* ---------- 상품 사진: 옆으로 넘기기 + 아래 작은 사진 + 화살표 ---------- */
  $$('[data-gs-gallery]').forEach(function (gal) {
    var track = $('.gs-gallery__main', gal);
    var slides = $$('.gs-gallery__slide', gal);
    var thumbs = $$('.flex-control-thumbs img', gal);
    var count = $('.gs-gallery__count b', gal);
    var cur = 0;
    function mark(i) {
      cur = i;
      thumbs.forEach(function (t, n) { t.classList.toggle('flex-active', n === i); });
      if (count) count.textContent = i + 1;
    }
    function go(i) {
      i = (i + slides.length) % slides.length;
      track.scrollTo({ left: track.clientWidth * i, behavior: 'smooth' });
      mark(i);
    }
    thumbs.forEach(function (t, n) { t.addEventListener('click', function () { go(n); }); });
    $$('[data-gs-gal]', gal).forEach(function (b) {
      b.addEventListener('click', function () { go(cur + parseInt(b.getAttribute('data-gs-gal'), 10)); });
    });
    var st;
    track.addEventListener('scroll', function () {
      clearTimeout(st);
      st = setTimeout(function () { mark(Math.round(track.scrollLeft / Math.max(1, track.clientWidth))); }, 60);
    }, { passive: true });

    /* 크게 보기 */
    var lb = $('#gs-lightbox');
    if (!lb) return;
    var lbImg = $('img', lb), lbI = 0;
    function show(i) { lbI = (i + slides.length) % slides.length; lbImg.src = $('img', slides[lbI]).src; lbImg.alt = $('img', slides[lbI]).alt; }
    function close() { lb.hidden = true; root.style.overflow = ''; go(lbI); }
    slides.forEach(function (s, n) {
      s.addEventListener('click', function () { show(n); lb.hidden = false; root.style.overflow = 'hidden'; });
    });
    $$('[data-gs-lb]', lb).forEach(function (b) {
      b.addEventListener('click', function (e) { e.stopPropagation(); show(lbI + parseInt(b.getAttribute('data-gs-lb'), 10)); });
    });
    $$('.gs-lightbox__arrow', lb).forEach(function (b) { b.hidden = slides.length < 2; });
    lb.addEventListener('click', function (e) { if (e.target !== lbImg) close(); });
    document.addEventListener('keydown', function (e) {
      if (lb.hidden) return;
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowRight') show(lbI + 1);
      if (e.key === 'ArrowLeft') show(lbI - 1);
    });
    var x0 = null;
    lb.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    lb.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) show(lbI + (dx < 0 ? 1 : -1));
      x0 = null;
    });
  });

  /* ---------- 상세 정보 / 후기 탭 ---------- */
  var tabs = $$('[data-gs-tab]');
  function openTab(name, scroll) {
    tabs.forEach(function (a) {
      var on = a.getAttribute('data-gs-tab') === name;
      a.parentNode.classList.toggle('active', on);
      a.setAttribute('aria-selected', on ? 'true' : 'false');
      var panel = document.getElementById('tab-' + a.getAttribute('data-gs-tab'));
      if (panel) panel.hidden = !on;
    });
    if (scroll) {
      var wrap = $('.woocommerce-tabs');
      var header = $('#gs-header');
      if (wrap) window.scrollTo({ top: wrap.getBoundingClientRect().top + window.scrollY - (header ? header.offsetHeight : 0) - 10, behavior: 'smooth' });
    }
  }
  tabs.forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); openTab(a.getAttribute('data-gs-tab'), false); });
  });
  $$('[data-gs-tab-link]').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); openTab(a.getAttribute('data-gs-tab-link'), true); });
  });
  if (tabs.length && /^#(tab-)?reviews$/.test(location.hash)) openTab('reviews', true);

  /* ---------- 카톡 주문 버튼: 상품 이름을 복사해 두고 카톡을 연다 ---------- */
  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (ok, fail) {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : fail(); } catch (err) { fail(err); }
      document.body.removeChild(ta);
    });
  }
  $$('[data-gs-order]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      if (btn.hasAttribute('data-gs-kakao-missing')) return; // main.js가 "준비 중" 안내
      copy(btn.getAttribute('data-gs-order')).then(function () {
        say('상품 이름이 복사됐어요. 카톡 창에 붙여 넣어 보내 주세요.');
      }, function () {});
    });
  });

  /* ---------- 상품 목록: 정렬 + 검색(?q=) ---------- */
  var list = $('[data-gs-list]');
  if (list) {
    var items = $$('li.product', list);
    var sort = $('[data-gs-sort]');
    var countEl = $('[data-gs-count]');
    var note = $('[data-gs-search-note]');
    var empty = $('[data-gs-empty]');
    var q = (new URLSearchParams(location.search).get('q') || '').trim();
    var shown = items.length;
    if (q) {
      var words = q.toLowerCase().split(/\s+/);
      shown = 0;
      items.forEach(function (li) {
        var hay = li.getAttribute('data-search') || '';
        var hit = words.every(function (w) { return hay.indexOf(w) >= 0; });
        li.hidden = !hit;
        if (hit) shown++;
      });
      var title = $('.page-title');
      if (title) title.textContent = '검색 결과';
      if (note) { note.hidden = false; note.textContent = '‘' + q + '’ 검색 결과 ' + shown + '개'; }
      var input = $('#gs-search-input');
      if (input) input.value = q;
    }
    if (countEl) countEl.textContent = shown + '개 상품';
    if (empty) empty.hidden = shown > 0;
    if (sort) sort.addEventListener('change', function () {
      var key = sort.value;
      items.slice().sort(function (a, b) {
        if (key === 'low') return a.dataset.price - b.dataset.price || a.dataset.order - b.dataset.order;
        if (key === 'high') return (b.dataset.price >= 999999999 ? -1 : b.dataset.price) - (a.dataset.price >= 999999999 ? -1 : a.dataset.price) || a.dataset.order - b.dataset.order;
        return a.dataset.order - b.dataset.order;
      }).forEach(function (li) { list.appendChild(li); });
    });
  }
})();
