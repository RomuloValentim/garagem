/* =====================================================================
   planos.js — tela de planos
   - Lista os planos que vêm da API (com o preço que o admin definiu).
   - Se o pagamento online (Asaas) estiver ligado: pede CPF/CNPJ, cria a cobrança e abre o link.
   - Se não estiver (desenvolvimento): troca o plano na hora, com pagamento de mentira.
   ===================================================================== */
boot(async () => {
  const grade = $('.plans-grid');

  // veio redirecionado porque o período grátis acabou
  if (/trial=1/.test(location.search))
    $('.page-head').insertAdjacentHTML('afterend', '<div class="notice notice-red" style="margin-bottom:12px">Seu período grátis terminou. Escolha um plano para continuar.</div>');

  // busco as três coisas ao mesmo tempo (mais rápido do que uma de cada vez)
  const [pl, st, pg] = await Promise.all([
    api('/planos').catch(() => null),
    api('/planos/status').catch(() => null),
    api('/pagamentos/meus').catch(() => null),
  ]);

  // texto de baixo do título: situação atual do usuário
  if (st) $('.page-head p').textContent = st.plano !== 'free'
    ? 'Seu plano atual: ' + st.plano + '.'
    : st.trial_expirado ? 'Seu período grátis acabou.' : `Faltam ${st.dias_restantes_trial} dias do seu período grátis.`;

  // se tem cobrança pendente, mostra um aviso com o link pra continuar pagando
  const pendente = pg?.pagamentos?.find(p => p.status === 'PENDING' && p.pagamento_url);
  if (pendente && /^https:\/\//.test(pendente.pagamento_url))
    $('.page-head').insertAdjacentHTML('afterend', `<div class="notice notice-amber" style="margin-bottom:12px">Você tem um pagamento pendente do plano ${esc(pendente.plano)} (${brl(pendente.valor)}). <a href="${esc(pendente.pagamento_url)}">Pagar agora</a>. Depois que o pagamento for confirmado, o seu plano muda sozinho.</div>`);

  const online = !!pl?.pagamento_online;   // o Asaas está configurado no servidor?
  const lista = Array.isArray(pl) ? pl : pl?.planos;

  // desenha os cards dos planos
  if (lista) grade.innerHTML = lista.map(p => {
    const atual = st?.plano === p.id;   // este é o plano que o usuário já tem?
    const botao = atual ? '<span class="button secondary">Plano atual</span>'
      : p.id === 'free' ? ''             // não tem "upgrade" pro plano grátis
      : `<span class="button" data-plano="${esc(p.id)}">Fazer upgrade</span>`;
    return `<article class="plan-card${atual ? ' plan-active' : ''}"><h2>${esc(p.nome)}</h2><div class="plan-price">${esc(p.preco)}</div><p class="muted">${p.limite_veiculos ? p.limite_veiculos + (p.limite_veiculos > 1 ? ' veículos' : ' veículo') : 'Veículos ilimitados'}</p><ul>${(p.recursos || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>${botao}</article>`;
  }).join('');
  else grade.innerHTML = '<p class="muted">Não foi possível carregar os planos.</p>';

  // clique em "Fazer upgrade" (uso um ouvinte só na grade, em vez de um por botão)
  grade.onclick = async e => {
    const b = e.target.closest('[data-plano]');
    if (!b) return;
    const plano = b.dataset.plano, nome = $('h2', b.closest('.plan-card')).textContent;

    if (online) {
      // pagamento de verdade: o Asaas exige CPF ou CNPJ de quem paga
      modal(`Assinar o plano ${esc(nome)}`,
        fld('CPF ou CNPJ do pagador', 'cpf_cnpj', 'required inputmode="numeric" maxlength="18"') +
        '<p class="muted">Você será levado à página segura do Asaas para pagar com Pix, boleto ou cartão.</p>',
        async fd => {
          const r = await api('/planos/upgrade', { method: 'POST', body: { plano, cpf_cnpj: fd.get('cpf_cnpj') } });
          // o servidor devolve o link da cobrança; só aceito links https por segurança
          if (r?.pagamento_url && /^https:\/\//.test(r.pagamento_url)) location.href = r.pagamento_url;
          else if (r) toast(r.msg || 'Cobrança criada');
        }, 'Ir para o pagamento');
      return;
    }

    // modo desenvolvimento: sem Asaas, o plano muda na hora
    if (!confirm(`Trocar para o plano ${nome}?`)) return;
    if (await api('/planos/upgrade', { method: 'POST', body: { plano } })) {
      toast('Plano alterado');
      setTimeout(() => location.href = 'planos.html', 800);
    }
  };
});
