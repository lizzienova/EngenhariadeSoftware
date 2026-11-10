"""Testes de integração: repositórios SQLite e as rotas Flask.

Os casos de uso são testados isolados (tests/use_cases); aqui só
verificamos que a infraestrutura conversa bem com eles.
"""

import pytest

from app import create_app
from domain.jogador import Jogador
from domain.partida import Partida
from infra.db.database import BancoDeDados
from infra.repositories.repositorio_jogadores_sqlite import (
    RepositorioJogadoresSQLite,
)
from infra.repositories.repositorio_partidas_sqlite import (
    RepositorioPartidasSQLite,
)
from tests.fakes import EmbaralhadorQueNaoEmbaralha


@pytest.fixture
def banco(tmp_path):
    banco = BancoDeDados(str(tmp_path / "teste.db"))
    banco.criar_tabelas()
    return banco


class TestRepositoriosSQLite:
    def test_jogador_ida_e_volta(self, banco):
        repo = RepositorioJogadoresSQLite(banco)
        salvo = repo.salvar(Jogador("bia_cartas"))
        assert repo.buscar_por_apelido("BIA_CARTAS") == salvo
        assert repo.buscar_por_id(salvo.id) == salvo

    def test_partida_em_andamento_ida_e_volta(self, banco):
        jogadores = RepositorioJogadoresSQLite(banco)
        repo = RepositorioPartidasSQLite(banco)
        ana = jogadores.salvar(Jogador("ana"))
        bia = jogadores.salvar(Jogador("bia"))
        partida = Partida(codigo="K7Q2", nome="Sala", anfitriao_id=ana.id)
        partida.adicionar_jogador(ana)
        partida.adicionar_jogador(bia)
        partida.iniciar(ana.id, EmbaralhadorQueNaoEmbaralha())
        repo.salvar(partida)

        lida = repo.buscar_por_codigo("k7q2")
        assert lida == partida
        assert [p.id for p in repo.listar_do_jogador(bia.id)] == [partida.id]
        assert repo.listar_abertas() == []


class TestRotas:
    @pytest.fixture
    def cliente(self, tmp_path):
        app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(tmp_path / "app.db"),
                "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
            }
        )
        return app.test_client()

    def test_fluxo_completo_ate_a_mesa(self, cliente):
        resposta = cliente.post("/entrar", data={"apelido": "bia_cartas"})
        assert resposta.status_code == 302

        resposta = cliente.post(
            "/partidas",
            data={"nome": "Duno da turma", "max_jogadores": "4"},
            follow_redirects=True,
        )
        assert "Duno da turma" in resposta.get_data(as_text=True)

        cliente.post("/partidas/1/robos")
        resposta = cliente.post("/partidas/1/iniciar", follow_redirects=True)
        html = resposta.get_data(as_text=True)
        assert "Sua mão" in html
        assert "Jogar carta" in html

        historico = cliente.get("/historico")
        assert historico.status_code == 200

    def test_erro_de_negocio_vira_aviso(self, cliente):
        resposta = cliente.post(
            "/entrar", data={"apelido": "a"}, follow_redirects=True
        )
        assert "3 a 20 caracteres" in resposta.get_data(as_text=True)

    def test_pagina_protegida_exige_login(self, cliente):
        resposta = cliente.get("/partidas")
        assert resposta.status_code == 302
