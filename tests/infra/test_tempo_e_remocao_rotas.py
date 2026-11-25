"""HU9 pelas rotas: remover jogador e tempo da vez, com SQLite real."""

import re
from datetime import datetime

import pytest

from app import create_app
from domain.jogador import Jogador
from domain.partida import MotivoRemocao, Partida
from infra.db.database import BancoDeDados
from infra.repositories.repositorio_partidas_sqlite import (
    RepositorioPartidasSQLite,
)
from tests.fakes import EmbaralhadorQueNaoEmbaralha, RelogioFixo, SorteadorFixo


@pytest.fixture
def relogio():
    return RelogioFixo()


@pytest.fixture
def app(tmp_path, relogio):
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "hu9.db"),
            "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
            "RELOGIO": relogio,
            "SORTEADOR": SorteadorFixo(),
        }
    )


def _cliente(app, apelido):
    cliente = app.test_client()
    cliente.post("/perfil", data={"apelido": apelido})
    return cliente


def _id_de(app, apelido):
    partida = app.extensions["duno"].obter_partida.executar(1)
    return next(
        p.jogador_id for p in partida.participantes if p.apelido == apelido
    )


def _texto(resposta):
    return resposta.get_data(as_text=True)


@pytest.fixture
def dono_e_bia(app):
    dono = _cliente(app, "dono")
    dono.post("/partidas", data={"nome": "Sala"})
    bia = _cliente(app, "bia_cartas")
    bia.post("/partidas/1/entrar")
    return dono, bia


def test_estado_novo_sobrevive_ao_banco(tmp_path):
    banco = BancoDeDados(str(tmp_path / "ida.db"))
    banco.criar_tabelas()
    repo = RepositorioPartidasSQLite(banco)
    partida = Partida(
        codigo="HU9AAA",
        nome="Sala",
        anfitriao_id=1,
        criada_em=datetime(2026, 11, 25, 15, 0),
    )
    partida.adicionar_jogador(Jogador("dono", id=1))
    partida.participantes[0].faltas_seguidas = 2
    partida.vez_desde = datetime(2026, 11, 25, 15, 1)
    partida.removidos = {7: MotivoRemocao.AUSENCIA}
    lida = repo.buscar_por_id(repo.salvar(partida).id)
    assert lida.participantes[0].faltas_seguidas == 2
    assert lida.vez_desde == datetime(2026, 11, 25, 15, 1)
    assert lida.removidos == {7: MotivoRemocao.AUSENCIA}


class TestRemoverNaSala:
    def test_so_o_anfitriao_ve_o_botao(self, dono_e_bia):
        dono, bia = dono_e_bia
        assert 'aria-label="Remover bia_cartas da sala"' in _texto(
            dono.get("/partidas/1")
        )
        assert "Remover" not in _texto(bia.get("/partidas/1"))

    def test_removida_ve_o_aviso_e_nao_volta(self, app, dono_e_bia):
        dono, bia = dono_e_bia
        dono.post(
            "/partidas/1/remover", data={"alvo": _id_de(app, "bia_cartas")}
        )
        html = _texto(bia.get("/partidas/1"))
        assert "Você não está mais nesta sala" in html
        assert "O anfitrião removeu você desta sala." in html
        html = _texto(bia.post("/partidas/1/entrar", follow_redirects=True))
        assert "Você foi removido desta sala e não pode voltar." in html

    def test_quem_nao_e_anfitriao_nao_remove(self, app, dono_e_bia):
        dono, bia = dono_e_bia
        resposta = bia.post(
            "/partidas/1/remover",
            data={"alvo": _id_de(app, "dono")},
            headers={"Referer": "/partidas/1"},
            follow_redirects=True,
        )
        assert "Só o anfitrião pode remover jogadores." in _texto(resposta)
        partida = app.extensions["duno"].obter_partida.executar(1)
        assert len(partida.participantes) == 2


class TestTempoDaVezNaMesa:
    def test_mesa_mostra_a_contagem_e_o_botao_de_remover(self, dono_e_bia):
        dono, bia = dono_e_bia
        dono.post("/partidas/1/iniciar")
        html = _texto(dono.get("/partidas/1"))
        assert 'data-tempo-vez="30"' in html
        assert "para você jogar" in html
        assert 'aria-label="Remover bia_cartas da partida"' in html
        html_bia = _texto(bia.get("/partidas/1"))
        assert "para dono jogar" in html_bia
        assert "Remover" not in html_bia

    def test_tempo_esgotado_passa_a_vez(self, app, dono_e_bia, relogio):
        dono, bia = dono_e_bia
        dono.post("/partidas/1/iniciar")
        relogio.avancar(segundos=31)
        html = _texto(bia.get("/partidas/1"))
        assert "dono não jogou em 30 s e perdeu a vez" in html
        assert 'data-minha-vez="sim"' in html

    def test_tres_vezes_sem_jogar_tira_da_partida(
        self, app, dono_e_bia, relogio
    ):
        dono, bia = dono_e_bia
        dono.post("/partidas/1/iniciar")  # o dono começa (sorteio fixo)
        for _ in range(3):
            dono.post("/partidas/1/comprar")
            relogio.avancar(segundos=30)
            dono.get("/partidas/1")  # a bia não jogou: perde a vez
        html = _texto(bia.get("/partidas/1"))
        assert "3 vezes seguidas sem jogar" in html
        html = _texto(dono.get("/partidas/1"))
        assert "não sobrou adversário no turno" in html
        assert re.search(r"<h1>Você venceu</h1>", html)
