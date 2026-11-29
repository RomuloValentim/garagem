const STATUS = ['Pago', 'Pendente', 'Vencendo', 'Em dia'];

boot(async () => {
  let vehicle = await getV();
  for (const [title, key] of [['IPVA', 'ipva'], ['Licenciamento', 'licenciamento']]) {
    const currentCard = card(title);
    const box = $('.upload-box', currentCard);
    const draw = data => {
      if (!data) return;
      const status = data.status || 'Não informado';
      setBadge($('.badge', currentCard), /pago|em dia/i.test(status) ? 'teal' : /venc/i.test(status) ? 'amber' : 'red', status);
      $('.stat', currentCard).textContent = data.valor == null ? '—' : brl(data.valor);
      $('.due', currentCard).textContent = `Vencimento: ${fdate(data.vencimento)}`;
      box.textContent = data.tem_comprovante ? 'Ver comprovante' : 'Enviar comprovante';
      currentCard.dataset.tem = data.tem_comprovante ? '1' : '';
    };
    const refresh = async () => {
      vehicle = await getV();
      draw(vehicle?.[key]);
    };
    draw(vehicle?.[key]);
    const path = `/veiculos/${vid()}/impostos/${key}/comprovante`;
    box.onclick = async () => {
      if (currentCard.dataset.tem) {
        const url = await blobUrl(path);
        if (url) window.open(url, '_blank');
      } else {
        pickFile('.pdf,.jpg,.jpeg,.png', async file => {
          try {
            if (await upload(path, file)) {
              toast('Comprovante enviado');
              await refresh();
            }
          } catch (_) { }
        });
      }
    };
    $('.card-head', currentCard).insertAdjacentHTML('beforeend', '<button class="small" data-edit>Editar</button>');
    $('[data-edit]', currentCard).onclick = () => {
      const status = $('.badge', currentCard).textContent.trim();
      const amount = vehicle?.[key]?.valor ?? '';
      const due = vehicle?.[key]?.vencimento ?? '';
      modal(`Editar ${title}`,
        `<label class="field"><span class="field-label">Status</span><select name="status">${STATUS.map(item => `<option ${item === status ? 'selected' : ''}>${item}</option>`).join('')}</select></label>`
        + fld('Valor (R$)', 'valor', 'type=number step=0.01 min=0', amount)
        + fld('Data de vencimento', 'vencimento', 'type=date', due)
        + fld('Comprovante (PDF, JPG ou PNG)', 'arquivo', 'type=file accept=.pdf,.jpg,.jpeg,.png'),
      async (fd, form) => {
        const body = {
          [`${key}_status`]: fd.get('status'),
          [`${key}_vencimento`]: fd.get('vencimento') || null,
        };
        if (fd.get('valor') !== '') body[`${key}_valor`] = Number(fd.get('valor'));
        const result = await api(`/veiculos/${vid()}/impostos`, { method: 'PUT', body });
        const file = form.elements.arquivo.files[0];
        if (result && file) await upload(path, file);
        if (result) {
          toast('Imposto atualizado');
          await refresh();
        }
      });
    };
  }
});
