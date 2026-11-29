/* =====================================================================
   sw.js — service worker do garagem. (é ele que faz o app funcionar como PWA)
   - Guarda as telas, o CSS e o JS no cache, então o app abre mesmo sem internet.
   - NUNCA guarda dados da API (veículos, manutenções, perfil...), pra não mostrar informação velha.
   Se adicionar ou remover arquivos, aumente o número da VERSION pra limpar o cache antigo.
   ===================================================================== */
const VERSION = 'garagem-v6-20261129';

// arquivos baixados logo na instalação (o "esqueleto" do app)
const SHELL = [
 "/offline.html",
 "/manifest.webmanifest",
 "/icons/icon-192.png",
 "/icons/apple-touch-icon.png",
 "/templates/login/",
 "/templates/login/style.css",
 "/templates/cadastro/",
 "/templates/recuperar-senha/",
 "/templates/confirmar-email/",
 "/templates/auth.js",
 "/html/admin.html",
 "/html/abastecimentos.html",
 "/html/impostos.html",
 "/html/manutencoes.html",
 "/html/meu-carro.html",
 "/html/perfil-motorista.html",
 "/html/planos.html",
 "/html/relatorios.html",
 "/html/sinistros.html",
 "/html/visao-geral.html",
 "/css/admin.css",
 "/css/base.css",
 "/css/chat.css",
 "/css/impostos.css",
 "/css/manutencoes.css",
 "/css/meu-carro.css",
 "/css/perfil-motorista.css",
 "/css/planos.css",
 "/css/relatorios.css",
 "/css/sinistros.css",
 "/css/visao-geral.css",
 "/js/admin.js",
 "/js/abastecimentos.js",
 "/js/app.js",
 "/js/chat.js",
 "/js/config.js",
 "/js/impostos.js",
 "/js/manutencoes.js",
 "/js/menu.js",
 "/js/meu-carro.js",
 "/js/perfil-motorista.js",
 "/js/planos.js",
 "/js/pwa.js",
 "/js/relatorios.js",
 "/js/sinistros.js",
 "/js/visao-geral.js"
];

// só mexo em arquivos que estão nessas pastas; o resto (a API) passa direto pela rede
const ESTATICO = /^\/(html|css|js|templates|icons)\//;
// as fontes do Google também ficam em cache (senão o app offline perde a fonte)
const FONTES = ['fonts.googleapis.com', 'fonts.gstatic.com'];

// INSTALAÇÃO: abre o cache novo e baixa os arquivos do SHELL
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION)
    // se um arquivo falhar (.catch) não derruba a instalação inteira
    .then(c => Promise.all(SHELL.map(u => c.add(u).catch(() => {}))))
    .then(() => self.skipWaiting()));   // já assume, sem esperar fechar as abas
});

// ATIVAÇÃO: apaga caches de versões antigas
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('push', event => {
  let payload = {};
  try { payload = event.data ? event.data.json() : {}; } catch (_) { }
  event.waitUntil(self.registration.showNotification(payload.title || 'garagem.', {
    body: payload.body || 'Há uma atualização para o seu veículo.',
    data: { url: payload.url || '/html/visao-geral.html' },
    icon: '/icons/icon-192.png',
    badge: '/icons/icon-192.png',
  }));
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  const destination = new URL(event.notification.data?.url || '/html/visao-geral.html', self.location.origin).href;
  event.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(clients => {
    const existing = clients.find(client => client.url === destination);
    if (existing) return existing.focus();
    return self.clients.openWindow(destination);
  }));
});

// guarda uma cópia da resposta no cache
const guardar = (req, res) => {
  // não guardo respostas com redirecionamento (quebram a navegação) nem erros
  if (res.ok && !res.redirected) { const c = res.clone(); caches.open(VERSION).then(cache => cache.put(req, c)); }
  return res;
};

// CADA REQUISIÇÃO passa por aqui
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;   // POST, PUT e DELETE (ações na API) vão direto pra rede
  const url = new URL(req.url);

  if (url.origin === location.origin) {
    // API (/auth, /veiculos, /chat, /admin...) e dados do usuário: sempre direto na rede, nunca em cache
    const proprio = ['/manifest.webmanifest', '/offline.html', '/404.html'].includes(url.pathname);
    if (!ESTATICO.test(url.pathname) && !proprio) return;

    // páginas: tenta a rede primeiro (pra vir sempre atualizada); sem internet usa o cache; sem cache, mostra offline.html
    if (req.mode === 'navigate') {
      e.respondWith(fetch(req).then(r => guardar(req, r))
        .catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match('/offline.html'))));
      return;
    }
    // CSS, JS e ícones: respondo na hora com o que está no cache e atualizo em segundo plano
    e.respondWith(caches.match(req).then(hit => {
      const rede = fetch(req).then(r => guardar(req, r)).catch(() => hit);
      return hit || rede;
    }));
    return;
  }

  // fontes do Google: cache primeiro, rede se ainda não tiver
  if (FONTES.includes(url.hostname)) {
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => guardar(req, r)).catch(() => hit)));
  }
});
