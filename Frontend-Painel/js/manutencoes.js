const TIPOS = ['Troca de óleo', 'Troca de pneus', 'Troca de pastilhas de freio', 'Troca de correia dentada', 'Revisão programada', 'Alinhamento e balanceamento', 'Troca de filtro de ar', 'Troca de bateria'];
const TIPOS_PROGRAMADOS = { oleo: 'Troca de óleo', correia: 'Troca de correia dentada', pneus: 'Troca de pneus' };
let programadas = [];
let outras = [];

const tipoField = value => `<label class="field"><span class="field-label">Tipo de manutenção</span><input name="tipo_manutencao" list="tipos" autocomplete="off" required value="${esc(value || '')}"><datalist id="tipos">${TIPOS.map(t => `<option value="${t}">`).join('')}</datalist></label>`;
const check = (name, label, value) => `<label><input type="checkbox" name="${name}" ${value ? 'checked' : ''}> ${label}</label>`;

function formProgramada(m = {}) {
  const tipo = m.programada_tipo || 'oleo';
  return `<label class="field"><span class="field-label">Serviço programado</span><select name="programada_tipo">${Object.entries(TIPOS_PROGRAMADOS).map(([key, title]) => `<option value="${key}" ${key === tipo ? 'selected' : ''}>${title}</option>`).join('')}</select></label>`
    + fld('Data da troca', 'data_manutencao', 'type=date required', (m.data_manutencao || iso(new Date())).slice(0, 10))
    + fld('Km da troca', 'km_manutencao', 'type=number min=0 required', m.km_manutencao)
    + fld('Valor (R$)', 'valor', 'type=number min=0 step=0.01 required', m.valor)
    + `<div data-tipo="oleo">${fld('Tipo de óleo', 'oleo_tipo', 'required maxlength=50', m.oleo_tipo)}<fieldset class="field"><legend class="field-label">Filtros trocados</legend>${check('filtro_ar_trocado', 'Ar', m.filtro_ar_trocado)} ${check('filtro_oleo_trocado', 'Óleo', m.filtro_oleo_trocado)} ${check('filtro_cabine_trocado', 'Cabine', m.filtro_cabine_trocado)} ${check('filtro_combustivel_trocado', 'Combustível', m.filtro_combustivel_trocado)}</fieldset></div>`
    + `<div data-tipo="correia">${fld('Oficina', 'oficina', 'maxlength=100', m.oficina)}</div>`
    + `<div data-tipo="pneus">${fld('Lugar da compra', 'local_compra', 'maxlength=150', m.local_compra)}</div>`
    + fld('Periodicidade (km até a próxima troca)', 'periodicidade_km', 'type=number min=1 required', m.periodicidade_km);
}

function setTipoFields(form) {
  const tipo = form.elements.programada_tipo.value;
  form.querySelectorAll('[data-tipo]').forEach(section => {
    const active = section.dataset.tipo === tipo;
    section.classList.toggle('hidden', !active);
    section.querySelectorAll('input').forEach(input => {
      input.required = active && ['oleo_tipo'].includes(input.name);
    });
  });
  form.elements.oficina.required = tipo === 'correia';
  form.elements.local_compra.required = tipo === 'pneus';
}

function abrirProgramada(m) {
  const form = modal(m ? 'Editar manutenção programada' : 'Nova manutenção programada', formProgramada(m), async fd => {
    const tipo = fd.get('programada_tipo');
    const body = {
      tipo_manutencao: TIPOS_PROGRAMADOS[tipo],
      programada_tipo: tipo,
      data_manutencao: fd.get('data_manutencao'),
      km_manutencao: Number(fd.get('km_manutencao')),
      valor: Number(fd.get('valor')),
      periodicidade_km: Number(fd.get('periodicidade_km')),
    };
    if (tipo === 'oleo') {
      body.oleo_tipo = fd.get('oleo_tipo');
      for (const field of ['filtro_ar_trocado', 'filtro_oleo_trocado', 'filtro_cabine_trocado', 'filtro_combustivel_trocado']) {
        body[field] = fd.has(field);
      }
    } else if (tipo === 'correia') body.oficina = fd.get('oficina');
    else body.local_compra = fd.get('local_compra');
    if (!m) body.veiculo_id = Number(vid());
    const result = await api('/manutencoes' + (m ? `/${m.id}` : ''), { method: m ? 'PUT' : 'POST', body });
    if (result) {
      toast('Manutenção salva');
      await Promise.all([load(), resumo()]);
    }
  });
  setTipoFields(form);
  form.elements.programada_tipo.addEventListener('change', () => setTipoFields(form));
}

function abrirOutra(m) {
  const body = tipoField(m?.tipo_manutencao)
    + fld('Data da manutenção', 'data_manutencao', 'type=date required', (m?.data_manutencao || iso(new Date())).slice(0, 10))
    + fld('Km no momento', 'km_manutencao', 'type=number min=0 required', m?.km_manutencao)
    + fld('Oficina', 'oficina', 'maxlength=100', m?.oficina)
    + fld('Valor (R$)', 'valor', 'type=number min=0 step=0.01', m?.valor)
    + fld('Garantia em dias (opcional)', 'garantia_dias', 'type=number min=0', m?.garantia_dias);
  modal(m ? 'Editar manutenção' : 'Nova manutenção', body, async fd => {
    const data = {
      tipo_manutencao: String(fd.get('tipo_manutencao')).trim(),
      data_manutencao: fd.get('data_manutencao'),
      km_manutencao: Number(fd.get('km_manutencao')),
      oficina: fd.get('oficina'),
      valor: fd.get('valor') ? Number(fd.get('valor')) : 0,
      garantia_dias: fd.get('garantia_dias') ? Number(fd.get('garantia_dias')) : null,
    };
    if (!m) data.veiculo_id = Number(vid());
    const result = await api('/manutencoes' + (m ? `/${m.id}` : ''), { method: m ? 'PUT' : 'POST', body: data });
    if (result) {
      toast('Manutenção salva');
      await Promise.all([load(), resumo()]);
    }
  });
}

async function load() {
  const [programadasResponse, outrasResponse] = await Promise.all([
    api(`/manutencoes?veiculo_id=${vid()}&categoria=programada`),
    api(`/manutencoes?veiculo_id=${vid()}&categoria=outras`),
  ]);
  if (!programadasResponse || !outrasResponse) return;
  programadas = programadasResponse.manutencoes || [];
  outras = outrasResponse.manutencoes || [];
  $('#programadas tbody').innerHTML = programadas.length
    ? programadas.map(m => {
      const local = m.programada_tipo === 'correia' ? m.oficina : m.local_compra;
      const prox = m.periodicidade_km ? `${num(Number(m.km_manutencao) + Number(m.periodicidade_km))} km` : '—';
      const filtros = [
        ['filtro_ar_trocado', 'Ar'], ['filtro_oleo_trocado', 'Óleo'],
        ['filtro_cabine_trocado', 'Cabine'], ['filtro_combustivel_trocado', 'Combustível'],
      ].filter(([key]) => m[key]).map(([, label]) => label);
      const detalhes = [
        m.oleo_tipo,
        m.programada_tipo === 'oleo' ? `Filtros trocados: ${filtros.length ? filtros.join(', ') : 'nenhum informado'}` : null,
      ].filter(Boolean).map(value => `<div class="muted">${esc(value)}</div>`).join('');
      return `<tr><td data-label="Data">${fdate(m.data_manutencao)}</td><td data-label="Serviço">${esc(m.tipo_manutencao)}${detalhes}</td><td data-label="Km">${num(m.km_manutencao)} km</td><td data-label="Oficina / compra">${esc(local || '—')}</td><td data-label="Valor">${brl(m.valor)}</td><td data-label="Periodicidade / próxima">${m.periodicidade_km ? `${num(m.periodicidade_km)} km · próxima em ${prox}` : 'Não informada'}</td><td data-label=""><button class="button secondary" data-programada-ed="${m.id}">Editar</button></td></tr>`;
    }).join('')
    : '<tr><td colspan="7">Nenhuma manutenção programada registrada.</td></tr>';
  $('#outras tbody').innerHTML = outras.length
    ? outras.map(m => `<tr><td data-label="Data">${fdate(m.data_manutencao)}</td><td data-label="Serviço">${esc(m.tipo_manutencao)}</td><td data-label="Oficina">${esc(m.oficina || '—')}</td><td data-label="Km">${num(m.km_manutencao)} km</td><td data-label="Valor">${brl(m.valor)}</td><td data-label="Garantia">${m.garantia_dias ? `${m.garantia_dias} dias` : '—'}</td><td data-label=""><button class="button secondary" data-outra-ed="${m.id}">Editar</button> <button class="button secondary" data-del="${m.id}">Excluir</button></td></tr>`).join('')
    : '<tr><td colspan="7">Nenhuma outra manutenção registrada.</td></tr>';
}

async function resumo() {
  const vehicle = await getV();
  if (!vehicle) return;
  const latest = (type) => programadas.find(m => m.programada_tipo === type);
  for (const [type, selector] of [['oleo', '#resumo-oleo'], ['correia', '#resumo-correia'], ['pneus', '#resumo-pneus']]) {
    const el = $(selector);
    const m = latest(type);
    el.textContent = m
      ? `Última troca: ${fdate(m.data_manutencao)} · ${num(m.km_manutencao)} km${m.periodicidade_km ? ` · próxima em ${num(Number(m.km_manutencao) + Number(m.periodicidade_km))} km` : ''}`
      : 'Nenhum registro cadastrado.';
  }
}

boot(async () => {
  $('.page-head-row [data-new-programada]').onclick = () => abrirProgramada();
  $('.page-head-row [data-new-outra]').onclick = () => abrirOutra();
  $('#programadas tbody').onclick = event => {
    const id = event.target.dataset.programadaEd;
    if (id) abrirProgramada(programadas.find(item => String(item.id) === id));
  };
  $('#outras tbody').onclick = async event => {
    const { outraEd, del } = event.target.dataset;
    if (outraEd) abrirOutra(outras.find(item => String(item.id) === outraEd));
    if (del && confirm('Excluir esta manutenção?')) {
      const result = await api(`/manutencoes/${del}`, { method: 'DELETE' });
      if (result) {
        toast('Manutenção excluída');
        await Promise.all([load(), resumo()]);
      }
    }
  };
  await load();
  await resumo();
});
