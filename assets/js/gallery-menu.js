const header = document.querySelector('.top');
const toggle = header.querySelector('button');
function dismissMenu() {
  header.classList.remove('open');
  toggle.setAttribute('aria-expanded', 'false');
}
document.addEventListener('click', event => {
  if (!toggle.contains(event.target)) dismissMenu();
});
document.addEventListener('focusin', event => {
  if (!header.contains(event.target)) dismissMenu();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && header.classList.contains('open')) {
    dismissMenu();
    toggle.focus();
  }
});
matchMedia('(max-width:700px)').addEventListener('change', dismissMenu);
toggle.addEventListener('click', () => toggle.setAttribute('aria-expanded', header.classList.toggle('open')));
