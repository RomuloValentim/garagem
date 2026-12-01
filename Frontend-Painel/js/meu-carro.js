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
 // o CRLV fica anexado ao veículo, sem passar por leitura automática
 const arquivoCrlv=$('#arquivoCrlv'),statusCrlv=$('#statusCrlv');
 if(!cur){arquivoCrlv.disabled=true;statusCrlv.textContent='Cadastre um veículo antes de anexar o CRLV.'}
 else{
  statusCrlv.textContent=cur.tem_crlv?'Já existe um CRLV anexado. Selecione outro arquivo para substituir.':'Selecione um arquivo para enviar.';
  arquivoCrlv.onchange=async()=>{
   const f=arquivoCrlv.files?.[0];if(!f)return;
   if(f.size>10*1024*1024){toast('O arquivo deve ter no máximo 10 MB',1);statusCrlv.textContent='O arquivo ultrapassa o limite de 10 MB.';arquivoCrlv.value='';return}
   arquivoCrlv.disabled=true;statusCrlv.textContent='Enviando arquivo...';
   try{
    const r=await upload(`/veiculos/${cur.id}/crlv`,f);
    if(r){cur.tem_crlv=true;statusCrlv.textContent=`CRLV enviado: ${f.name}`;toast('CRLV enviado')}
    else statusCrlv.textContent='O upload não está disponível neste modo.';
   }catch(_){statusCrlv.textContent=cur.tem_crlv?'Falha no envio. O CRLV anterior foi mantido.':'Não foi possível enviar o CRLV.'}
   finally{arquivoCrlv.disabled=false;arquivoCrlv.value=''}
  };
 }
 // tabela com todos os veículos do usuário
 const tb=$('#veiculos tbody');
 // uma linha por veículo, com ações alinhadas para selecionar, editar e excluir
 if(list.length){tb.innerHTML=list.map(v=>`<tr><td data-label="Veículo">${esc(vname(v))}</td><td data-label="Placa">${esc(v.placa)}</td><td data-label="Km atual">${num(v.km_atual)}</td><td data-label="Ações"><div class="vehicle-actions"><span class="vehicle-action-slot">${String(v.id)===vid()?'<span class="badge badge-teal vehicle-current">Selecionado</span>':`<button type="button" class="button secondary" data-sel="${v.id}">Selecionar</button>`}</span><button type="button" class="button secondary" data-ed="${v.id}">Editar</button><button type="button" class="button danger" data-del="${v.id}">Excluir</button></div></td></tr>`).join('')}
 // ações da tabela: selecionar, editar ou excluir um veículo
 tb.onclick=async e=>{
  const btn=e.target.closest('[data-sel],[data-ed],[data-del]');if(!btn)return;
  const s=btn.dataset.sel,d=btn.dataset.ed,id=btn.dataset.del;
  if(s){localStorage.setItem('veiculoId',s);location.reload();return}
  if(d){abrir(list.find(v=>String(v.id)===d));return}
  if(id){
   const v=list.find(item=>String(item.id)===id);if(!v)return;
   if(!confirm(`Excluir ${vname(v)} (${v.placa})? Todos os registros associados — manutenções, abastecimentos, pneus, quilometragem e sinistros — também serão excluídos. Esta ação não pode ser desfeita.`))return;
   try{
    await api(`/veiculos/${id}`,{method:'DELETE'});
    if(String(vid())===id){
     const proximo=list.find(item=>String(item.id)!==id);
     if(proximo)localStorage.setItem('veiculoId',proximo.id);
     else localStorage.removeItem('veiculoId');
    }
    location.reload();
   }catch(error){console.error('Falha ao excluir veículo',error)}
  }
 };
 // botão de adicionar veículo
 $('.card-head .button').onclick=adicionar;
 // ?novo=1 na URL abre o formulário sozinho (usado no primeiro acesso)
 if(/novo=1/.test(location.search))abrir();
});
