"""F06 pelas rotas: cortar, bater na mesa e a trava por sala (EN04)."""

from datetime import datetime
from threading import Barrier, Thread

import pytest

from app import create_app
from app.travas import TravasPorSala
from domain.carta import Cor
from domain.regras import RegrasDaCasa
from infra.db.database import BancoDeDados
from infra.repositories.repositorio_partidas_sqlite import (
    RepositorioPartidasSQLite,
)
from tests.fabricas import curinga, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha, RelogioFixo

INICIO = datetime(2026, 11, 21, 10, 0)
JOGADORES = 4


@pytest.fixture
def app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "reacao.db"),
            "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
            "RELOGIO": RelogioFixo(INICIO),
        }
    )


@pytest.fixture
def clientes(app):
    """Um cliente logado por jogador (ids 1 a 4)."""
    lista = []
    for numero in range(1, JOGADORES + 1):
        cliente = app.test_client()
        cliente.post("/perfil", data={"apelido": f"jogador{numero}"})
        lista.append(cliente)
    return lista


def _salvar_mesa(app, janela_aberta, maos=None, topo=None, vez=0):
    maos = maos or [
        [num(Cor.VERDE, n), num(Cor.AMARELO, n)]
        for n in range(1, JOGADORES + 1)
    ]
    partida = partida_em_andamento(maos, topo or num(Cor.AZUL, 9), vez=vez)
    partida.regras = RegrasDaCasa()
    partida.criada_em = INICIO
    partida.janela_nove_aberta = janela_aberta
    partida.janela_nove_aberta_em = INICIO if janela_aberta else None
    repo = RepositorioPartidasSQLite(BancoDeDados(app.config["DATABASE"]))
    return repo.salvar(partida)


def _partida(app):
    return app.extensions["duno"].obter_partida.executar(1)


class TestTravasPorSala:
    def test_mesma_sala_mesma_trava_e_salas_diferentes_travas_diferentes(
        self,
    ):
        travas = TravasPorSala()
        assert travas.da_sala(1) is travas.da_sala(1)
        assert travas.da_sala(1) is not travas.da_sala(2)


class TestRotas:
    def test_bater_na_mesa(self, app, clientes):
        _salvar_mesa(app, janela_aberta=True)
        html = clientes[1].get("/partidas/1").get_data(as_text=True)
        assert "Bater na mesa" in html
        assert 'data-segundos="5"' in html
        assert "data-contagem" in html

        clientes[1].post("/partidas/1/bater")
        assert _partida(app).bateram == [2]

    def test_cortar(self, app, clientes):
        identica = num(Cor.AZUL, 5)
        maos = [
            [num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
            [identica, num(Cor.VERDE, 3)],
            [num(Cor.VERDE, 4), num(Cor.VERDE, 6)],
            [num(Cor.VERDE, 7), num(Cor.VERDE, 8)],
        ]
        _salvar_mesa(
            app, janela_aberta=False, maos=maos, topo=num(Cor.AZUL, 5)
        )
        html = clientes[1].get("/partidas/1").get_data(as_text=True)
        assert ">Cortar</button>" in html

        clientes[1].post("/partidas/1/cortar", data={"carta_id": identica.id})
        partida = _partida(app)
        assert partida.topo == identica
        assert partida.vez == 2

    def test_cortar_sem_carta_avisa(self, app, clientes):
        _salvar_mesa(app, janela_aberta=False, topo=num(Cor.AZUL, 5))
        html = clientes[1].post(
            "/partidas/1/cortar", follow_redirects=True
        ).get_data(as_text=True)
        assert "Selecione a carta idêntica" in html


class TestEN04QuemChegaPrimeiro:
    def test_batidas_simultaneas_nao_se_perdem(self, app, clientes):
        """Os 4 jogadores batem ao mesmo tempo. Sem a trava por sala, as
        gravações se sobrescreveriam e batidas sumiriam."""
        _salvar_mesa(app, janela_aberta=True)
        largada = Barrier(JOGADORES)

        def bater(cliente):
            largada.wait()
            cliente.post("/partidas/1/bater")

        threads = [Thread(target=bater, args=(c,)) for c in clientes]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)

        partida = _partida(app)
        textos = [lance.texto for lance in partida.lances]
        assert sum("bateu na mesa" in t for t in textos) == JOGADORES
        assert sum("bateu por último" in t for t in textos) == 1
        assert not partida.janela_nove_aberta
        assert sorted(len(p.mao) for p in partida.participantes) == [
            2,
            2,
            2,
            3,
        ]


class TestDescarteEDenunciaPelasRotas:
    def test_descartar_varias_na_ordem_escolhida(self, app, clientes):
        azul, verde = num(Cor.AZUL, 9), num(Cor.VERDE, 9)
        maos = [
            [azul, verde, num(Cor.AMARELO, 1)],
            [num(Cor.VERDE, 2), num(Cor.VERDE, 3)],
            [num(Cor.VERDE, 4), num(Cor.VERDE, 6)],
            [num(Cor.VERDE, 7), num(Cor.VERDE, 8)],
        ]
        _salvar_mesa(
            app, janela_aberta=False, maos=maos, topo=num(Cor.AZUL, 5)
        )
        clientes[0].post(
            "/partidas/1/descartar",
            data={"ordem": f"{azul.id},{verde.id}"},
        )
        partida = _partida(app)
        assert partida.descarte[-2:] == [azul, verde]
        assert partida.cor_atual is Cor.VERDE

    def test_descartar_curinga_sem_cor_pede_a_cor(self, app, clientes):
        coringa = curinga()
        maos = [
            [coringa, num(Cor.AMARELO, 1)],
            [num(Cor.VERDE, 2), num(Cor.VERDE, 3)],
            [num(Cor.VERDE, 4), num(Cor.VERDE, 6)],
            [num(Cor.VERDE, 7), num(Cor.VERDE, 8)],
        ]
        _salvar_mesa(
            app, janela_aberta=False, maos=maos, topo=num(Cor.AZUL, 5)
        )
        resposta = clientes[0].post(
            "/partidas/1/descartar",
            data={"carta_id": coringa.id},
            follow_redirects=True,
        )
        assert resposta.request.path == "/partidas/1/escolher-cor"
        html = resposta.get_data(as_text=True)
        assert f'name="ordem" value="{coringa.id}"' in html

        clientes[0].post(
            "/partidas/1/descartar",
            data={"ordem": str(coringa.id), "cor": "verde"},
        )
        assert _partida(app).cor_atual is Cor.VERDE

    def test_denunciar_quem_nao_avisou_duno(self, app, clientes):
        maos = [
            [num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
            [num(Cor.VERDE, 3)],
            [num(Cor.VERDE, 4), num(Cor.VERDE, 6)],
            [num(Cor.VERDE, 7), num(Cor.VERDE, 8)],
        ]
        _salvar_mesa(
            app, janela_aberta=False, maos=maos, topo=num(Cor.AZUL, 5)
        )
        html = clientes[0].get("/partidas/1").get_data(as_text=True)
        assert ">Denunciar</button>" in html
        assert 'name="alvo" value="2"' in html

        clientes[0].post("/partidas/1/denunciar", data={"alvo": 2})
        assert len(_partida(app).participante(2).mao) == 3

    def test_quem_deve_duno_ve_o_aviso(self, app, clientes):
        maos = [
            [num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
            [num(Cor.VERDE, 3)],
            [num(Cor.VERDE, 4), num(Cor.VERDE, 6)],
            [num(Cor.VERDE, 7), num(Cor.VERDE, 8)],
        ]
        _salvar_mesa(
            app, janela_aberta=False, maos=maos, topo=num(Cor.AZUL, 5)
        )
        html = clientes[1].get("/partidas/1").get_data(as_text=True)
        assert "antes que alguém denuncie" in html
