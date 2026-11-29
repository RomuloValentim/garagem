// tipos de sinistro; base() monta a URL da API do veículo selecionado
const TIPOS=['Colisão','Furto/roubo','Incêndio','Alagamento','Outro'],base=()=>`/veiculos/${vid()}/sinistros`;
// formulário de novo sinistro (com fotos e B.O. opcionais)
function abrir(){
 modal('Registrar sinistro',`<label class="field"><span class="field-label">Tipo</span><select name="tipo">${TIPOS.map(t=>`<option>${t}</option>`).join('')}</select></label>`
  +fld('Data do ocorrido','data_ocorrido','type=date required',iso(new Date()))+fld('Local','local','')
  +'<label class="field"><span class="field-label">Descrição</span><textarea name="descricao" rows="3"></textarea></label><label><input type="checkbox" name="seguro_acionado"> Seguro acionado</label>'
  +fld('Fotos (pode escolher várias)','fotos','type=file accept=.jpg,.jpeg,.png multiple')+fld('Boletim de ocorrência','bo','type=file accept=.pdf,.jpg,.jpeg,.png'),
 // ao salvar: primeiro crio o sinistro, depois envio as fotos e o B.O. (o servidor precisa do id dele antes)
 async(fd,f)=>{
  // dados do sinistro
  const b={tipo:fd.get('tipo'),data_ocorrido:fd.get('data_ocorrido'),local:fd.get('local'),descricao:fd.get('descricao'),seguro_acionado:!!fd.get('seguro_acionado')};
  if(!b.data_ocorrido){toast('Informe a data',1);throw 0}
  // cria o sinistro
  const r=await api(base(),{method:'POST',body:b});if(!r)return;
  // id do sinistro recém-criado
  const id=r.id??r.sinistro?.id;
  // envia cada foto escolhida
  for(const x of f.elements.fotos.files)await upload(`${base()}/${id}/fotos`,x,/\.(jpe?g|png)$/i);
  // envia o B.O., se tiver
  if(f.elements.bo.files[0])await upload(`${base()}/${id}/bo`,f.elements.bo.files[0]);
  toast('Sinistro registrado');load()})}
// carrega e desenha a lista de sinistros
async function load(){
 // lista os sinistros do veículo
 const r=await api(base());if(!r)return;
 const l=Array.isArray(r)?r:(r.sinistros||[]);
 // cria a caixa da lista na primeira vez
 let box=$('#lista');if(!box){box=document.createElement('div');box.id='lista';$('.empty-state').after(box)}
 // esconde a mensagem "nenhum sinistro" quando tem itens
 $('.empty-state').classList.toggle('hidden',!!l.length);
 // um card por sinistro, com fotos, B.O. e botão excluir
 box.innerHTML=l.map(s=>`<article class="card" data-id="${s.id}"><div class="card-head"><h2>${esc(s.tipo)}</h2><span class="badge badge-${s.seguro_acionado?'teal':'amber'}">${s.seguro_acionado?'Seguro acionado':'Sem seguro'}</span></div><p class="muted">${fdate(s.data_ocorrido)} · ${esc(s.local||'—')}</p><p>${esc(s.descricao||'')}</p><div class="fotos" style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">${(s.fotos||[]).map(f=>`<img data-foto="${f.id}" alt="Foto do sinistro" style="width:90px;height:90px;object-fit:cover;border-radius:8px">`).join('')}</div>${s.bo_anexado?'<span class="button secondary" data-bo>Ver B.O.</span> ':''}<span class="button secondary" data-del>Excluir</span></article>`).join('');
 // as fotos são protegidas por login, então baixo cada uma com o token e coloco no <img>
 $$('img[data-foto]',box).forEach(async i=>{try{const u=await blobUrl(`${base()}/${i.closest('[data-id]').dataset.id}/fotos/${i.dataset.foto}`);if(u)i.src=u}catch(_){}})}
// monta a tela
boot(async()=>{
 $('.page-head-row .button').onclick=abrir;
 // um ouvinte só pra todos os botões da lista (excluir sinistro e ver B.O.)
 $('.page').addEventListener('click',async e=>{const c=e.target.closest('[data-id]');if(!c)return;
  if(e.target.dataset.del!==undefined&&confirm('Excluir este sinistro?')){const r=await api(`${base()}/${c.dataset.id}`,{method:'DELETE'});if(r){toast('Sinistro excluído');load()}}
  if(e.target.dataset.bo!==undefined){const u=await blobUrl(`${base()}/${c.dataset.id}/bo`);if(u)window.open(u,'_blank')}});
 load()});
