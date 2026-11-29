/* PWA: registra o service worker e oferece o botão "Instalar app". */
(() => {
  // registra o service worker (é ele que deixa o app instalável e guarda os arquivos em cache)
  if ('serviceWorker' in navigator) {
    // se já existia um service worker, uma atualização depois vai recarregar a página uma vez
    const tinha = !!navigator.serviceWorker.controller;
    // registro só depois da página carregar, pra não atrasar a abertura
    window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}));
    // quando uma versão nova assume o controle, recarrego pra pegar os arquivos novos
    navigator.serviceWorker.addEventListener('controllerchange', () => { if (tinha) location.reload(); });
  }
  // guarda o evento de instalação que o navegador manda (só Chrome/Android/Edge)
  let evento = null;
  // os botões "Instalar app" do menu
  const botoes = () => document.querySelectorAll('[data-instalar]');
  // o navegador avisa que dá pra instalar: seguro o evento e mostro o botão
  window.addEventListener('beforeinstallprompt', e => {
    e.preventDefault(); evento = e;
    botoes().forEach(b => (b.hidden = false));
  });
  // depois de instalado, escondo o botão
  window.addEventListener('appinstalled', () => { evento = null; botoes().forEach(b => (b.hidden = true)); });
  // clique em "Instalar app": abre a janelinha de instalação do navegador
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-instalar]');
    if (!b || !evento) return;
    e.preventDefault(); evento.prompt(); await evento.userChoice; evento = null; b.hidden = true;
  });
})();
