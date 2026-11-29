function renderPrograma(cardElement, info, label) {
  const registrado = info?.km_ultima_troca != null;
  const kmFaltam = info?.km_faltam == null ? null : Number(info.km_faltam);
  const texto = registrado
    ? `Última troca: ${num(info.km_ultima_troca)} km · próxima: ${info.km_proxima_troca == null ? 'periodicidade não informada' : `${num(info.km_proxima_troca)} km`}`
    : 'Sem registro de troca.';
  $('.muted', cardElement).textContent = texto;
  const status = registrado && kmFaltam != null
    ? kmFaltam < 0 ? `Vencida a ${num(Math.abs(kmFaltam))} km` : `Faltam ${num(kmFaltam)} km`
    : 'Sem dados';
  prog(cardElement, info, status);
  $('h2', cardElement).textContent = label;
}

boot(async () => {
  const vehicle = await getV();
  if (!vehicle) return;

  const kmCard = card('Km atual');
  const kmValue = $('.stat', kmCard);
  kmValue.textContent = vehicle.km_atual == null ? 'Não informado' : num(vehicle.km_atual);
  kmValue.insertAdjacentHTML('afterend', ' <button id="editar-km" class="button secondary" type="button">Atualizar</button>');
  $('#editar-km').onclick = () => {
    const value = vehicle.km_atual ?? '';
    modal('Atualizar quilometragem', fld('Km atual', 'km', `type=number min=${vehicle.km_atual || 0} required`, value), async fd => {
      const result = await api(`/veiculos/${vid()}/quilometragem`, { method: 'POST', body: { km: Number(fd.get('km')) } });
      if (result) location.reload();
    });
  };

  renderPrograma(card('Óleo do motor'), vehicle.oleo, 'Óleo do motor');
  renderPrograma(card('Correia dentada'), vehicle.correia, 'Correia dentada');

  const license = card('Licenciamento');
  const licenseData = vehicle.licenciamento || {};
  const licenseStatus = licenseData.status || 'Não informado';
  setBadge($('.badge', license), /pago|em dia/i.test(licenseStatus) ? 'teal' : /venc/i.test(licenseStatus) ? 'amber' : 'neutral', licenseStatus);
  $('.muted', license).textContent = `Vencimento: ${fdate(licenseData.vencimento)}`;
  $('h2', license).textContent = 'Licenciamento';

  const alignment = card('Alinhamento');
  const alignmentStatus = vehicle.alinhamento?.status || 'Não informado';
  setBadge($('.badge', alignment), alignmentStatus === 'Alinhado' ? 'teal' : 'neutral', alignmentStatus);
  $('.muted', alignment).textContent = `Último alinhamento: ${fdate(vehicle.alinhamento?.data)}`;
  $('h2', alignment).textContent = 'Alinhamento';

  renderPrograma(card('Pneus'), vehicle.pneus_programados, 'Troca de pneus');

  const today = new Date();
  const from = new Date(today);
  from.setMonth(today.getMonth() - 6);
  const report = await api(`/veiculos/${vid()}/relatorio?de=${iso(from)}&ate=${iso(today)}`);
  if (report) {
    $('.stat', card('Gasto nos últimos 6 meses')).textContent = brl(report.total_periodo);
    $('.stat', card('Custo por km')).textContent = report.custo_por_km == null ? '—' : brl(report.custo_por_km);
  }
});
