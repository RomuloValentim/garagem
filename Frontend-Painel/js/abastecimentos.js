async function carregarAbastecimentos() {
  const response = await api(`/veiculos/${vid()}/abastecimentos`);
  if (!response) return;
  const rows = response.abastecimentos || [];
  $('#abastecimentos tbody').innerHTML = rows.length
    ? rows.map(item => `<tr><td data-label="Data">${fdate(item.data_abastecimento)}</td><td data-label="Quantidade">${num(item.quantidade_litros)} L</td><td data-label="Combustível">${item.tipo_combustivel === 'alcool' ? 'Álcool' : 'Gasolina'}</td><td data-label="Valor">${brl(item.valor)}</td></tr>`).join('')
    : '<tr><td colspan="4">Nenhum abastecimento registrado.</td></tr>';
}

function novoAbastecimento() {
  modal('Registrar abastecimento',
    fld('Data do abastecimento', 'data_abastecimento', 'type=date required', iso(new Date()))
    + fld('Quantidade (litros)', 'quantidade_litros', 'type=number min=0.001 step=0.001 required')
    + '<label class="field"><span class="field-label">Combustível</span><select name="tipo_combustivel" required><option value="gasolina">Gasolina</option><option value="alcool">Álcool</option></select></label>'
    + fld('Valor total (R$)', 'valor', 'type=number min=0 step=0.01 required'),
  async fd => {
    const body = {
      data_abastecimento: fd.get('data_abastecimento'),
      quantidade_litros: Number(fd.get('quantidade_litros')),
      tipo_combustivel: fd.get('tipo_combustivel'),
      valor: Number(fd.get('valor')),
    };
    const result = await api(`/veiculos/${vid()}/abastecimentos`, { method: 'POST', body });
    if (result) {
      toast('Abastecimento registrado');
      await carregarAbastecimentos();
    }
  });
}

async function atualizarQuilometragem() {
  const vehicle = await getV();
  if (!vehicle) return;
  modal('Atualizar quilometragem',
    `<p class="muted">Informe o valor atual do hodômetro. A quilometragem não pode ser reduzida.</p>`
    + fld('Km atual', 'km', `type=number min=${vehicle.km_atual || 0} step=1 required`, vehicle.km_atual ?? ''),
  async fd => {
    const result = await api(`/veiculos/${vid()}/quilometragem`, {
      method: 'POST',
      body: { km: Number(fd.get('km')) },
    });
    if (result) {
      toast('Quilometragem atualizada');
      const currentKm = $('.current-km');
      if (currentKm) currentKm.textContent = `${num(result.km_atual)} km`;
    }
  });
}

boot(async () => {
  const vehicle = await getV();
  $('.current-km').textContent = vehicle?.km_atual == null ? 'Não informado' : `${num(vehicle.km_atual)} km`;
  $('[data-add-fuel]').onclick = novoAbastecimento;
  $('[data-update-km]').onclick = atualizarQuilometragem;
  await carregarAbastecimentos();
  if (new URLSearchParams(location.search).get('atualizar_km') === '1') {
    history.replaceState(null, '', location.pathname);
    atualizarQuilometragem();
  }
});
