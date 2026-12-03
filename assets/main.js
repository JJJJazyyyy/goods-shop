(function () {
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };
  var root = document.documentElement;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var touch = window.matchMedia && matchMedia('(hover: none), (pointer: coarse)').matches;
  root.classList.add('gs-js');

  /* ---------- Smooth (inertia) scrolling — mouse wheel on desktop only; touch & trackpad momentum stay native-feeling ---------- */
  var smooth = (function () {
    if (reduce || touch) return null;
    root.classList.add('gs-smooth');
    var target = window.scrollY, current = target, raf = null, last = 0;
    function maxY() { return root.scrollHeight - window.innerHeight; }
    function clamp(y) { return Math.max(0, Math.min(maxY(), y)); }
    function innerScrollable(el, dy) {
      while (el && el !== document.body && el !== root) {
        if (el.scrollHeight > el.clientHeight + 1) {
          var oy = getComputedStyle(el).overflowY;
          if (oy === 'auto' || oy === 'scroll') {
            if (dy < 0 ? el.scrollTop > 0 : el.scrollTop + el.clientHeight < el.scrollHeight - 1) return true;
          }
        }
        el = el.parentElement;
      }
      return false;
    }
    function frame(t) {
      var dt = last ? Math.min(64, t - last) : 16.7;
      last = t;
      var k = 1 - Math.pow(1 - 0.11, dt / 16.7);
      current += (target - current) * k;
      if (Math.abs(target - current) < 0.4) {
        current = target;
        window.scrollTo(0, current);
        raf = null; last = 0;
        return;
      }
      window.scrollTo(0, current);
      raf = requestAnimationFrame(frame);
    }
    function start() { if (!raf) { current = window.scrollY; raf = requestAnimationFrame(frame); } }
    window.addEventListener('wheel', function (e) {
      if (e.defaultPrevented || e.ctrlKey || Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
      if (root.style.overflow === 'hidden') return;
      if (e.target.closest && e.target.closest('.pswp, .gs-drawer, .gs-overlay, .gs-modal, select, textarea')) return;
      if (innerScrollable(e.target, e.deltaY)) return;
      e.preventDefault();
      if (!raf) target = window.scrollY;
      var d = e.deltaY * (e.deltaMode === 1 ? 36 : e.deltaMode === 2 ? window.innerHeight : 1);
      target = clamp(target + d);
      start();
    }, { passive: false });
    // keyboard / scrollbar / find-in-page: follow the real position
    window.addEventListener('scroll', function () { if (!raf) target = current = window.scrollY; }, { passive: true });
    window.addEventListener('resize', function () { target = clamp(target); });
    return { to: function (y) { target = clamp(y); start(); } };
  })();

  function scrollToEl(el) {
    var header = $('#gs-header');
    var y = el.getBoundingClientRect().top + window.scrollY - (header ? header.offsetHeight : 0) - 16;
    if (smooth) smooth.to(y); else window.scrollTo({ top: y, behavior: reduce ? 'auto' : 'smooth' });
  }
  // same-page anchors (#faq, #reviews …) glide instead of jumping
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href*="#"]');
    if (!a || e.defaultPrevented || a.closest('.woocommerce-tabs ul.tabs') || a.getAttribute('href') === '#') return;
    var url = new URL(a.href, location.href);
    if (url.pathname !== location.pathname || !url.hash || url.hash.length < 2) return;
    var el = document.getElementById(decodeURIComponent(url.hash.slice(1)));
    if (!el) return;
    e.preventDefault();
    closeAll();
    scrollToEl(el);
    history.replaceState(null, '', url.hash);
  });

  /* ---------- Header: transparent over the hero; hides on the way down, returns on the way up ---------- */
  var header = $('#gs-header');
  if (header) {
    var hasHero = document.body.classList.contains('gs-has-hero');
    var lastY = window.scrollY, ticking = false;
    var onScroll = function () {
      var y = window.scrollY;
      if (hasHero) header.classList.toggle('is-solid', y > 60);
      var drawerOpen = root.style.overflow === 'hidden';
      if (!drawerOpen && Math.abs(y - lastY) > 6) {
        header.classList.toggle('is-hidden', y > lastY && y > 320);
        lastY = y;
      }
      ticking = false;
    };
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
    onScroll();
    // keyboard users always see the header
    header.addEventListener('focusin', function () { header.classList.remove('is-hidden'); });
  }

  /* ---------- Overlays: search, mobile drawer, video modal ---------- */
  var lastFocus = null;
  function open(el) {
    if (!el) return;
    lastFocus = document.activeElement;
    el.hidden = false;
    root.style.overflow = 'hidden';
    var input = $('input[type=search]', el) || $('[data-gs-close]', el);
    if (input) setTimeout(function () { input.focus(); }, 50);
  }
  function close(el) {
    if (!el || el.hidden) return;
    el.hidden = true;
    root.style.overflow = '';
    var frame = $('.gs-modal__frame', el);
    if (frame) frame.innerHTML = '';
    if (lastFocus) lastFocus.focus();
  }
  function closeAll() { $$('.gs-overlay, .gs-drawer, .gs-modal').forEach(close); }
  $$('[data-gs-open]').forEach(function (btn) {
    btn.addEventListener('click', function () { open(document.getElementById('gs-' + btn.getAttribute('data-gs-open'))); });
  });
  $$('.gs-overlay, .gs-drawer, .gs-modal').forEach(function (el) {
    el.addEventListener('click', function (e) {
      if (e.target === el || e.target.closest('[data-gs-close]')) close(el);
    });
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAll(); });

  /* ---------- Video archive → YouTube in a modal ---------- */
  $$('[data-gs-video]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var modal = $('#gs-video-modal');
      $('.gs-modal__frame', modal).innerHTML =
        '<iframe src="' + btn.getAttribute('data-gs-video') + '" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen title="영상"></iframe>';
      open(modal);
    });
  });

  /* ---------- Hero slider (auto-play, dots, swipe) ---------- */
  $$('[data-gs-slider]').forEach(function (el) {
    var slides = $$('.gs-hero__slide', el);
    var dots = $$('.gs-hero__dots button', el);
    if (slides.length < 2) return;
    var i = 0, timer;
    function go(n) {
      slides[i].classList.remove('is-active'); slides[i].setAttribute('aria-hidden', 'true');
      if (dots[i]) dots[i].classList.remove('is-active');
      i = (n + slides.length) % slides.length;
      slides[i].classList.add('is-active'); slides[i].setAttribute('aria-hidden', 'false');
      if (dots[i]) dots[i].classList.add('is-active');
    }
    function play() { clearInterval(timer); timer = setInterval(function () { go(i + 1); }, 6500); }
    dots.forEach(function (d, n) { d.addEventListener('click', function () { go(n); play(); }); });
    var x0 = null;
    el.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    el.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) { go(i + (dx < 0 ? 1 : -1)); play(); }
      x0 = null;
    });
    document.addEventListener('visibilitychange', function () { if (document.hidden) clearInterval(timer); else play(); });
    play();
  });

  /* ---------- New Arrivals rail arrows ---------- */
  $$('[data-gs-rail]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var track = $('.gs-rail__track', btn.closest('.gs-rail'));
      if (!track) return;
      var card = track.firstElementChild;
      var step = card ? card.getBoundingClientRect().width + 24 : 300;
      track.scrollBy({ left: step * parseInt(btn.getAttribute('data-gs-rail'), 10), behavior: 'smooth' });
    });
  });

  /* ---------- FAQ: each question opens/closes on its own (others stay as they are), height animates ---------- */
  var items = $$('.gs-faq details');
  function animateDetails(d, opening) {
    var body = $('.gs-faq__a', d);
    if (!body || reduce || !body.animate) { d.open = opening; return; }
    if (d._anim) d._anim.cancel();
    clearTimeout(d._t);
    if (opening) d.open = true;
    var h = body.scrollHeight, dur = opening ? 520 : 380;
    d._anim = body.animate(
      opening ? [{ height: '0px', opacity: 0 }, { height: h + 'px', opacity: 1 }] : [{ height: h + 'px', opacity: 1 }, { height: '0px', opacity: 0 }],
      { duration: dur, easing: 'cubic-bezier(.22,.61,.36,1)' }
    );
    body.style.overflow = 'hidden';
    // timer instead of onfinish: always settles, even if the tab was in the background
    d._t = setTimeout(function () { if (!opening) d.open = false; body.style.overflow = ''; if (d._anim) { d._anim.cancel(); d._anim = null; } }, dur + 20);
  }
  items.forEach(function (d) {
    var summary = $('summary', d);
    summary.addEventListener('click', function (e) {
      e.preventDefault();
      animateDetails(d, !d.open);
    });
  });

  /* ---------- Product reviews: "후기 작성하기" opens the form ---------- */
  var rvToggle = $('[data-gs-review-toggle]');
  var rvForm = $('#review_form_wrapper');
  if (rvToggle && rvForm) {
    var setOpen = function (on, focus) {
      rvForm.classList.toggle('is-open', on);
      rvToggle.setAttribute('aria-expanded', on ? 'true' : 'false');
      rvToggle.textContent = on ? '작성 닫기' : '후기 작성하기';
      if (on && focus) setTimeout(function () { var f = $('#comment', rvForm); if (f) f.focus({ preventScroll: true }); scrollToEl(rvForm); }, 350);
    };
    rvToggle.addEventListener('click', function () { setOpen(!rvForm.classList.contains('is-open'), true); });
    if (/#(respond|review_form|comment)/.test(location.hash)) setOpen(true, false);
  }

  /* ---------- Kakao button without a channel URL yet (admins only see it) ---------- */
  $$('[data-gs-kakao-missing]').forEach(function (k) {
    k.addEventListener('click', function (e) {
      e.preventDefault();
      alert('카카오톡 상담 주소를 준비하고 있어요. 조금만 기다려 주세요.');
    });
  });

  /* ---------- Images fade in as they arrive ---------- */
  $$('.gs-thumb img, .gs-card__img img, .gs-rcard__thumb img, .gs-video__item img, .gs-gallery__slide img').forEach(function (img) {
    if (img.complete && img.naturalWidth) return;
    img.classList.add('gs-loading');
    var done = function () { img.classList.add('gs-loaded'); requestAnimationFrame(function () { img.classList.remove('gs-loading'); }); };
    img.addEventListener('load', done, { once: true });
    img.addEventListener('error', done, { once: true });
  });

  /* ---------- Soft reveal on scroll, children slightly staggered ---------- */
  if ('IntersectionObserver' in window && !reduce) {
    var groups = [
      '.gs-section .gs-head', '.gs-video__list', '.gs-story__copy', '.gs-review', '.gs-faq-grid > .gs-head',
      '.gs-page__head', '.gs-rv-head', '.woocommerce-products-header'
    ];
    var staggered = [
      '.gs-cat ul.products > li', 'ul.products.columns-4 > li', '.related ul.products > li',
      '.gs-cards > .gs-card', '.gs-rcards > .gs-rcard', '.gs-faq details', '.gs-rv-list li.gs-rv', '.gs-rail__track > li'
    ];
    var targets = $$(groups.join(','));
    $$(staggered.join(',')).forEach(function (el) {
      var idx = Array.prototype.indexOf.call(el.parentNode.children, el);
      var cols = el.closest('.gs-rail__track') ? 4 : (el.matches('.gs-faq details, li.gs-rv') ? 6 : 4);
      el.style.setProperty('--gs-d', (idx % cols) * 90 + 'ms');
      if (targets.indexOf(el) < 0) targets.push(el);
    });
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('is-in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -6% 0px' });
    targets.forEach(function (t) {
      // already on screen at load → show at once (no flash)
      var r = t.getBoundingClientRect();
      if (r.top < window.innerHeight * 0.9 && r.bottom > 0) { t.classList.add('gs-reveal'); requestAnimationFrame(function () { t.classList.add('is-in'); }); return; }
      t.classList.add('gs-reveal');
      io.observe(t);
    });
  } else {
    $$('.gs-rv-head').forEach(function (h) { h.classList.add('is-in'); });
  }

  /* ---------- Gentle parallax on large editorial images (desktop) ---------- */
  if (!reduce && !touch && window.matchMedia('(min-width: 901px)').matches) {
    var px = $$('.gs-story__img, .gs-review__img');
    px.forEach(function (el) { el.setAttribute('data-gs-parallax', ''); });
    if (px.length) {
      var pTick = false;
      var update = function () {
        var vh = window.innerHeight;
        px.forEach(function (el) {
          var r = el.getBoundingClientRect();
          if (r.bottom < -100 || r.top > vh + 100) return;
          var p = (r.top + r.height / 2 - vh / 2) / (vh / 2 + r.height / 2); // -1 … 1
          el.style.setProperty('--py', (p * -4).toFixed(2) + '%');
        });
        pTick = false;
      };
      window.addEventListener('scroll', function () { if (!pTick) { pTick = true; requestAnimationFrame(update); } }, { passive: true });
      window.addEventListener('resize', update);
      update();
    }
  }
})();
