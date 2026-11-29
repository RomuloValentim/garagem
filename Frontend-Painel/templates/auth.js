/* Telas de acesso: liga os formulários à API. CONECTAR=false = apenas prévia (nada é enviado). */
// configuração vinda do js/config.js (endereço da API e se está conectada)
const CFG=window.GARAGEM_CFG||{API:'http://127.0.0.1:5000',CONECTAR:true};
// mostra a mensagem verde (sucesso) ou vermelha (erro) dentro do cartão
const msg=(el,t,ok)=>{if(!el)return;el.hidden=false;el.className='notice '+(ok?'notice-success':'notice-error');el.textContent=t};
// faz a requisição pra API. Com CONECTAR=false só mostra um aviso de prévia
async function chamar(path,{method='POST',body}={}){
 if(!CFG.CONECTAR)return {prev:true,msg:'Prévia: API desligada (CFG.CONECTAR = false em js/config.js)'};
 let r;try{r=await fetch(CFG.API+path,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined})}
 catch(_){throw new Error('Sem conexão com o servidor')}
 const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'Erro inesperado');return j}
// liga um formulário a uma ação: trava o botão, envia, mostra a resposta e destrava
function ligar(form,fn){
 const aviso=form.querySelector('[data-message]')||form.parentElement.querySelector('[data-message]'),b=form.querySelector('button[type=submit]');
 form.addEventListener('submit',async e=>{e.preventDefault();if(aviso)aviso.hidden=true;b.disabled=true;
  try{const d=Object.fromEntries(new FormData(form));const j=await fn(d);msg(aviso,j.msg||'Pronto!',true)}
  catch(err){msg(aviso,err.message,false)}finally{b.disabled=false}})}
// quando a página carregar, descubro qual é o formulário pelo atributo action dele
document.addEventListener('DOMContentLoaded',()=>{
 // percorre os formulários da página
 document.querySelectorAll('form[action]').forEach(f=>{const a=f.getAttribute('action');
  // login: guarda o token e o usuário e vai pro painel
  if(a==='/auth/login')ligar(f,async d=>{const j=await chamar('/auth/login',{body:d});
   if(j.token){localStorage.setItem('token',j.token);localStorage.setItem('usuario',JSON.stringify(j.usuario||{}));location.href='../../html/visao-geral.html'}return j});
  // cadastro: cria a conta e limpa o formulário
  if(a==='/cadastro')ligar(f,async d=>{const j=await chamar('/auth/cadastro',{body:d});if(!j.prev)f.reset();return j});
  // pede o código de recuperação por e-mail
  if(a==='/auth/esqueci-senha')ligar(f,d=>chamar('/auth/esqueci-senha',{body:d}));
  // troca a senha usando o código que chegou por e-mail
  if(a==='/auth/resetar-senha')ligar(f,d=>chamar('/auth/resetar-senha/'+encodeURIComponent(d.token.trim()),{body:{nova_senha:d.nova_senha}}))});
 // página de confirmar e-mail: lê o ?token= da URL e confirma sozinha
 const st=document.querySelector('.status-loading');
 if(st){const t=new URLSearchParams(location.search).get('token'),h=document.querySelector('h1');
  if(!t){st.textContent='Abra o link enviado ao seu e-mail para confirmar a conta.';return}
  chamar('/auth/confirmar-email/'+encodeURIComponent(t),{method:'GET'}).then(j=>{h.textContent='E-mail confirmado';st.className='status-ok';st.textContent=j.msg||'Tudo certo!'})
  .catch(e=>{h.textContent='Não foi possível confirmar';st.className='status-err';st.textContent=e.message})}
});
