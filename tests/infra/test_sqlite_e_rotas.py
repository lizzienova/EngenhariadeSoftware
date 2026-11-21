"""Testes de integração: repositórios SQLite e as rotas Flask.

Os casos de uso são testados isolados (tests/use_cases); aqui só
verificamos que a infraestrutura conversa bem com eles.
"""

import re
import sqlite3
from datetime import datetime

import pytest

from app import create_app
from domain.jogador import Jogador
from domain.partida import Partida
from domain.regras import RegrasDaCasa
from infra.db.database import BancoDeDados
from infra.repositories.repositorio_jogadores_sqlite import (
    RepositorioJogadoresSQLite,
)
from infra.repositories.repositorio_partidas_sqlite import (
    RepositorioPartidasSQLite,
)
from infra.servicos import (
    ALFABETO_CODIGO,
    GeradorCodigoAleatorio,
    RelogioDoSistema,
)
from tests.fakes import (
    EmbaralhadorQueNaoEmbaralha,
    RelogioFixo,
    SorteadorFixo,
)


@pytest.fixture
def banco(tmp_path):
    banco = BancoDeDados(str(tmp_path / "teste.db"))
    banco.criar_tabelas()
    return banco


class TestRepositoriosSQLite:
    def test_jogador_ida_e_volta(self, banco):
        repo = RepositorioJogadoresSQLite(banco)
        salvo = repo.salvar(Jogador("bia_cartas", avatar=3))
        assert repo.buscar_por_id(salvo.id) == salvo

    def test_regras_e_compra_acumulada_sobrevivem_ao_banco(self, banco):
        jogadores = RepositorioJogadoresSQLite(banco)
        repo = RepositorioPartidasSQLite(banco)
        ana = jogadores.salvar(Jogador("ana"))
        partida = Partida(
            codigo="CASA22",
            nome="Sala",
            anfitriao_id=ana.id,
            criada_em=datetime(2026, 11, 21, 10, 0),
            regras=RegrasDaCasa(),
        )
        partida.compra_acumulada = 6
        partida.quem_passou_compra = 1
        lida = repo.buscar_por_id(repo.salvar(partida).id)
        assert isinstance(lida.regras, RegrasDaCasa)
        assert lida.compra_acumulada == 6
        assert lida.quem_passou_compra == 1

    def test_apelido_repetido_vira_outro_jogador(self, banco):
        repo = RepositorioJogadoresSQLite(banco)
        primeira = repo.salvar(Jogador("bia"))
        segunda = repo.salvar(Jogador("BIA"))
        assert primeira.id != segunda.id

    def test_busca_de_robo_ignora_pessoas(self, banco):
        repo = RepositorioJogadoresSQLite(banco)
        assert repo.buscar_robo_por_apelido("robo_1") is None
        robo = repo.salvar(Jogador("robo_1", robo=True))
        assert repo.buscar_robo_por_apelido("ROBO_1") == robo

    def test_migra_banco_anterior_a_h01(self, tmp_path):
        caminho = str(tmp_path / "antigo.db")
        with sqlite3.connect(caminho) as conexao:
            conexao.executescript(
                """
                CREATE TABLE jogadores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    apelido TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    robo INTEGER NOT NULL DEFAULT 0
                );
                INSERT INTO jogadores (id, apelido) VALUES
                    (7, 'bia'), (8, 'apelido_de_vinte_chr');
                """
            )
        conexao.close()
        banco = BancoDeDados(caminho)
        banco.criar_tabelas()
        banco.criar_tabelas()  # idempotente

        repo = RepositorioJogadoresSQLite(banco)
        assert repo.buscar_por_id(7) == Jogador("bia", id=7)
        assert repo.buscar_por_id(8).apelido == "apelido_de_vint"
        assert repo.salvar(Jogador("bia")).id != 7

    def test_partida_em_andamento_ida_e_volta(self, banco):
        jogadores = RepositorioJogadoresSQLite(banco)
        repo = RepositorioPartidasSQLite(banco)
        ana = jogadores.salvar(Jogador("ana"))
        bia = jogadores.salvar(Jogador("bia"))
        partida = Partida(
            codigo="K7Q2MX",
            nome="Sala",
            anfitriao_id=ana.id,
            criada_em=datetime(2026, 11, 21, 10, 0),
        )
        partida.adicionar_jogador(ana)
        partida.adicionar_jogador(bia)
        partida.iniciar(ana.id, EmbaralhadorQueNaoEmbaralha())
        repo.salvar(partida)

        lida = repo.buscar_por_codigo("k7q2mx")
        assert lida == partida
        assert [p.id for p in repo.listar_do_jogador(bia.id)] == [partida.id]
        assert repo.listar_abertas() == []
        assert repo.listar_aguardando() == []


class TestServicos:
    def test_codigo_tem_6_caracteres_sem_ambiguos(self):
        gerador = GeradorCodigoAleatorio()
        for _ in range(200):
            codigo = gerador.gerar()
            assert re.fullmatch(r"[A-Z2-9]{6}", codigo)
            assert not set(codigo) & set("0O1I")
        assert not set(ALFABETO_CODIGO) & set("0O1I")

    def test_relogio_do_sistema_sem_microssegundos(self):
        assert RelogioDoSistema().agora().microsecond == 0


class TestRotas:
    @pytest.fixture
    def relogio(self):
        return RelogioFixo()

    @pytest.fixture
    def cliente(self, tmp_path, relogio):
        app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(tmp_path / "app.db"),
                "EMBARALHADOR": EmbaralhadorQueNaoEmbaralha(),
                "RELOGIO": relogio,
                "SORTEADOR": SorteadorFixo(),
            }
        )
        return app.test_client()

    def test_sala_mostra_codigo_vagas_e_botoes(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        html = cliente.post(
            "/partidas", data={"nome": "Sala"}, follow_redirects=True
        ).get_data(as_text=True)
        assert re.search(r'id="codigo-sala">[A-Z2-9]{6}<', html)
        assert "1/10" in html
        assert "Copiar código" in html and "Compartilhar" in html
        assert "Iniciar partida" in html

    def test_erro_do_codigo_aparece_abaixo_do_campo(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        resposta = cliente.post(
            "/partidas/entrar-por-codigo",
            data={"codigo": "zzzzzz"},
            follow_redirects=True,
        )
        html = resposta.get_data(as_text=True)
        assert resposta.request.path == "/partidas"
        assert 'id="erro-codigo" role="alert">Sala não encontrada<' in html
        assert 'class="avisos"' not in html

    def test_codigo_em_minusculas_entra_na_sala(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        html = dono.post(
            "/partidas", data={"nome": "Sala"}, follow_redirects=True
        ).get_data(as_text=True)
        codigo = re.search(r'id="codigo-sala">([A-Z2-9]{6})<', html).group(1)

        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        resposta = cliente.post(
            "/partidas/entrar-por-codigo",
            data={"codigo": codigo.lower()},
            follow_redirects=True,
        )
        assert resposta.request.path == "/partidas/1"
        assert "bia_cartas (você)" in resposta.get_data(as_text=True)

    def test_sozinho_o_botao_de_iniciar_fica_desabilitado(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        html = cliente.post(
            "/partidas", data={"nome": "Sala"}, follow_redirects=True
        ).get_data(as_text=True)
        assert 'disabled aria-describedby="dica-iniciar"' in html
        assert "Mínimo de 2 jogadores" in html

    def test_quem_nao_e_dono_aguarda_e_nao_ve_o_botao(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        html = cliente.post(
            "/partidas/1/entrar", follow_redirects=True
        ).get_data(as_text=True)
        assert "Aguardando o dono iniciar" in html
        assert "Iniciar partida" not in html

    def test_mesa_nao_envia_as_cartas_dos_adversarios(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cliente.post("/partidas/1/entrar")
        dono.post("/partidas/1/iniciar")

        html = cliente.get("/partidas/1").get_data(as_text=True)
        partida = cliente.application.extensions["duno"].obter_partida
        partida = partida.executar(1)
        do_dono = {c.id for c in partida.participantes[0].mao}
        minhas = {c.id for c in partida.participantes[1].mao}
        enviadas = {
            int(valor)
            for valor in re.findall(r'name="carta_id" value="(\d+)"', html)
        }
        assert enviadas == minhas
        assert not enviadas & do_dono

    def test_versao_responde_json_para_quem_esta_na_sala(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cliente.post("/partidas", data={"nome": "Sala"})
        resposta = cliente.get("/partidas/1/versao")
        assert resposta.status_code == 200
        assert resposta.headers["Cache-Control"] == "no-store"
        assert isinstance(resposta.get_json()["versao"], int)

    def test_versao_recusa_quem_nao_esta_na_sala(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        assert cliente.get("/partidas/1/versao").status_code == 403
        assert cliente.get("/partidas/99/versao").status_code == 404

    def test_sala_usa_consulta_de_versao_em_vez_de_refresh(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        html = cliente.post(
            "/partidas", data={"nome": "Sala"}, follow_redirects=True
        ).get_data(as_text=True)
        assert 'http-equiv="refresh"' not in html
        assert 'data-versao-url="/partidas/1/versao"' in html
        assert "js/tempo_real.js" in html

    def test_entrada_de_jogador_muda_a_versao_vista_pelo_dono(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        antes = dono.get("/partidas/1/versao").get_json()["versao"]
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cliente.post("/partidas/1/entrar")
        depois = dono.get("/partidas/1/versao").get_json()["versao"]
        assert depois > antes

    def test_en02_servidor_valida_cada_jogada(self, cliente):
        dono = cliente.application.test_client()
        dono.post("/perfil", data={"apelido": "dono"})
        dono.post("/partidas", data={"nome": "Sala"})
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cliente.post("/partidas/1/entrar")
        dono.post("/partidas/1/iniciar")  # o sorteador fixo escolhe o dono

        obter = cliente.application.extensions["duno"].obter_partida
        antes = obter.executar(1)
        do_dono = antes.participantes[0].mao[0].id
        minha = antes.participantes[1].mao[0].id

        # A primeira carta da bia é um curinga: fora da vez, ela não deve
        # nem chegar à tela de escolher a cor.
        assert antes.participantes[1].mao[0].eh_curinga
        resposta = cliente.post(
            "/partidas/1/jogar",
            data={"carta_id": minha},
            follow_redirects=True,
        )
        assert "escolher-cor" not in resposta.request.path
        assert "Agora é a vez de dono" in resposta.get_data(as_text=True)

        cliente.post("/partidas/1/jogar", data={"carta_id": do_dono})
        depois = obter.executar(1)
        assert depois.descarte == antes.descarte
        assert depois.participantes[0].mao == antes.participantes[0].mao
        assert depois.participantes[1].mao == antes.participantes[1].mao

    def test_sala_nova_usa_as_regras_da_casa(self, cliente):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        html = cliente.post(
            "/partidas", data={"nome": "Sala"}, follow_redirects=True
        ).get_data(as_text=True)
        assert "Acúmulo de +2 e +4" in html
        assert "[A DEFINIR]" not in html

    def test_sala_expirada_volta_ao_lobby_com_aviso(self, cliente, relogio):
        cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cliente.post("/partidas", data={"nome": "Sala"})
        relogio.avancar(30)
        resposta = cliente.get("/partidas/1", follow_redirects=True)
        html = resposta.get_data(as_text=True)
        assert resposta.request.path == "/partidas"
        assert "30 minutos sem a partida começar" in html

    def test_fluxo_completo_ate_a_mesa(self, cliente):
        resposta = cliente.post(
            "/perfil", data={"apelido": "bia_cartas", "avatar": "4"}
        )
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
        assert ">Descartar</button>" in html
        assert 'type="checkbox" name="carta_id"' in html

        historico = cliente.get("/historico")
        assert historico.status_code == 200

    def test_erro_de_negocio_vira_aviso(self, cliente):
        resposta = cliente.post(
            "/perfil", data={"apelido": "a"}, follow_redirects=True
        )
        assert "de 3 a 15 caracteres" in resposta.get_data(as_text=True)

    def test_primeira_abertura_mostra_a_criacao_de_perfil(self, cliente):
        html = cliente.get("/").get_data(as_text=True)
        assert "Criar perfil" in html
        assert html.count('name="avatar"') == 12
        assert 'value="0" checked' in html

    def test_perfil_salvo_no_dispositivo_abre_a_tela_inicial(self, cliente):
        resposta = cliente.post("/perfil", data={"apelido": "bia_cartas"})
        cookie = resposta.headers["Set-Cookie"]
        assert "Expires=" in cookie and "HttpOnly" in cookie
        resposta = cliente.get("/")
        assert resposta.status_code == 302
        assert resposta.headers["Location"].endswith("/partidas")

    def test_pagina_protegida_exige_login(self, cliente):
        resposta = cliente.get("/partidas")
        assert resposta.status_code == 302
