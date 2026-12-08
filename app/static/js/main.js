(function () {
  // Theme persistence (light / dark)
  const themeBtn = document.getElementById('themeToggle');
  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    try { localStorage.setItem('fitmatrix_theme', theme); } catch (e) {}
    if (themeBtn) {
      themeBtn.textContent = theme === 'dark' ? '☀ Light' : '☾ Dark';
    }
  }
  const initialTheme = document.documentElement.getAttribute('data-theme') || 'light';
  applyTheme(initialTheme);
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      applyTheme(next);
    });
  }

  // Mobile sidebar drawer
  const sidebar = document.getElementById('appSidebar');
  const menuBtn = document.getElementById('mobileMenuBtn');
  if (sidebar && menuBtn) {
    menuBtn.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', (ev) => {
      if (sidebar.classList.contains('open') && !sidebar.contains(ev.target) && ev.target !== menuBtn) {
        sidebar.classList.remove('open');
      }
    });
  }

  // Confirm handler & scroll-position preservation across same-page form submits
  function saveScroll() {
    try {
      sessionStorage.setItem('fitmatrix_scroll', JSON.stringify({
        path: window.location.pathname,
        y: window.scrollY || window.pageYOffset || 0,
      }));
    } catch (e) {}
  }

  document.addEventListener('submit', (event) => {
    const form = event.target;
    if (form.dataset.confirm === 'true' && !confirm('Continue with this change?')) {
      event.preventDefault();
      return;
    }
    if (!event.defaultPrevented) {
      saveScroll();
    }
  });

  document.addEventListener('click', (event) => {
    const link = event.target.closest && event.target.closest('a[data-preserve-scroll="1"]');
    if (link) saveScroll();
  });

  // Restore saved scroll position immediately on same-page reload
  try {
    const raw = sessionStorage.getItem('fitmatrix_scroll');
    if (raw) {
      sessionStorage.removeItem('fitmatrix_scroll');
      const saved = JSON.parse(raw);
      if (saved && saved.path === window.location.pathname && !window.location.hash && typeof saved.y === 'number') {
        const y = saved.y;
        window.scrollTo(0, y);
        requestAnimationFrame(() => window.scrollTo(0, y));
        window.addEventListener('load', () => window.scrollTo(0, y), { once: true });
      }
    }
  } catch (e) {}

  // Global toast + CSRF fetch helper
  window.FitMatrix = {
    csrfToken() {
      const meta = document.querySelector('meta[name="csrf-token"]');
      return meta ? meta.getAttribute('content') : '';
    },
    toast(message, kind = 'success') {
      const stack = document.getElementById('toastContainer');
      if (!stack) return;
      const el = document.createElement('div');
      el.className = `flash ${kind} toast-item`;
      el.textContent = message;
      stack.appendChild(el);
      setTimeout(() => { el.remove(); }, 4000);
    },
    async postJson(url, body) {
      const res = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': this.csrfToken(),
        },
        body: JSON.stringify(body || {}),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.error || `Request failed (${res.status})`);
      }
      return data;
    },
  };
})();
