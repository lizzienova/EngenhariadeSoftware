/* EN01, passo 6a: a tela consulta a versão da partida a cada segundo e
   recarrega quando ela muda. A consulta também avisa o servidor de que o
   jogador continua com a tela aberta (sinal de presença). */
(function () {
  var alvo = document.querySelector("[data-versao-url]");
  if (!alvo || !window.fetch) { return; }
  var url = alvo.getAttribute("data-versao-url");
  var versao = Number(alvo.getAttribute("data-versao"));
  var INTERVALO_MS = 1000;
  var parado = false;

  function consultar() {
    if (parado) { return; }
    fetch(url, { cache: "no-store", credentials: "same-origin" })
      .then(function (resposta) {
        if (resposta.status === 403 || resposta.status === 404) {
          parado = true;
          window.location.reload();
          return null;
        }
        return resposta.ok ? resposta.json() : null;
      })
      .then(function (dados) {
        if (dados && dados.versao !== versao) {
          parado = true;
          window.location.reload();
        }
      })
      .catch(function () { /* rede instável: tenta de novo no próximo ciclo */ })
      .then(function () { if (!parado) { setTimeout(consultar, INTERVALO_MS); } });
  }
  setTimeout(consultar, INTERVALO_MS);
})();
