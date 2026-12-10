const photo = document.querySelector('#product-photo');
const views = document.querySelector('.views');
views.addEventListener('click', event => {
  const link = event.target.closest('a[data-view]');
  if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  views.querySelector('[aria-current]')?.removeAttribute('aria-current');
  link.setAttribute('aria-current', 'true');
  photo.src = link.href;
  photo.alt = link.dataset.view + ' of ' + document.querySelector('h1').textContent.trim();
});
