// tela do perfil do motorista
boot(async()=>{
 // K = nomes dos campos na ordem em que aparecem na tela
 const K=['nome','email','cpf','cnh','telefone','endereco'],ins=$$('.form-grid input');
 // dou o atributo name pra cada campo
 ins.forEach((i,n)=>i.name=K[n]);
 // preenche o formulário com os dados do usuário
 const r=await api('/perfil');const pf=r?.perfil||r;if(pf)K.forEach((k,n)=>ins[n].value=pf[k]??'');
 // monta o corpo, valida e manda um PUT /perfil
 const salvar=async e=>{e?.preventDefault();const b={};
  // o e-mail nunca é enviado (não dá pra trocar por aqui)
  K.filter(k=>k!=='email').forEach(k=>b[k]=$(`[name=${k}]`).value.trim()); // e-mail nunca é enviado; CNH é opcional
  // nome é obrigatório
  if(!b.nome)return toast('Informe o nome completo',1);
  // CPF opcional, mas se vier precisa ter o formato certo
  if(b.cpf&&!/^\d{3}\.?\d{3}\.?\d{3}-?\d{2}$/.test(b.cpf))return toast('CPF inválido',1);
  // salva e avisa
  if(await api('/perfil',{method:'PUT',body:b}))toast('Perfil salvo')};
 // Enter no formulário e clique no botão fazem a mesma coisa
 $('.form-grid').onsubmit=salvar;$('.form-actions .button').onclick=salvar});
