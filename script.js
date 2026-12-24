// The holder hugs the phones once, when the picture is on screen.
// With reduced motion on, or without this script, the picture simply stays still.
(() => {
  const box = document.getElementById('hug');
  if (!box || matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  const img = box.querySelector('img');
  const ready = src => { const i = new Image(); i.src = src; return i.decode().then(() => src); };

  addEventListener('load', async () => {
    try {
      const still = img.currentSrc.replace('hold-', 'hug-');
      const [frames] = await Promise.all([ready('img/hug-frames.webp'), ready(still)]);

      await new Promise(seen => {
        const eye = new IntersectionObserver(([e]) => { if (e.isIntersecting) { eye.disconnect(); seen(); } }, { threshold: .55 });
        eye.observe(box);
      });
      await new Promise(r => setTimeout(r, 700));

      const film = document.createElement('i');
      film.style.backgroundImage = `url(${frames})`;
      film.addEventListener('animationend', () => {
        img.removeAttribute('srcset');
        img.src = still;
        img.decode().catch(() => {}).then(() => { box.classList.remove('moving'); film.remove(); });
      });
      box.append(film);
      box.classList.add('moving');
    } catch { /* a missing picture is no reason to break the page */ }
  });
})();
