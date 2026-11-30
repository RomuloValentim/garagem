// campos do formulário de veículo: [rótulo, nome do campo, atributos HTML]
const CAMPOS=[['Placa (antiga ou Mercosul)','placa','maxlength=8 required placeholder=ABC1D23'],['RENAVAM','renavam','required'],['Chassi (17 caracteres)','chassi','maxlength=17'],['Marca','marca','required'],['Modelo','modelo','required'],['Ano do modelo','ano_modelo','type=number required'],['Cor','cor','required'],['Km atual','km_atual','type=number min=0']];
// abre o formulário. Se vier um veículo (v) é edição; sem nada é cadastro novo
function abrir(v){
 modal(v?'Editar veículo':'Novo veículo',CAMPOS.map(([l,n,a])=>fld(l,n,a+(v&&['renavam'].includes(n)?' readonly':''),v?.[n])).join(''),async fd=>{
  // monto o objeto que vai pra API só com os campos preenchidos (ano e km viram número)
  const b={};CAMPOS.forEach(([,n])=>{const x=String(fd.get(n)).trim();if(x!=='')b[n]=['ano_modelo','km_atual'].includes(n)?+x:x});
  // valida a placa antes de enviar: aceita antiga (ABC1234) e Mercosul (ABC1D23)
  if(b.placa&&!/^[A-Za-z]{3}-?\d[A-Za-z0-9]\d{2}$/.test(b.placa))throw new Error('Placa em formato inválido')
  // RENAVAM só números, com 9 a 11 dígitos
  if(b.renavam&&!/^\d{9,11}$/.test(b.renavam))throw new Error('RENAVAM em formato inválido')
  // edição = PUT /veiculos/<id>; cadastro = POST /veiculos
  const r=await api('/veiculos'+(v?'/'+v.id:''),{method:v?'PUT':'POST',body:b});
  // ao cadastrar, seleciono o veículo e volto à lista sem manter ?novo=1
  if(r){const nid=r.veiculo?.id??r.id;if(!v&&nid)localStorage.setItem('veiculoId',nid);location.href='meu-carro.html'}})}
// antes de abrir o formulário, confiro se o plano ainda permite mais um veículo
async function adicionar(){
 const s=await api('/planos/status').catch(()=>null);
 if(s&&(s.trial_expirado||(s.limite_veiculos&&App.veiculos.length>=s.limite_veiculos))){
  toast('',1,'Faça upgrade para adicionar mais carros. <a href="planos.html" style="color:#fff;text-decoration:underline">Ver planos</a>');return}
 abrir()}
// monta a tela "Meu carro"
boot(async()=>{
 // escondo o aviso fixo de limite quando a API está ligada (o servidor é quem manda nessa regra)
 const lim=$('.notice-red');if(CFG.CONECTAR&&lim)lim.classList.add('hidden');
 // App.veiculos foi carregado pelo initLayout (app.js); aqui só procuro o selecionado
 const list=App.veiculos,cur=list.find(v=>String(v.id)===vid());
 // preenche o card de documentos com os dados do veículo selecionado
 if(cur){[cur.placa,cur.renavam,cur.chassi||'—',`${cur.marca||''} ${cur.modelo||''}`,cur.ano_modelo,cur.cor].forEach((x,i)=>$$('.doc-grid p')[i].textContent=x??'—')}
 // tabela com todos os veículos do usuário
 const tb=$('#veiculos tbody');
 // uma linha por veículo, com botões Selecionar e Editar
 if(list.length){tb.innerHTML=list.map(v=>`<tr><td data-label="Veículo">${esc(vname(v))}</td><td data-label="Placa">${esc(v.placa)}</td><td data-label="Km atual">${num(v.km_atual)}</td><td data-label="">${String(v.id)===vid()?'Selecionado':`<span class="button secondary" data-sel="${v.id}">Selecionar</span>`} <span class="button secondary" data-ed="${v.id}">Editar</span></td></tr>`).join('')}
 // clique nos botões da tabela: selecionar troca o carro ativo, editar abre o formulário
 tb.onclick=e=>{const s=e.target.dataset.sel,d=e.target.dataset.ed;
  if(s){localStorage.setItem('veiculoId',s);location.reload()}
  if(d)abrir(list.find(v=>String(v.id)===d))};
 // botão de adicionar veículo
 $('.card-head .button').onclick=adicionar;
 // envio do CRLV pra leitura automática. Como o OCR é stub (501), caio no cadastro manual
 $('.upload-box').onclick=()=>pickFile('.pdf,.jpg,.jpeg,.png',async f=>{
  try{const r=await upload(R.ocr,f);if(r)toast('CRLV enviado')}
  catch(e){if(e.status===501){toast('Extração automática ainda não disponível, preencha manualmente',1);abrir()}}});
 // ?novo=1 na URL abre o formulário sozinho (usado no primeiro acesso)
 if(/novo=1/.test(location.search))abrir();
});
