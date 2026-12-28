// The brief and its scorecard share a document. Keep deep links visible on narrow screens.
(() => {
  const utc = new Intl.DateTimeFormat('en-GB', {
    timeZone:'UTC', day:'numeric', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit'
  });
  window.rehoboamUTC = value => {
    const date = new Date(value);
    return value != null && Number.isFinite(date.getTime()) ? utc.format(date)+' UTC' : '—';
  };
  function update() {
    const nav = document.querySelector('.desk nav');
    if (!nav) return;
    if (document.body.dataset.view === 'brief') {
      const page = location.hash === '#performance' ? 'record' : 'brief';
      for (const item of nav.children) {
        if (item.dataset.page === page) item.setAttribute('aria-current', 'page');
        else item.removeAttribute('aria-current');
      }
    }
    for (const container of document.querySelectorAll('.desk nav, #atlasSections')) {
      const item = container.querySelector('[aria-current="page"]');
      if (item && container.scrollWidth > container.clientWidth) {
        const delta = item.getBoundingClientRect().left - container.getBoundingClientRect().left;
        container.scrollLeft += delta - (container.clientWidth - item.offsetWidth) / 2;
      }
    }
  }
  window.addEventListener('DOMContentLoaded', update);
  window.addEventListener('hashchange', () => requestAnimationFrame(update));
  window.addEventListener('resize', update);
})();
