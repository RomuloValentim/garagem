/* =====================================================================
   menu.js — controla o menu lateral
   - Celular/tablet (até 1000px): o menu vira uma "gaveta" que abre por cima da tela.
   - Computador: o menu fica fixo, mas dá pra recolher no botão ☰ (e eu lembro da escolha).
   ===================================================================== */
(() => {
  const side = document.querySelector('.sidebar');
  const barra = document.querySelector('.topbar');
  if (!side || !barra) return;   // página sem menu (ex.: telas de login): não faz nada

  const pequena = window.matchMedia('(max-width: 1000px)');   // true quando a tela é de celular/tablet
  const corpo = document.body;

  // o botão ☰ entra no começo da barra do topo
  side.id = 'menu-lateral';
  const botao = document.createElement('button');
  botao.type = 'button';
  botao.className = 'menu-btn';
  botao.setAttribute('aria-controls', 'menu-lateral');
  botao.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
  barra.prepend(botao);

  // fundo escuro que aparece atrás da gaveta (clicar nele fecha o menu)
  const fundo = document.createElement('div');
  fundo.className = 'menu-fundo';
  document.body.append(fundo);

  // o menu está visível agora? (a regra muda se a tela for pequena ou grande)
  const visivel = () => pequena.matches ? corpo.classList.contains('menu-aberto') : !corpo.classList.contains('menu-recolhido');

  // mantém os atributos de acessibilidade do botão em dia
  function atualizar() {
    botao.setAttribute('aria-expanded', String(visivel()));
    botao.setAttribute('aria-label', visivel() ? 'Fechar menu' : 'Abrir menu');
  }

  function alternar() {
    if (pequena.matches) {
      corpo.classList.toggle('menu-aberto');
      if (visivel()) side.querySelector('a')?.focus();   // joga o foco pro menu (bom pra teclado)
    } else {
      corpo.classList.toggle('menu-recolhido');
      // lembra a escolha pra próxima vez que a pessoa abrir o sistema
      try { localStorage.setItem('menu', corpo.classList.contains('menu-recolhido') ? 'recolhido' : 'aberto'); } catch (_) { }
    }
    atualizar();
  }

  function fecharGaveta() { corpo.classList.remove('menu-aberto'); atualizar(); }

  botao.onclick = alternar;
  fundo.onclick = fecharGaveta;
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && pequena.matches) { fecharGaveta(); botao.focus(); } });

  // se a pessoa girar o celular ou redimensionar a janela, fecho a gaveta pra não ficar travado
  pequena.addEventListener('change', fecharGaveta);

  // no computador, começa recolhido se foi assim que a pessoa deixou da última vez
  try { if (localStorage.getItem('menu') === 'recolhido') corpo.classList.add('menu-recolhido'); } catch (_) { }
  atualizar();
})();
