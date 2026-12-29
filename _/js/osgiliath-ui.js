(function () {
  'use strict';

  // 1. Theme toggle (Light / Dark) with localStorage persistence
  var themeBtn = document.getElementById('osg-theme-toggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var root = document.documentElement;
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try {
        localStorage.setItem('osg-theme', next);
      } catch (e) {}
    });
  }

  // 2. Mobile navigation drawer toggle
  var navBtn = document.getElementById('osg-nav-toggle');
  var backdrop = document.getElementById('osg-sidebar-backdrop');
  function closeNav () {
    document.body.classList.remove('nav-open');
    if (navBtn) navBtn.setAttribute('aria-expanded', 'false');
  }
  if (navBtn) {
    navBtn.addEventListener('click', function () {
      var open = document.body.classList.toggle('nav-open');
      navBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
  if (backdrop) backdrop.addEventListener('click', closeNav);

  // 3. Keyboard shortcuts (/ and Cmd+K / Ctrl+K) to focus Lunr search
  var searchInput = document.getElementById('search-input');
  document.addEventListener('keydown', function (e) {
    if (!searchInput) return;
    var tag = (e.target && e.target.tagName) || '';
    var isEditable = tag === 'INPUT' || tag === 'TEXTAREA' || (e.target && e.target.isContentEditable);
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault();
      searchInput.focus();
      searchInput.select();
    } else if (!isEditable && e.key === '/') {
      e.preventDefault();
      searchInput.focus();
    }
  });

  // 4. One-click copy buttons on all code blocks
  var pres = document.querySelectorAll('.listingblock pre');
  pres.forEach(function (pre) {
    var container = pre.parentElement;
    if (!container) return;
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'osg-copy-btn';
    btn.textContent = 'Copy';
    btn.setAttribute('aria-label', 'Copy code to clipboard');
    btn.addEventListener('click', function () {
      var codeEl = pre.querySelector('code') || pre;
      var text = codeEl.innerText || codeEl.textContent || '';
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () {
          btn.textContent = 'Copied ✓';
          btn.classList.add('is-copied');
          setTimeout(function () {
            btn.textContent = 'Copy';
            btn.classList.remove('is-copied');
          }, 1600);
        });
      }
    });
    container.appendChild(btn);
  });

  // 5. Sticky right-hand "On this page" scrollspy TOC
  var tocMenu = document.getElementById('osg-toc-menu');
  var article = document.querySelector('article.doc');
  if (tocMenu && article) {
    var headings = Array.prototype.slice.call(article.querySelectorAll('h2[id], h3[id]'));
    if (headings.length === 0) {
      var tocBlock = tocMenu.closest('.osg-toc');
      if (tocBlock) tocBlock.style.visibility = 'hidden';
    } else {
      var ul = document.createElement('ul');
      var linksById = {};
      headings.forEach(function (h) {
        var li = document.createElement('li');
        var a = document.createElement('a');
        a.href = '#' + h.id;
        a.textContent = (h.innerText || h.textContent || '').replace(/^#+\s*/, '').trim();
        if (h.tagName === 'H3') a.className = 'toc-h3';
        li.appendChild(a);
        ul.appendChild(li);
        linksById[h.id] = a;
      });
      tocMenu.appendChild(ul);

      if ('IntersectionObserver' in window) {
        var activeId = null;
        var observer = new IntersectionObserver(
          function (entries) {
            entries.forEach(function (entry) {
              if (entry.isIntersecting) {
                activeId = entry.target.id;
              }
            });
            if (activeId && linksById[activeId]) {
              Object.keys(linksById).forEach(function (id) {
                linksById[id].classList.toggle('is-active', id === activeId);
              });
            }
          },
          { rootMargin: '-80px 0px -70% 0px', threshold: 0 }
        );
        headings.forEach(function (h) {
          observer.observe(h);
        });
      }
    }
  }
})();
