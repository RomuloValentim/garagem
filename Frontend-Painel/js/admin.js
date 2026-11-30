/* =====================================================================
   admin.js — página de Administração (métricas + configurações)
   Uma chamada só (GET /admin/painel) traz tudo; depois eu desenho cada pedaço.
   Só funciona pra e-mails listados em ADMIN_EMAILS no servidor.
   ===================================================================== */

// nomes bonitos pros planos e pros status de pagamento (o banco guarda em inglês/minúsculo)
const NOME_PLANO = { free: 'Grátis', basico: 'Básico', plus: 'Plus', premium: 'Premium' };
const STATUS_PAGAMENTO = {
  PENDING: ['Pendente', 'amber'], CONFIRMED: ['Pago', 'teal'], RECEIVED: ['Pago', 'teal'],
  OVERDUE: ['Vencido', 'red'], REFUNDED: ['Estornado', 'neutral'], CHARGEBACK: ['Contestado', 'red'],
  DELETED: ['Cancelado', 'neutral'],
};

// uma linha "rótulo ........ valor" dentro de um kv-list
const linha = (rotulo, valor) => `<div><span class="muted">${esc(rotulo)}</span><span>${valor}</span></div>`;
// selo verde/cinza pra dizer se uma integração está configurada
const selo = (ok, textoOk = 'Configurado', textoNao = 'Não configurado') =>
  `<span class="badge badge-${ok ? 'teal' : 'neutral'}">${ok ? textoOk : textoNao}</span>`;

boot(async () => {
  const aviso = $('#adm-aviso');

  let d;
  try {
    d = await api('/admin/painel');
  } catch (e) {
    // 403 = o usuário não é admin. Mostro uma mensagem explicando em vez de uma tela vazia.
    aviso.innerHTML = `<div class="notice notice-red">${e.status === 403
      ? 'Você não tem permissão para ver esta página. Adicione o seu e-mail em ADMIN_EMAILS no servidor.'
      : 'Não foi possível carregar o painel agora.'}</div>`;
    $('#kpis').innerHTML = '';
    return;
  }
  if (!d) return;   // modo prévia (API desligada)

  const m = d.metricas, u = m.usuarios;

  /* ---- números principais ---- */
  const kpi = (titulo, valor, sub = '') =>
    `<article class="card"><div class="card-head"><h2>${titulo}</h2></div><strong class="stat">${valor}</strong>${sub ? `<div class="adm-sub">${sub}</div>` : ''}</article>`;
  $('#kpis').innerHTML =
    kpi('Usuários', num(u.total), `${num(u.novos_7d)} nos últimos 7 dias · ${num(u.novos_30d)} em 30 dias`) +
    kpi('Veículos cadastrados', num(m.veiculos), `${num(m.manutencoes)} manutenções · ${num(m.sinistros)} sinistros`) +
    kpi('Perguntas ao assistente (hoje)', num(m.chat.hoje), `${num(m.chat['7d'])} em 7 dias · ${num(m.chat.usuarios_7d)} usuários`) +
    kpi('Receita confirmada', brl(m.pagamentos.receita), `${num(m.pagamentos.pagos)} pagos · ${num(m.pagamentos.pendentes)} pendentes`) +
    kpi('Teste grátis ativo', num(u.trial_ativo), `${num(u.trial_vencido)} com o teste vencido`) +
    kpi('E-mails verificados', num(u.verificados), u.total ? Math.round(u.verificados / u.total * 100) + '% dos usuários' : '');

  /* ---- gráfico de cadastros por dia ---- */
  const dias = m.cadastros_por_dia, maior = Math.max(1, ...dias.map(x => x.total));   // maior valor define a altura 100%
  $('#grafico').innerHTML = dias.map(x =>
    `<div class="chart-col"><span class="chart-value">${x.total}</span><div class="chart-bar" style="height:${Math.max(3, x.total / maior * 78)}%"></div><span>${esc(x.dia)}</span></div>`
  ).join('');

  /* ---- usuários por plano ---- */
  $('#planos').innerHTML = Object.keys(NOME_PLANO).map(p => linha(NOME_PLANO[p], num(u.por_plano[p] || 0))).join('');

  /* ---- integrações (só mostra se está configurado; nunca mostra chave) ---- */
  const i = d.integracoes;
  $('#integ').innerHTML =
    linha('Ambiente', esc(i.ambiente)) +
    linha('Banco de dados', esc(i.banco)) +
    linha('Gemini (assistente)', selo(i.gemini)) +
    linha('Asaas (pagamentos)', selo(i.asaas, `Configurado (${esc(i.asaas_ambiente)})`)) +
    linha('Token do webhook', selo(i.asaas_webhook)) +
    linha('E-mail', i.email ? esc(i.email) : selo(false)) +
    linha('URL do webhook', `<code style="font-size:11px;overflow-wrap:anywhere">${esc(CFG.API)}/pagamentos/asaas/webhook</code>`);

  $('#chat').innerHTML =
    linha('Perguntas hoje', num(m.chat.hoje)) + linha('Últimos 7 dias', num(m.chat['7d'])) +
    linha('Total', num(m.chat.total)) + linha('Usuários que usaram (7 dias)', num(m.chat.usuarios_7d));

  /* ---- formulário de configurações: preenche com os valores atuais ---- */
  const form = $('#cfg');
  Object.entries(d.configuracoes).forEach(([chave, valor]) => { if (form.elements[chave]) form.elements[chave].value = valor; });

  form.onsubmit = async e => {
    e.preventDefault();
    // pega todos os campos do formulário e manda de uma vez
    const corpo = Object.fromEntries(new FormData(form));
    try {
      const r = await api('/admin/configuracoes', { method: 'PUT', body: corpo });
      if (r) toast('Configurações salvas');
    } catch (_) { /* o api() já mostrou o motivo do erro */ }
  };

  /* ---- tabelas ---- */
  $('#usuarios tbody').innerHTML = d.usuarios.map(x =>
    `<tr><td data-label="Nome">${esc(x.nome)}</td><td data-label="E-mail">${esc(x.email)}${x.verificado ? '' : ' <span class="badge badge-neutral">não verificado</span>'}</td><td data-label="Plano">${esc(NOME_PLANO[x.plano] || x.plano)}</td><td data-label="Veículos">${num(x.veiculos)}</td><td data-label="Cadastro">${fdate(x.criado_em)}</td></tr>`
  ).join('') || '<tr><td colspan="5" class="muted">Nenhum usuário ainda.</td></tr>';

  $('#pagamentos tbody').innerHTML = d.pagamentos.map(x => {
    const [texto, cor] = STATUS_PAGAMENTO[x.status] || [x.status, 'neutral'];
    return `<tr><td data-label="Usuário">${esc(x.usuario)}</td><td data-label="Plano">${esc(NOME_PLANO[x.plano] || x.plano)}</td><td data-label="Valor">${brl(x.valor)}</td><td data-label="Status"><span class="badge badge-${cor}">${esc(texto)}</span></td><td data-label="Data">${fdate(x.criado_em)}</td></tr>`;
  }).join('') || '<tr><td colspan="5" class="muted">Nenhum pagamento ainda.</td></tr>';
});
