// tela de relatórios: gastos por período
boot(async()=>{
 // os dois campos de data (de / até)
 const [a,b]=$$('.filters-row input');
 // período inicial: do dia 1 do mês até hoje
 if(CFG.CONECTAR){const d=new Date();a.value=iso(new Date(d.getFullYear(),d.getMonth(),1));b.value=iso(d)}
 // busca o relatório e atualiza os cards e o gráfico
 const run=async()=>{
  // confere se as datas existem e se a inicial não é maior que a final
  if(!a.value||!b.value||a.value>b.value)return toast('Período inválido',1);
  // GET /veiculos/<id>/relatorio?de=&ate=
  const r=await api(`/veiculos/${vid()}/relatorio?de=${a.value}&ate=${b.value}`);if(!r)return;
  // preenche os cards de números
  $('.stat',card('Total')).textContent=brl(r.total_periodo);
  $('.stat',card('Manutenções')).textContent=r.quantidade_manutencoes;
  $('.stat',card('Custo por km')).textContent=r.custo_por_km==null?'—':brl(r.custo_por_km);
  // a altura de cada barra é proporcional ao maior valor do período
  const g=r.grafico_por_mes||[],max=Math.max(...g.map(x=>x.valor),1);
  $('.chart').innerHTML=g.map(x=>`<div class="chart-col"><span class="chart-value">R$ ${num(x.valor)}</span><div class="chart-bar" style="height:${Math.round(x.valor/max*100)}%"></div><span>${esc(x.mes)}</span></div>`).join('')};
 // pequena espera (300ms) pra não chamar a API a cada tecla/clique nas datas
 let t;[a,b].forEach(i=>i.onchange=()=>{clearTimeout(t);t=setTimeout(run,300)});
 // roda uma vez ao abrir a tela
 run()});
