/* Assistente do veículo: botão flutuante + conversa com o backend (/chat) */
(() => {
  // perguntas prontas que aparecem como botões quando a conversa está vazia
  const SUGESTOES = ['Quantos km meu carro tem?', 'Quando é a próxima troca de óleo?', 'Qual a pressão ideal dos pneus?', 'Meu IPVA está em dia?'];
  // ícone do botão flutuante (balão de conversa) em SVG
  const ICONE = '<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/><circle cx="9" cy="12" r=".6" fill="currentColor"/><circle cx="13" cy="12" r=".6" fill="currentColor"/><circle cx="17" cy="12" r=".6" fill="currentColor"/></svg>';
  // ícone do botão enviar (aviãozinho)
  const ENVIAR = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/></svg>';
  // o histórico fica no sessionStorage, separado por veículo (some quando fecha a aba)
  const chave = () => 'chat:' + (vid() || 'x');
  // hist = conversa atual; ocupado = true enquanto espero a resposta; el = elementos da tela
  let hist = [], ocupado = false, el = {};

  // formatação mínima: **negrito**, listas com - e quebra de linha. Escapo o HTML ANTES (esc), pra ninguém injetar código
  const rico = t => esc(t).replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/^[-*] (.+)$/gm, '• $1').replace(/\n/g, '<br>');
  // guarda só as últimas 30 mensagens
  const salvar = () => { try { sessionStorage.setItem(chave(), JSON.stringify(hist.slice(-30).map(({ role, text }) => ({ role, text })))); } catch (_) {} };

  // desenha uma mensagem (balão). papel = user ou bot
  function bolha(papel, texto, fontes, erro, sugestoesGoogle) {
    const d = document.createElement('div');
    d.className = 'gc-m ' + papel + (erro ? ' err' : '');
    d.innerHTML = rico(texto);
    // só mostro fontes com link https (segurança)
    const f = (fontes || []).filter(x => /^https:\/\//.test(x.url));
    if (f.length) d.insertAdjacentHTML('beforeend', '<div class="gc-src">Fontes:' + f.map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.titulo)}</a>`).join('') + '</div>');
    if (sugestoesGoogle) {
      const frame = document.createElement('iframe');
      frame.title = 'Sugestões da Pesquisa Google';
      frame.setAttribute('sandbox', 'allow-popups allow-popups-to-escape-sandbox');
      frame.setAttribute('referrerpolicy', 'no-referrer');
      frame.style.cssText = 'display:block;width:100%;height:72px;border:0;margin-top:8px';
      frame.srcdoc = sugestoesGoogle;
      d.append(frame);
    }
    el.msgs.append(d); el.msgs.scrollTop = el.msgs.scrollHeight;
  }
  // mensagem inicial + botões de sugestão
  function boasVindas() {
    el.msgs.innerHTML = '';
    bolha('bot', 'Olá! Sou o assistente da garagem. Pergunte sobre o seu veículo: km, trocas, impostos, pneus ou dúvidas do modelo.');
    const c = document.createElement('div'); c.className = 'gc-chips';
    c.innerHTML = SUGESTOES.map(s => `<button type="button" class="gc-chip">${esc(s)}</button>`).join('');
    c.onclick = e => { const b = e.target.closest('.gc-chip'); if (b) enviar(b.textContent); };
    el.msgs.append(c);
  }
  // ao abrir a página, recarrega a conversa que estava salva
  function restaurar() {
    hist = []; try { hist = JSON.parse(sessionStorage.getItem(chave()) || '[]').map(({ role, text }) => ({ role, text })); } catch (_) {}
    boasVindas();
    hist.forEach(h => bolha(h.role, h.text, h.fontes));
  }
  // mostra/esconde os três pontinhos de "digitando..."
  function digitando(on) {
    let d = el.msgs.querySelector('.gc-typing');
    if (on && !d) { d = document.createElement('div'); d.className = 'gc-m bot gc-typing'; d.innerHTML = '<span class="gc-dots" role="status" aria-label="Digitando"><span></span><span></span><span></span></span>'; el.msgs.append(d); el.msgs.scrollTop = el.msgs.scrollHeight; }
    if (!on && d) d.remove();
  }
  // fluxo principal: pega o texto, manda pra API (/chat) e mostra a resposta
  async function enviar(texto) {
    texto = String(texto || '').trim().slice(0, 500);
    if (!texto || ocupado) return;
    el.msgs.querySelector('.gc-chips')?.remove();
    // sem veículo cadastrado o bot não tem sobre o que falar
    if (!vid()) { bolha('user', texto); bolha('bot', 'Cadastre seu veículo em **Meu carro** para eu poder ajudar.'); return; }
    // as últimas mensagens vão junto, pro bot entender o contexto da conversa
    const previo = hist.slice(-10).map(h => ({ role: h.role, text: h.text }));
    // mostra a pergunta na hora, antes de a resposta chegar
    hist.push({ role: 'user', text: texto }); bolha('user', texto);
    // trava o botão enquanto espera (evita enviar duas vezes)
    ocupado = true; el.send.disabled = true; digitando(true);
    try {
      // POST /chat: o servidor busca dados do veículo e pode usar Google Search para fatos técnicos
      const r = await api('/chat', { method: 'POST', body: { veiculo_id: Number(vid()), mensagem: texto, historico: previo } });
      if (r?.resposta) { hist.push({ role: 'bot', text: r.resposta }); bolha('bot', r.resposta, r.fontes, false, r.sugestoes_google); }
    // se der erro, mostro uma mensagem vermelha e tiro a pergunta do histórico
    } catch (e) {
      hist.pop();
      bolha('bot', 'Não consegui responder agora. ' + (e.message && e.message !== 'net' ? e.message : 'Tente de novo em instantes.'), null, true);
    } finally { ocupado = false; el.send.disabled = false; digitando(false); salvar(); el.input.focus(); }
  }
  // abre ou fecha o painel; ao abrir, mostra o nome do carro no cabeçalho
  function abrir(aberto) {
    el.panel.hidden = !aberto; el.fab.setAttribute('aria-expanded', aberto);
    if (aberto) {
      const v = (window.App?.veiculos || []).find(x => String(x.id) === String(vid()));
      el.sub.textContent = v ? `${v.marca || ''} ${v.modelo || ''} ${v.ano_modelo || ''}`.trim() : 'seu veículo';
      el.input.focus();
    } else el.fab.focus();
  }
  // cria o botão flutuante e o painel e liga todos os eventos
  function montar() {
    const raiz = document.createElement('div');
    raiz.innerHTML = `<button class="gc-fab" type="button" aria-label="Abrir assistente do veículo" aria-expanded="false" aria-controls="gc-panel">${ICONE}</button>
<section class="gc-panel" id="gc-panel" role="dialog" aria-label="Assistente do veículo" hidden>
 <header class="gc-head"><div><strong>Assistente</strong><span class="gc-sub">seu veículo</span></div><button type="button" class="gc-x" data-nova>Nova conversa</button><button type="button" class="gc-x" data-fechar aria-label="Fechar">✕</button></header>
 <div class="gc-msgs" aria-live="polite"></div>
 <form class="gc-form"><input type="text" maxlength="500" placeholder="Pergunte sobre o seu veículo" aria-label="Sua pergunta" autocomplete="off"><button class="gc-send" aria-label="Enviar">${ENVIAR}</button></form>
 <div class="gc-note">Respostas geradas por IA. Confirme itens de segurança no manual ou em uma oficina.</div>
</section>`;
    document.body.append(...raiz.children);
    const q = s => document.querySelector(s);
    // guarda as referências dos elementos que vou usar
    el = { fab: q('.gc-fab'), panel: q('.gc-panel'), msgs: q('.gc-msgs'), sub: q('.gc-sub'), input: q('.gc-form input'), send: q('.gc-send') };
    // clique no botão redondo abre/fecha
    el.fab.onclick = () => abrir(el.panel.hidden);
    q('[data-fechar]').onclick = () => abrir(false);
    // "Nova conversa" limpa o histórico
    q('[data-nova]').onclick = () => { hist = []; salvar(); boasVindas(); };
    // enviar pelo Enter ou pelo botão
    q('.gc-form').onsubmit = e => { e.preventDefault(); const t = el.input.value; el.input.value = ''; enviar(t); };
    el.panel.addEventListener('keydown', e => { if (e.key === 'Escape') abrir(false); });
    // começa mostrando a conversa salva (se tiver)
    restaurar();
  }
  // se a página ainda está carregando espero ela terminar; senão monto na hora
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', montar); else montar();
})();
