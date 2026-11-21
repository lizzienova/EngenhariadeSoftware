"""EN01, passo 6b: canal WebSocket por sala.

Os testes de ``NotificadorWebSocket`` usam conexões falsas. Os de ponta a
ponta sobem um servidor de verdade numa thread e conectam clientes
WebSocket reais, porque o cliente de testes do Flask não fala WebSocket.
"""

import json
import re
import time
from threading import Thread

import pytest
from simple_websocket import Client, ConnectionError
from werkzeug.serving import make_server

from app import create_app
from infra.notificador_websocket import NotificadorWebSocket
from tests.fakes import EmbaralhadorQueNaoEmbaralha

LIMITE_DOD = 0.5  # segundos: "uma jogada aparece para todos em até 500 ms"


class ConexaoFalsa:
    def __init__(self, quebrada=False):
        self.enviadas = []
        self.quebrada = quebrada

    def send(self, dados):
        if self.quebrada:
            raise OSError("conexão fechada")
        self.enviadas.append(json.loads(dados))


class TestNotificadorWebSocket:
    def test_avisa_so_os_canais_da_sala(self):
        notificador = NotificadorWebSocket()
        na_sala_a = ConexaoFalsa()
        na_sala_b = ConexaoFalsa()
        notificador.registrar("SALAAA", na_sala_a)
        notificador.registrar("SALABB", na_sala_b)

        notificador.notificar("SALAAA", 7)

        assert na_sala_a.enviadas == [{"versao": 7}]
        assert na_sala_b.enviadas == []

    def test_canal_quebrado_e_removido_sem_afetar_os_outros(self):
        notificador = NotificadorWebSocket()
        boa = ConexaoFalsa()
        notificador.registrar("SALAAA", boa)
        notificador.registrar("SALAAA", ConexaoFalsa(quebrada=True))

        notificador.notificar("SALAAA", 3)

        assert boa.enviadas == [{"versao": 3}]
        assert notificador.conexoes("SALAAA") == 1

    def test_remover_o_ultimo_canal_limpa_a_sala(self):
        notificador = NotificadorWebSocket()
        canal = notificador.registrar("SALAAA", ConexaoFalsa())
        notificador.remover("SALAAA", canal)
        notificador.remover("SALAAA", canal)  # remover de novo não quebra
        assert notificador.conexoes("SALAAA") == 0
        notificador.notificar("SALAAA", 1)  # sala sem canais: nada a fazer


class TestVerificacaoAntesDaConexao:
    """O acesso é verificado antes de aceitar a conexão (handshake)."""

    CABECALHOS = {"Upgrade": "websocket", "Connection": "Upgrade"}

    @pytest.fixture
    def app(self, tmp_path):
        return create_app(
            {"TESTING": True, "DATABASE": str(tmp_path / "ws.db")}
        )

    def _sala_do_dono(self, app):
        dono = app.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        return dono

    def test_sem_login(self, app):
        resposta = app.test_client().get(
            "/partidas/1/ws", headers=self.CABECALHOS
        )
        assert resposta.status_code == 401

    def test_quem_nao_esta_na_sala(self, app):
        self._sala_do_dono(app)
        intruso = app.test_client()
        intruso.post("/perfil", data={"apelido": "intruso"})
        resposta = intruso.get("/partidas/1/ws", headers=self.CABECALHOS)
        assert resposta.status_code == 403
        resposta = intruso.get("/partidas/9/ws", headers=self.CABECALHOS)
        assert resposta.status_code == 404

    def test_sem_criptografia_quando_wss_e_exigido(self, app):
        app.config["EXIGIR_WSS"] = True
        dono = self._sala_do_dono(app)
        resposta = dono.get("/partidas/1/ws", headers=self.CABECALHOS)
        assert resposta.status_code == 403
        assert "WSS" in resposta.get_data(as_text=True)

    def test_telas_anunciam_o_canal(self, app):
        dono = self._sala_do_dono(app)
        html = dono.get("/partidas/1").get_data(as_text=True)
        assert re.search(r'data-ws-url="[^"]*/partidas/1/ws"', html)


# ----------------------------------------------------------------------
# Ponta a ponta, com servidor e clientes WebSocket reais
# ----------------------------------------------------------------------
@pytest.fixture
def servidor(tmp_path):
    servidores = []

    def iniciar(**config):
        app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(tmp_path / f"vivo{len(servidores)}.db"),
                "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
                **config,
            }
        )
        http = make_server("127.0.0.1", 0, app, threaded=True)
        Thread(target=http.serve_forever, daemon=True).start()
        servidores.append(http)
        return app, f"ws://127.0.0.1:{http.server_port}"

    yield iniciar
    for http in servidores:
        http.shutdown()


def _entrar(app, apelido):
    """Cria um perfil e devolve (cliente HTTP, cabeçalho com o cookie)."""
    cliente = app.test_client()
    cliente.post("/perfil", data={"apelido": apelido})
    cookie = cliente.get_cookie("session").value
    return cliente, {"Cookie": f"session={cookie}"}


def _versao(canal, limite=2.0):
    mensagem = canal.receive(timeout=limite)
    return None if mensagem is None else json.loads(mensagem)["versao"]


def _esvaziar(canal):
    """Lê o que já chegou e devolve a maior versão vista.

    O canal pode repetir a versão atual (por exemplo, quando o sinal de
    presença é gravado); a tela só reage quando a versão muda.
    """
    maior = _versao(canal)
    while True:
        outra = _versao(canal, limite=0.3)
        if outra is None:
            return maior
        maior = max(maior, outra)


def _esperar_versao_maior(canal, atual, limite=2.0):
    fim = time.perf_counter() + limite
    while time.perf_counter() < fim:
        versao = _versao(canal, limite=fim - time.perf_counter())
        if versao is not None and versao > atual:
            return versao
    return None


class TestCanalDeVerdade:
    def test_mudanca_chega_aos_outros_da_sala_em_ate_500_ms(self, servidor):
        app, base = servidor()
        dono, cookie_dono = _entrar(app, "dono")
        dono.post("/partidas", data={"nome": "Sala"})
        canal = Client.connect(f"{base}/partidas/1/ws", headers=cookie_dono)
        try:
            inicial = _esvaziar(canal)
            convidada, _ = _entrar(app, "bia")

            inicio = time.perf_counter()
            convidada.post("/partidas/1/entrar")
            nova = _esperar_versao_maior(canal, inicial)
            decorrido = time.perf_counter() - inicio

            assert nova is not None
            assert decorrido < LIMITE_DOD
        finally:
            canal.close()

    def test_sala_b_nao_recebe_eventos_da_sala_a(self, servidor):
        app, base = servidor()
        dono_a, _ = _entrar(app, "dono_a")
        dono_a.post("/partidas", data={"nome": "A"})
        dono_b, cookie_b = _entrar(app, "dono_b")
        dono_b.post("/partidas", data={"nome": "B"})
        canal_b = Client.connect(f"{base}/partidas/2/ws", headers=cookie_b)
        try:
            _esvaziar(canal_b)  # versão inicial da sala B
            convidada, _ = _entrar(app, "bia")
            convidada.post("/partidas/1/entrar")
            assert _versao(canal_b, limite=0.5) is None
        finally:
            canal_b.close()

    def test_sinal_de_presenca_responde_com_a_versao(self, servidor):
        app, base = servidor()
        dono, cookie = _entrar(app, "dono")
        dono.post("/partidas", data={"nome": "Sala"})
        canal = Client.connect(f"{base}/partidas/1/ws", headers=cookie)
        try:
            inicial = _esvaziar(canal)
            canal.send("sinal")
            assert _versao(canal) == inicial
        finally:
            canal.close()

    def test_wss_exigido_recusa_ws_e_aceita_atras_do_proxy_com_tls(
        self, servidor
    ):
        app, base = servidor(EXIGIR_WSS=True, PROXY_REVERSO=True)
        dono, cookie = _entrar(app, "dono")
        dono.post("/partidas", data={"nome": "Sala"})

        with pytest.raises(ConnectionError):
            Client.connect(f"{base}/partidas/1/ws", headers=cookie)

        via_tls = {**cookie, "X-Forwarded-Proto": "https"}
        canal = Client.connect(f"{base}/partidas/1/ws", headers=via_tls)
        try:
            assert isinstance(_versao(canal), int)
        finally:
            canal.close()
