/* Duno — atualização em tempo real da sala e da mesa.

   EN01: a tela abre um WebSocket com o servidor, que avisa a nova versão
   da partida assim que ela muda; se o canal não abrir ou cair, a tela
   consulta a versão a cada segundo. A cada 10 s a tela manda um sinal de
   presença.

   Na sala de espera, uma versão nova recarrega a página. Na mesa, a tela
   busca o HTML novo e troca só o conteúdo, e as jogadas também são
   enviadas sem recarregar. Assim o som do navegador, liberado no primeiro
   toque, continua ligado durante a partida inteira.

   Na mesa também ficam: seleção de várias cartas na ordem do toque (H25),
   toque duplo para descartar, escolha de cor do curinga, sons, animações,
   a contagem do 9 (H20) e a contagem da vez (HU9). Sem JavaScript, os
   formulários continuam funcionando com recarga normal. */
(function () {
  "use strict";

  var inicial = document.querySelector("[data-versao-url]");
  if (!inicial || !window.fetch) { return; }

  var ehMesa = inicial.getAttribute("data-tela") === "mesa";
  var urlVersao = inicial.getAttribute("data-versao-url");
  var urlCanal = inicial.getAttribute("data-ws-url");
  var versao = Number(inicial.getAttribute("data-versao"));
  var CONSULTA_MS = 1000;
  var SINAL_MS = 10000;
  var TOQUE_DUPLO_MS = 400;
  var parado = false;
  var consultando = false;

  function raiz() { return document.getElementById("raiz-tempo-real"); }

  function recarregar() {
    if (parado) { return; }
    parado = true;
    window.location.reload();
  }

  // ------------------------------------------------------------- som
  var som = { contexto: null, ligado: lerPreferenciaDeSom() };

  function lerPreferenciaDeSom() {
    try { return window.localStorage.getItem("duno:som") !== "nao"; }
    catch (erro) { return true; }
  }

  function gravarPreferenciaDeSom(ligado) {
    try { window.localStorage.setItem("duno:som", ligado ? "sim" : "nao"); }
    catch (erro) { /* navegação privada: vale só nesta página */ }
  }

  function contextoDeAudio() {
    if (!som.contexto) {
      var Contexto = window.AudioContext || window.webkitAudioContext;
      if (!Contexto) { return null; }
      som.contexto = new Contexto();
    }
    return som.contexto;
  }

  // Os navegadores só liberam o som depois de um toque ou tecla.
  function liberarSom() {
    var contexto = contextoDeAudio();
    if (contexto && contexto.state === "suspended") { contexto.resume(); }
  }
  document.addEventListener("pointerdown", liberarSom, { passive: true });
  document.addEventListener("keydown", liberarSom);

  function tom(frequencia, inicio, duracao, volume) {
    var contexto = som.contexto;
    if (!som.ligado || !contexto || contexto.state !== "running") { return; }
    var agora = contexto.currentTime + inicio;
    var oscilador = contexto.createOscillator();
    var ganho = contexto.createGain();
    oscilador.type = "sine";
    oscilador.frequency.value = frequencia;
    ganho.gain.setValueAtTime(0.0001, agora);
    ganho.gain.exponentialRampToValueAtTime(volume, agora + 0.01);
    ganho.gain.exponentialRampToValueAtTime(0.0001, agora + duracao);
    oscilador.connect(ganho);
    ganho.connect(contexto.destination);
    oscilador.start(agora);
    oscilador.stop(agora + duracao + 0.05);
  }

  var sons = {
    jogada: function () { tom(520, 0, 0.12, 0.15); },
    suaVez: function () { tom(660, 0, 0.12, 0.2); tom(880, 0.14, 0.2, 0.2); },
    nove: function () { tom(330, 0, 0.14, 0.25); tom(330, 0.2, 0.14, 0.25); },
    tique: function () { tom(1000, 0, 0.05, 0.08); },
    erro: function () { tom(196, 0, 0.22, 0.15); }
  };

  function mostrarBotaoDeSom() {
    var botao = document.querySelector("[data-som]");
    if (!botao) { return; }
    botao.setAttribute("aria-pressed", som.ligado ? "true" : "false");
    botao.querySelector("[data-som-ligado]").hidden = !som.ligado;
    botao.querySelector("[data-som-desligado]").hidden = som.ligado;
  }

  // -------------------------------------------- o que mudou na mesa
  function lerEstado(elemento) {
    return {
      topo: elemento.getAttribute("data-topo"),
      minhaVez: elemento.getAttribute("data-minha-vez") === "sim",
      janela: elemento.getAttribute("data-janela-id") || "",
      segundos: Number(elemento.getAttribute("data-segundos") || 5),
      tempoVez: lerNumero(elemento.getAttribute("data-tempo-vez")),
      tempoTotal: Number(elemento.getAttribute("data-tempo-total") || 30),
      erro: elemento.getAttribute("data-erro") === "sim"
    };
  }

  function lerNumero(texto) {
    return texto === null || texto === "" ? null : Number(texto);
  }

  function animar(seletor, classe) {
    var elemento = document.querySelector(seletor);
    if (!elemento) { return; }
    elemento.classList.remove(classe);
    void elemento.offsetWidth; // reinicia a animação
    elemento.classList.add(classe);
  }

  function reagir(antes, depois, foiMinhaJogada) {
    if (depois.topo !== antes.topo) {
      animar("[data-descarte] .descarte__topo", "anima-entrada");
      if (!foiMinhaJogada) { sons.jogada(); }
    }
    if (depois.minhaVez && !antes.minhaVez) {
      sons.suaVez();
      animar("[data-faixa]", "anima-pulso");
    }
    if (depois.janela && depois.janela !== antes.janela) { sons.nove(); }
    if (depois.erro) { sons.erro(); }
    acompanharJanela(depois);
    acompanharVez(depois);
  }

  // ------------------------------------------------- contagem do 9
  var contagem = { janela: "", fim: 0, mostrado: null, relogio: null };

  function acompanharJanela(estado) {
    if (!estado.janela) {
      contagem.janela = "";
      clearTimeout(contagem.relogio);
      return;
    }
    if (contagem.janela !== estado.janela) {
      contagem.janela = estado.janela;
      contagem.fim = Date.now() + estado.segundos * 1000;
      contagem.mostrado = null;
    }
    passarSegundo();
  }

  function passarSegundo() {
    clearTimeout(contagem.relogio);
    var numero = document.querySelector("[data-contagem]");
    if (!numero || !contagem.janela) { return; }
    var restante = Math.max(0, Math.ceil((contagem.fim - Date.now()) / 1000));
    if (restante !== contagem.mostrado) {
      contagem.mostrado = restante;
      numero.textContent = String(restante);
      if (restante > 0 && restante <= 3) { sons.tique(); }
    }
    if (restante === 0) {
      // O servidor fecha a janela ao mostrar a mesa (quem não bateu compra).
      contagem.relogio = setTimeout(atualizar, 400);
      return;
    }
    contagem.relogio = setTimeout(passarSegundo, 200);
  }

  // ---------------------------------------- contagem da vez (HU9)
  // Toda mesa nova traz quantos segundos faltam, contados pelo servidor;
  // a tela só conta para baixo a partir daí (não usa o relógio do
  // aparelho, que pode estar errado). No zero, pede a mesa de novo: o
  // servidor passa a vez de quem não jogou.
  var vez = { fim: 0, total: 30, minha: false, mostrado: null, relogio: null };

  function acompanharVez(estado) {
    clearTimeout(vez.relogio);
    if (estado.tempoVez === null) { return; }
    vez.fim = Date.now() + estado.tempoVez * 1000;
    vez.total = estado.tempoTotal || 30;
    vez.minha = estado.minhaVez;
    vez.mostrado = null;
    passarSegundoDaVez();
  }

  function passarSegundoDaVez() {
    clearTimeout(vez.relogio);
    var numero = document.querySelector("[data-tempo-numero]");
    if (!numero) { return; }
    var restanteMs = Math.max(0, vez.fim - Date.now());
    var restante = Math.ceil(restanteMs / 1000);
    var barra = document.querySelector("[data-tempo-barra]");
    if (barra) {
      barra.style.width = Math.min(100, 100 * restanteMs / (vez.total * 1000)) + "%";
    }
    if (restante !== vez.mostrado) {
      vez.mostrado = restante;
      numero.textContent = String(restante);
      var caixa = document.querySelector("[data-tempo-vez-caixa]");
      if (caixa) { caixa.classList.toggle("tempo-vez--urgente", restante <= 5); }
      if (vez.minha && restante > 0 && restante <= 5) { sons.tique(); }
    }
    if (restante === 0) {
      vez.relogio = setTimeout(atualizar, 700);
      return;
    }
    vez.relogio = setTimeout(passarSegundoDaVez, 200);
  }

  // ------------------------------------ trocar a mesa sem recarregar
  function trocarMesa(html, foiMinhaJogada) {
    var novoDocumento = new DOMParser().parseFromString(html, "text/html");
    var nova = novoDocumento.getElementById("raiz-tempo-real");
    var atual = raiz();
    if (!nova || !atual || nova.getAttribute("data-tela") !== "mesa") {
      return false;
    }
    var antes = lerEstado(atual);
    var depois = lerEstado(nova);
    var manter = selecao.slice();
    atual.replaceWith(document.importNode(nova, true));
    versao = Number(nova.getAttribute("data-versao"));
    // Uma atualização que chega enquanto o jogador escolhe cartas não deve
    // apagar a seleção: as cartas que continuam na mão seguem marcadas.
    selecao = manter.filter(function (id) {
      var caixa = caixaPorId(id);
      if (!caixa || caixa.disabled) { return false; }
      caixa.checked = true;
      return true;
    });
    mostrarOrdem();
    mostrarBotaoDeSom();
    reagir(antes, depois, foiMinhaJogada);
    return true;
  }

  // Uma busca por vez: se o aviso de versão chega enquanto a tela já busca
  // a mesa (por exemplo, logo depois da própria jogada), ele espera, e só
  // vira outra busca se a versão avisada for mais nova que a recebida.
  var buscando = 0;
  var versaoAvisada = versao;

  function buscar(url, opcoes, foiMinhaJogada) {
    opcoes.credentials = "same-origin";
    opcoes.cache = "no-store";
    buscando += 1;
    return fetch(url, opcoes)
      .then(function (resposta) {
        var destino = new URL(resposta.url, window.location.href);
        if (destino.pathname !== window.location.pathname) {
          parado = true;
          window.location.assign(resposta.url); // ex.: fim da partida, lobby
          return null;
        }
        return resposta.text().then(function (html) {
          if (!trocarMesa(html, foiMinhaJogada)) {
            parado = true;
            window.location.assign(resposta.url);
          }
        });
      })
      .then(function () { terminouBusca(); },
            function (erro) { terminouBusca(); throw erro; });
  }

  function terminouBusca() {
    buscando -= 1;
    if (buscando === 0 && versaoAvisada > versao) { atualizar(); }
  }

  function atualizar() {
    if (parado || buscando > 0) { return; }
    buscar(window.location.href, {}, false).catch(recarregar);
  }

  function comparar(dados) {
    if (!dados || typeof dados.versao !== "number") { return; }
    if (!ehMesa) {
      if (dados.versao !== versao) { recarregar(); }
      return;
    }
    if (dados.versao > versao) {
      versaoAvisada = Math.max(versaoAvisada, dados.versao);
      atualizar();
    }
  }

  // ------------------------------------- seleção de cartas (H25)
  var selecao = [];
  var ultimoToque = { id: null, quando: 0 };

  function caixasDaMao() {
    return Array.prototype.slice.call(
      document.querySelectorAll('[data-mao] input[name="carta_id"]')
    );
  }

  function caixaPorId(id) {
    return caixasDaMao().filter(function (c) { return c.value === id; })[0];
  }

  function mostrarOrdem() {
    caixasDaMao().forEach(function (caixa) {
      var posicao = selecao.indexOf(caixa.value);
      var rotulo = caixa.closest("label");
      if (posicao >= 0 && selecao.length > 1) {
        rotulo.setAttribute("data-ordem", String(posicao + 1));
      } else {
        rotulo.removeAttribute("data-ordem");
      }
    });
  }

  document.addEventListener("change", function (evento) {
    var caixa = evento.target;
    if (!caixa.matches || !caixa.matches('[data-mao] input[name="carta_id"]')) {
      return;
    }
    selecao = selecao.filter(function (id) { return id !== caixa.value; });
    if (caixa.checked) { selecao.push(caixa.value); }
    mostrarOrdem();
  });

  // Toque duplo numa carta: descarta (ou corta, fora da vez) só ela.
  document.addEventListener("click", function (evento) {
    var caixa = evento.target;
    if (!caixa.matches || !caixa.matches('[data-mao] input[name="carta_id"]')) {
      return;
    }
    var agora = Date.now();
    var duplo = ultimoToque.id === caixa.value &&
      agora - ultimoToque.quando < TOQUE_DUPLO_MS;
    ultimoToque = { id: caixa.value, quando: agora };
    if (!duplo) { return; }
    ultimoToque = { id: null, quando: 0 };
    caixasDaMao().forEach(function (outra) { outra.checked = outra === caixa; });
    selecao = [caixa.value];
    mostrarOrdem();
    var botao = document.querySelector("[data-descartar]:not([disabled])") ||
      document.querySelector("[data-cortar]");
    if (botao) { enviarCom(botao); }
  });

  function enviarCom(botao) {
    var formulario = botao.form;
    if (formulario.requestSubmit) { formulario.requestSubmit(botao); }
    else { botao.click(); }
  }

  // ------------------------------- enviar jogadas sem recarregar
  function prepararDescarte(formulario, botao) {
    var marcadas = selecao.filter(function (id) {
      var caixa = caixaPorId(id);
      return caixa && caixa.checked;
    });
    // A primeira carta precisa combinar com a mesa: se a escolhida primeiro
    // só acompanha, a primeira jogável vai para a frente.
    var primeiraJogavel = marcadas.filter(function (id) {
      return caixaPorId(id).getAttribute("data-jogavel") === "sim";
    })[0];
    if (primeiraJogavel && marcadas[0] !== primeiraJogavel) {
      marcadas.splice(marcadas.indexOf(primeiraJogavel), 1);
      marcadas.unshift(primeiraJogavel);
    }
    formulario.querySelector("[data-ordem]").value = marcadas.join(",");
    var temCuringa = marcadas.some(function (id) {
      return caixaPorId(id).getAttribute("data-curinga") === "sim";
    });
    var escolheuCor = botao && botao.name === "cor";
    if (temCuringa && !escolheuCor) {
      formulario.querySelector("[data-cor-inline]").hidden = false;
      return false;
    }
    return true;
  }

  document.addEventListener("submit", function (evento) {
    var formulario = evento.target;
    // HU9: remover alguém pede confirmação (vale na sala e na mesa).
    var pergunta = formulario.getAttribute("data-confirmar");
    if (pergunta && !window.confirm(pergunta)) {
      evento.preventDefault();
      return;
    }
    var mesa = raiz();
    if (!ehMesa || !mesa || !mesa.contains(formulario)) { return; }
    evento.preventDefault();
    var botao = evento.submitter || document.activeElement;
    if (botao && botao.form !== formulario) { botao = null; }
    var acao = (botao && botao.getAttribute("formaction")) ||
      formulario.getAttribute("action");
    var ehDescarte = formulario.hasAttribute("data-mao") &&
      !(botao && botao.getAttribute("formaction"));
    if (ehDescarte && !prepararDescarte(formulario, botao)) { return; }

    var dados = new FormData(formulario);
    if (botao && botao.name) { dados.append(botao.name, botao.value); }
    Array.prototype.forEach.call(
      formulario.querySelectorAll("button"),
      function (b) { b.disabled = true; }
    );
    buscar(acao, { method: "POST", body: dados }, true).catch(recarregar);
  });

  document.addEventListener("click", function (evento) {
    var alvo = evento.target.closest ? evento.target : null;
    if (!alvo) { return; }
    if (alvo.closest("[data-cor-cancelar]")) {
      document.querySelector("[data-cor-inline]").hidden = true;
    }
    if (alvo.closest("[data-som]")) {
      som.ligado = !som.ligado;
      gravarPreferenciaDeSom(som.ligado);
      liberarSom();
      mostrarBotaoDeSom();
      if (som.ligado) { sons.jogada(); }
    }
  });

  // --------------------------------------- canal e consulta (EN01)
  function consultar() {
    if (parado) { return; }
    fetch(urlVersao, { cache: "no-store", credentials: "same-origin" })
      .then(function (resposta) {
        if (resposta.status === 403 || resposta.status === 404) {
          recarregar();
          return null;
        }
        return resposta.ok ? resposta.json() : null;
      })
      .then(comparar)
      .catch(function () { /* rede instável: tenta no próximo ciclo */ })
      .then(function () {
        if (!parado) { setTimeout(consultar, CONSULTA_MS); }
      });
  }

  function usarConsulta() {
    if (consultando || parado) { return; }
    consultando = true;
    setTimeout(consultar, CONSULTA_MS);
  }

  function abrirCanal() {
    if (!urlCanal || !window.WebSocket) { usarConsulta(); return; }
    var canal;
    try {
      // O Flask gera o endereço absoluto (ws://servidor/...); usamos sempre
      // o host da página e WSS quando a página está em HTTPS.
      var endereco = new URL(urlCanal, window.location.href);
      endereco.protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      endereco.host = window.location.host;
      canal = new WebSocket(endereco.toString());
    } catch (erro) {
      usarConsulta();
      return;
    }
    var sinal = null;
    canal.onopen = function () {
      sinal = setInterval(function () { canal.send("sinal"); }, SINAL_MS);
    };
    canal.onmessage = function (evento) {
      try { comparar(JSON.parse(evento.data)); } catch (erro) { /* ignora */ }
    };
    canal.onclose = function () {
      if (sinal) { clearInterval(sinal); }
      usarConsulta();
    };
  }

  mostrarBotaoDeSom();
  if (ehMesa) {
    acompanharJanela(lerEstado(inicial));
    acompanharVez(lerEstado(inicial));
  }
  abrirCanal();
  // Marca que a tela está pronta (usado também pelos testes no navegador).
  document.documentElement.setAttribute("data-tempo-real", "pronto");
})();
