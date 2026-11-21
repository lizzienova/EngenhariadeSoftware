/* EN01: mantém a sala e a mesa atualizadas.

   Passo 6b: abre um WebSocket com o servidor, que avisa a nova versão da
   partida assim que ela muda; a tela recarrega só quando a versão muda.
   A cada 10 s a tela manda um sinal de presença pelo mesmo canal.

   Passo 6a (alternativa): se o WebSocket não abrir ou cair, a tela volta
   a consultar a versão a cada segundo, o que também serve de sinal. */
(function () {
  var alvo = document.querySelector("[data-versao-url]");
  if (!alvo || !window.fetch) { return; }
  var urlVersao = alvo.getAttribute("data-versao-url");
  var urlCanal = alvo.getAttribute("data-ws-url");
  var versao = Number(alvo.getAttribute("data-versao"));
  var CONSULTA_MS = 1000;
  var SINAL_MS = 10000;
  var parado = false;
  var consultando = false;

  function recarregar() {
    if (parado) { return; }
    parado = true;
    window.location.reload();
  }

  function comparar(dados) {
    if (dados && typeof dados.versao === "number" && dados.versao !== versao) {
      recarregar();
    }
  }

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
      .then(function () { if (!parado) { setTimeout(consultar, CONSULTA_MS); } });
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

  abrirCanal();

  // H20: quando sai um 9, a tela recarrega ao fim do tempo para bater, e o
  // servidor fecha a janela (quem não bateu compra uma carta).
  var janela = document.querySelector("[data-janela-segundos]");
  if (janela) {
    var segundos = Number(janela.getAttribute("data-janela-segundos"));
    setTimeout(recarregar, (segundos + 0.5) * 1000);
  }
})();
