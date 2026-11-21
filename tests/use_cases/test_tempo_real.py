"""EN01: notificação por sala e sinal de presença."""

import pytest

from domain.carta import Cor
from domain.excecoes import EstadoInvalido
from domain.jogador import Jogador
from tests.fabricas import num, partida_em_andamento
from tests.fakes import (
    GeradorCodigoFixo,
    NotificadorQueRegistra,
    RepositorioPartidasEmMemoria,
)
from use_cases.criar_partida import CriarPartida
from use_cases.entrar_na_partida import EntrarNaPartida
from use_cases.excecoes import NaoEncontrado
from use_cases.notificacao import RepositorioPartidasQueNotifica
from use_cases.sinalizar_presenca import SinalizarPresenca


@pytest.fixture
def notificador():
    return NotificadorQueRegistra()


@pytest.fixture
def notificando(notificador):
    return RepositorioPartidasQueNotifica(
        RepositorioPartidasEmMemoria(), notificador
    )


class TestRepositorioQueNotifica:
    def test_cada_salvamento_avisa_a_sala_com_a_versao(
        self, notificando, notificador, jogadores, relogio
    ):
        ana = jogadores.salvar(Jogador("ana"))
        bia = jogadores.salvar(Jogador("bia"))
        partida = CriarPartida(
            notificando, jogadores, GeradorCodigoFixo("SALAAA"), relogio
        ).executar(ana.id, "Sala")
        EntrarNaPartida(notificando, jogadores).executar(
            bia.id, codigo="SALAAA"
        )
        versao = notificando.buscar_por_id(partida.id).versao
        assert notificador.avisos[-1] == ("SALAAA", versao)
        assert [codigo for codigo, _ in notificador.avisos] == ["SALAAA"] * 2

    def test_mudanca_na_sala_a_nao_avisa_a_sala_b(
        self, notificando, notificador, jogadores, relogio
    ):
        ana = jogadores.salvar(Jogador("ana"))
        bia = jogadores.salvar(Jogador("bia"))
        criar = CriarPartida(
            notificando,
            jogadores,
            GeradorCodigoFixo("SALAAA", "SALABB"),
            relogio,
        )
        criar.executar(ana.id, "A")
        criar.executar(bia.id, "B")
        notificador.avisos.clear()

        carol = jogadores.salvar(Jogador("carol"))
        EntrarNaPartida(notificando, jogadores).executar(
            carol.id, codigo="SALAAA"
        )
        assert [codigo for codigo, _ in notificador.avisos] == ["SALAAA"]

    def test_leituras_sao_repassadas_sem_avisar(
        self, notificando, notificador
    ):
        assert notificando.buscar_por_id(1) is None
        assert notificando.buscar_por_codigo("NADA00") is None
        assert notificando.listar_abertas() == []
        assert notificando.listar_aguardando() == []
        assert notificando.listar_do_jogador(1) == []
        assert notificando.listar_finalizadas() == []
        assert notificador.avisos == []


class TestSinalizarPresenca:
    @pytest.fixture
    def mesa(self, partidas):
        return partidas.salvar(
            partida_em_andamento(
                [[num(Cor.AZUL, 1)], [num(Cor.AZUL, 2)]], num(Cor.AZUL, 5)
            )
        )

    def test_devolve_a_versao_atual(self, partidas, relogio, mesa):
        versao = SinalizarPresenca(partidas, relogio).executar(1, mesa.id)
        assert versao == partidas.buscar_por_id(mesa.id).versao

    def test_quem_some_por_60_s_e_marcado_e_a_versao_muda(
        self, partidas, relogio, mesa
    ):
        sinalizar = SinalizarPresenca(partidas, relogio)
        sinalizar.executar(1, mesa.id)
        versao_inicial = sinalizar.executar(2, mesa.id)

        relogio.avancar(segundos=60)  # só o jogador 1 continua dando sinal
        nova = sinalizar.executar(1, mesa.id)

        salva = partidas.buscar_por_id(mesa.id)
        assert salva.participante(2).desconectado
        assert nova > versao_inicial

    def test_grava_o_sinal_no_maximo_a_cada_15_s(
        self, partidas, relogio, mesa
    ):
        sinalizar = SinalizarPresenca(partidas, relogio)
        sinalizar.executar(1, mesa.id)
        depois_do_primeiro = partidas.salvamentos
        relogio.avancar(segundos=10)
        sinalizar.executar(1, mesa.id)
        assert partidas.salvamentos == depois_do_primeiro
        relogio.avancar(segundos=5)
        sinalizar.executar(1, mesa.id)
        assert partidas.salvamentos == depois_do_primeiro + 1

    def test_quem_nao_esta_na_partida_e_recusado(
        self, partidas, relogio, mesa
    ):
        with pytest.raises(EstadoInvalido):
            SinalizarPresenca(partidas, relogio).executar(99, mesa.id)

    def test_partida_inexistente(self, partidas, relogio):
        with pytest.raises(NaoEncontrado):
            SinalizarPresenca(partidas, relogio).executar(1, 42)
