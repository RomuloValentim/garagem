/* =====================================================================
   app.js — funções que TODAS as telas do painel usam
   (chamar a API, mostrar avisos, montar o menu lateral, etc.)
   Cada tela tem o seu próprio .js, que usa o que está aqui.
   ===================================================================== */

// Configuração vem do js/config.js. Se esse arquivo não carregar, uso um valor padrão pra não quebrar.
// CONECTAR = false  ->  as telas funcionam só "de mentira", sem mandar nada pra API.
const CFG = window.GARAGEM_CFG || { API: 'http://127.0.0.1:5000', CONECTAR: true };
const R = { ocr: '/veiculos/ocr-crlv' };   // rota do OCR do CRLV (hoje é só um stub no backend)
const App = { veiculos: [] };              // guarda a lista de veículos do usuário depois que carrega

/* ---------- atalhos pequenos que eu uso em todo lugar ---------- */
const $ = (seletor, raiz = document) => raiz.querySelector(seletor);       // pega 1 elemento
const $$ = (seletor, raiz = document) => [...raiz.querySelectorAll(seletor)]; // pega vários (em array)

// formata dinheiro: 1160 -> "R$ 1.160,00"
const brl = v => Number(v || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
// formata números para exibição no padrão brasileiro
const num = v => Number(v || 0).toLocaleString('pt-BR');
// "2026-08-02" -> "02/08/2026" (sem usar new Date pra não ter problema de fuso horário)
const fdate = d => d ? String(d).slice(0, 10).split('-').reverse().join('/') : '—';
// Date -> "2026-08-02"
const iso = d => {
  const local = new Date(d.getTime() - d.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
};
// escapa caracteres especiais do HTML. Sempre uso antes de colocar texto de usuário no innerHTML (evita XSS)
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// acha o card (article.card) pelo título do h2, ignorando maiúscula/minúscula
const card = t => $$('article.card').find(a => ($('h2', a)?.textContent || '').toLowerCase().includes(t.toLowerCase()));
const vid = () => localStorage.getItem('veiculoId');          // id do veículo que está selecionado
const vname = v => `${v.modelo || ''} ${v.ano_modelo || ''}`.trim();
// troca a cor e o texto de um selo (badge)
const setBadge = (el, cls, t) => { if (el) { el.className = 'badge badge-' + cls; el.textContent = t; } };
// gera um campo de formulário (label + input) em HTML
const fld = (l, n, a = '', v = '') => `<label class="field"><span class="field-label">${l}</span><input name="${n}" ${a} value="${esc(v)}"></label>`;

// atualiza a barra de progresso e o selo de um card (óleo/correia)
function prog(c, o, label) {
  o = o || {};
  const p = Math.min(100, o.percentual || 0);   // nunca passa de 100%
  const barra = $('.progress-fill', c), selo = $('.badge', c);
  barra.style.width = p + '%';
  barra.className = 'progress-fill' + (p < 80 ? ' teal' : '');
  // menos de 80% = ok (verde), de 80 a 99% = atenção (amarelo), 100% ou mais = vencido (vermelho)
  setBadge(selo, p >= 100 ? 'red' : p >= 80 ? 'amber' : 'teal', label || (p < 80 ? 'Ok' : 'Faltam ' + num(o.km_faltam) + ' km'));
}

// aviso rápido no canto da tela (some sozinho depois de 4,5 segundos)
function toast(m, err, html) {
  let t = $('#toast');
  if (!t) {
    t = document.createElement('div');
    t.id = 'toast';
    t.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:999;padding:12px 16px;border-radius:10px;color:#fff;max-width:340px;font-size:14px';
    document.body.append(t);
  }
  t.style.background = err ? '#c0392b' : '#1f2937';
  t.innerHTML = html || esc(m);
  t.style.display = 'block';
  clearTimeout(t.h);
  t.h = setTimeout(() => t.style.display = 'none', 4500);
}

/* ---------- comunicação com a API ---------- */
// Função central: TODA chamada ao backend passa por aqui, então o tratamento de erro fica num lugar só.
async function api(path, { method = 'GET', body, form, raw } = {}) {
  if (!CFG.CONECTAR) { toast('Prévia: API desligada (CFG.CONECTAR = false em js/config.js)'); return null; }

  // o token do login vai no header Authorization
  const h = {}, tk = localStorage.getItem('token');
  if (tk) h.Authorization = 'Bearer ' + tk;

  // form = upload de arquivo (FormData); body = JSON normal
  let b;
  if (form) b = form;
  else if (body) { h['Content-Type'] = 'application/json'; b = JSON.stringify(body); }

  let r;
  try { r = await fetch(CFG.API + path, { method, headers: h, body: b }); }
  catch (_) { toast('Sem conexão com o servidor', 1); throw new Error('net'); }

  // deu certo: devolve o JSON (ou a resposta crua, se pediram "raw", usado em download de arquivo)
  if (r.ok) return raw ? r : (r.status === 204 ? {} : await r.json().catch(() => ({})));

  // deu erro: cada status tem um tratamento
  const j = await r.json().catch(() => ({})), s = r.status, msg = j.error || 'Erro inesperado';
  if (s === 401 || s === 422) {            // token vencido ou inválido -> volta pro login
    localStorage.removeItem('token'); localStorage.removeItem('usuario');
    location.href = '../templates/login/';
  } else if (s === 402) {                  // período grátis acabou -> manda pra tela de planos
    if (!location.pathname.endsWith('planos.html')) location.href = 'planos.html?trial=1';
  } else if (s === 403 && path.startsWith('/admin')) toast(msg, 1);   // sem permissão de admin
  else if (s === 403) toast('', 1, esc(msg) + ' <a href="planos.html" style="color:#fff;text-decoration:underline">Ver planos</a>');
  else if (s === 404) toast('Não encontrado', 1);
  else if (s === 501) toast(j.error || 'Funcionalidade ainda não disponível', 1);
  else toast(msg, 1);                      // 400, 409, 429...

  const e = new Error(msg); e.status = s; throw e;
}

// busca o veículo selecionado. O backend devolve {"veiculo": {...}}, então eu "desembrulho" aqui
const getV = () => vid() ? api('/veiculos/' + vid()).then(r => r?.veiculo || r) : null;

// envia um arquivo (comprovante, foto, B.O.) conferindo a extensão antes de mandar
async function upload(path, file, exts = /\.(pdf|jpe?g|png)$/i) {
  if (!exts.test(file.name)) { toast('Formato não aceito (use pdf, jpg, jpeg ou png)', 1); throw new Error('ext'); }
  const fd = new FormData();
  fd.append('arquivo', file);   // o backend espera o campo com o nome "arquivo"
  return api(path, { method: 'POST', form: fd });
}

// baixa um arquivo protegido (precisa do token) e devolve um link temporário pra abrir no navegador
async function blobUrl(path) {
  const r = await api(path, { raw: 1 });
  return r ? URL.createObjectURL(await r.blob()) : null;
}

// abre a janelinha do sistema pra escolher um arquivo
function pickFile(accept, cb) {
  const i = document.createElement('input');
  i.type = 'file'; i.accept = accept;
  i.onchange = () => i.files[0] && cb(i.files[0]);
  i.click();
}

// Janela de formulário (modal). title = título, body = HTML dos campos, onOk = o que fazer ao salvar
function modal(title, body, onOk, ok = 'Salvar') {
  const o = document.createElement('div');   // fundo escuro
  o.style.cssText = 'position:fixed;inset:0;background:#0008;display:flex;align-items:center;justify-content:center;z-index:99;padding:16px';
  o.innerHTML = `<form class="card" style="width:100%;max-width:480px;max-height:90vh;overflow:auto"><div class="card-head"><h2>${title}</h2></div><div style="display:grid;gap:12px">${body}</div><div style="display:flex;gap:8px;justify-content:flex-end;margin-top:16px"><button type="button" class="button secondary" data-x>Cancelar</button><button class="button">${ok}</button></div></form>`;
  const f = $('form', o);
  // clicar no fundo escuro ou em "Cancelar" fecha a janela
  o.onclick = e => { if (e.target === o || e.target.dataset.x !== undefined) o.remove(); };
  f.onsubmit = async e => {
    e.preventDefault();
    // se o onOk der erro, a janela continua aberta pra pessoa corrigir
    try { await onOk(new FormData(f), f); o.remove(); }
    catch (e) {
      const error = e instanceof Error ? e : new Error(String(e));
      console.error('Falha ao salvar o formulário', error);
      if (!error.status && error.message !== 'net') {
        toast(error.message || 'Não foi possível salvar. Verifique os dados e tente novamente.', 1);
      }
    }
  };
  document.body.append(o);
  return f;
}

/* ---------- layout comum a todas as telas ---------- */
// Roda em toda página: botão sair, nome do usuário, seletor de veículo, aviso de teste grátis...
async function initLayout() {
  // pequenos estilos que dependem do JS
  document.head.insertAdjacentHTML('beforeend', '<style>.button,.upload-box,.vehicle-card,.notification{cursor:pointer}button.button{border:0;font:inherit}.hidden{display:none!important}</style>');

  // botão "Sair": apaga os dados do login e volta pra tela de entrar
  $$('[data-sair]').forEach(x => x.onclick = e => {
    e.preventDefault();
    localStorage.removeItem('token'); localStorage.removeItem('usuario'); localStorage.removeItem('veiculoId');
    location.href = '../templates/login/';
  });

  // coloca o primeiro nome do usuário na saudação do topo
  try {
    const u = JSON.parse(localStorage.getItem('usuario') || 'null');
    if (u?.nome && $('.greeting-name')) $('.greeting-name').textContent = u.nome.split(' ')[0];
  } catch (_) { }

  $('.notification')?.addEventListener('click', abrirNotificacoes);

  if (!CFG.CONECTAR) return;   // modo prévia: não segue com nada que dependa da API

  // remove avisos do tipo "tela de prévia" que só fazem sentido com a API desligada
  $$('p.small,span.small,.notice-amber').forEach(e => { if (/pr[ée]via|ilustrativ|est[áa]tic|Comparação visual|omitid|não incluíd/i.test(e.textContent)) e.remove(); });

  // sem token = não está logado
  if (!localStorage.getItem('token')) { location.href = '../templates/login/'; return; }

  // o item "Admin" do menu só aparece pra administradores (quem decide é o servidor)
  api('/admin/eu').then(r => { if (r?.admin) $$('[data-admin]').forEach(a => a.hidden = false); }).catch(() => { });

  // carrega os veículos do usuário
  const r = await api('/veiculos'), list = Array.isArray(r) ? r : (r?.veiculos || []);
  App.veiculos = list;

  // mostra a quantidade de notificações no botão do topo
  api('/notificacoes').then(x => {
    const n = x?.notificacoes?.length;
    if (n && $('.notification')) $('.notification').textContent = 'Notificações · ' + n;
  }).catch(() => { });

  const vc = $('.vehicle-card');
  const nav = $('.nav');
  if (nav && !$('.nav-item[href="abastecimentos.html"]', nav)) {
    const maintenanceLink = $('.nav-item[href="manutencoes.html"]', nav);
    if (maintenanceLink) maintenanceLink.insertAdjacentHTML('afterend', '<a class="nav-item" href="abastecimentos.html">Abastecimentos</a>');
  }

  // usuário novo, sem nenhum veículo: leva ele pra cadastrar o primeiro
  if (!list.length) {
    vc.outerHTML = '<a class="vehicle-card" href="meu-carro.html?novo=1" style="border:2px dashed currentColor;display:block;text-align:center;text-decoration:none">+ Adicionar meu primeiro carro</a>';
    // enquanto não tem carro, só as telas de carro, perfil, planos e admin ficam liberadas
    $$('.nav-item').forEach(a => { if (!/meu-carro|perfil|planos|admin/.test(a.getAttribute('href'))) { a.style.pointerEvents = 'none'; a.style.opacity = '.4'; } });
    if (!/meu-carro|perfil|planos|admin/.test(location.pathname)) location.href = 'meu-carro.html?novo=1';
    return;
  }

  // descobre qual veículo está selecionado (se o salvo não existir mais, usa o primeiro da lista)
  let id = vid();
  if (!list.find(v => String(v.id) === id)) { id = String(list[0].id); localStorage.setItem('veiculoId', id); }
  const cur = list.find(v => String(v.id) === id);

  // card do veículo no menu lateral: mostra o carro atual e, ao clicar, abre a lista pra trocar
  vc.style.position = 'relative';
  vc.innerHTML = `<div class="vehicle-name">${esc(vname(cur))}</div><div class="vehicle-plate">Placa ${esc(cur.placa)}</div>`;
  vc.onclick = () => {
    let dd = $('#vdd');
    if (dd) { dd.remove(); return; }   // se já está aberto, fecha
    dd = document.createElement('div'); dd.id = 'vdd';
    dd.style.cssText = 'position:absolute;left:0;right:0;top:100%;z-index:50;background:#fff;color:#111;border-radius:10px;box-shadow:0 8px 24px #0003;overflow:hidden';
    dd.innerHTML = list.map(v => `<div data-id="${v.id}" style="padding:10px 14px;cursor:pointer">${esc(vname(v))} · ${esc(v.placa)}</div>`).join('');
    dd.onclick = ev => {
      ev.stopPropagation();
      const i = ev.target.closest('[data-id]')?.dataset.id;
      if (i) { localStorage.setItem('veiculoId', i); location.reload(); }   // troca o veículo e recarrega a tela
    };
    vc.append(dd);
  };

  // aviso de período grátis (quantos dias faltam ou que já acabou)
  const s = await api('/planos/status').catch(() => null);
  App.plano = s;
  if (s && !location.pathname.endsWith('planos.html') && (s.trial_expirado || s.dias_restantes_trial > 0))
    $('.content').insertAdjacentHTML('afterbegin', `<div class="notice notice-amber" style="margin-bottom:12px">${s.trial_expirado ? 'Seu período grátis acabou.' : `Faltam ${s.dias_restantes_trial} dias do seu período grátis.`} <a href="planos.html">Ver planos</a></div>`);
}

// janela com a lista de notificações (alertas de óleo, correia, IPVA etc.)
async function abrirNotificacoes() {
  const r = await api('/notificacoes').catch(() => null), l = r?.notificacoes || [];
  const o = document.createElement('div');
  o.style.cssText = 'position:fixed;inset:0;background:#0F172A99;display:flex;justify-content:flex-end;align-items:flex-start;z-index:99;padding:72px 24px';
  o.innerHTML = `<div class="card" style="width:100%;max-width:380px;max-height:80vh;overflow:auto"><div class="card-head"><h2>Notificações</h2></div><div style="padding:10px 0">${l.length ? l.map(n => `<div style="padding:10px 0;border-top:1px solid #E2E8F0"><span class="badge badge-${n.nivel === 'vermelho' ? 'red' : 'amber'}">${esc(n.veiculo)}</span><div style="margin-top:6px;font-size:14px">${esc(n.titulo)}</div></div>`).join('') : '<p class="muted">Nenhum alerta no momento.</p>'}</div><div style="border-top:1px solid #E2E8F0;padding-top:12px"><p class="muted">Receba um lembrete push toda segunda-feira às 08:00 para atualizar a quilometragem.</p><button class="button" data-push-toggle>Ativar lembrete semanal</button></div></div>`;
  const toggle = $('[data-push-toggle]', o);
  const getSubscription = async () => {
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) return null;
    return (await navigator.serviceWorker.ready).pushManager.getSubscription();
  };
  try {
    if (await getSubscription()) toggle.textContent = 'Desativar lembrete semanal';
  } catch (error) {
    console.error('Não foi possível consultar a inscrição push.', error);
    toggle.disabled = true;
  }
  toggle.onclick = async () => {
    try {
      const current = await getSubscription();
      if (current) {
        await api('/notificacoes/push', { method: 'DELETE', body: { endpoint: current.endpoint } });
        await current.unsubscribe();
        toggle.textContent = 'Ativar lembrete semanal';
        toast('Lembrete semanal desativado');
        return;
      }
      if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) {
        toast('Este navegador não oferece notificações push', 1);
        return;
      }
      const permission = await Notification.requestPermission();
      if (permission !== 'granted') {
        toast('Permissão para notificações não concedida', 1);
        return;
      }
      const key = await api('/notificacoes/push-chave');
      if (!key?.public_key) return;
      const registration = await navigator.serviceWorker.ready;
      const subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: chaveVapidBytes(key.public_key),
      });
      const details = subscription.toJSON();
      await api('/notificacoes/push', {
        method: 'POST',
        body: { ...details, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone },
      });
      toggle.textContent = 'Desativar lembrete semanal';
      toast('Lembrete semanal ativado');
    } catch (error) {
      console.error('Não foi possível configurar o lembrete push.', error);
    }
  };
  o.onclick = e => { if (e.target === o) o.remove(); };   // clicar fora fecha
  document.body.append(o);
}

function chaveVapidBytes(key) {
  const base64 = key.replace(/-/g, '+').replace(/_/g, '/');
  const raw = atob(base64.padEnd(base64.length + ((4 - base64.length % 4) % 4), '='));
  return Uint8Array.from(raw, char => char.charCodeAt(0));
}

// Ponto de entrada de cada tela: espera o HTML carregar, monta o layout e depois roda o código da tela.
function boot(fn) {
  document.addEventListener('DOMContentLoaded', async () => {
    try { await initLayout(); await fn(); } catch (e) { console.error(e); }
  });
}
