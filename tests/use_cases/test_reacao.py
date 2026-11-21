"""F06 — casos de uso de corte e de bater na mesa (H19, H20)."""

from datetime import datetime

import pytest

from domain.carta import Cor
from domain.excecoes import JogadaInvalida
from domain.regras import RegrasDaCasa
from domain.robo import EstrategiaRoboSimples
from tests.fabricas import num, partida_em_andamento
from tests.fakes import RelogioFixo
from use_cases.bater_na_mesa import BaterNaMesa, ResolverJanelaDoNove
from use_cases.consultar_partidas import ObterPartida
from use_cases.cortar_carta import CortarCarta
from use_cases.excecoes import NaoEncontrado
from use_cases.executar_jogadas_dos_robos import ExecutarJogadasDosRobos

INICIO = datetime(2026, 11, 21, 10, 0)


@pytest.fixture
def relogio():
    return RelogioFixo(INICIO)


def _com_janela_aberta(partidas, robos=()):
    partida = partida_em_andamento(
        [
            [num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
            [num(Cor.VERDE, 3), num(Cor.VERDE, 4)],
            [num(Cor.AZUL, 9), num(Cor.VERDE, 6)],
        ],
        num(Cor.AZUL, 9),
        robos=robos,
        vez=1,
    )
    partida.regras = RegrasDaCasa()
    partida.janela_nove_aberta = True
    partida.janela_nove_aberta_em = INICIO
    partida.bateram = [p.jogador_id for p in partida.participantes if p.robo]
    return partidas.salvar(partida)


class TestBaterNaMesa:
    def test_batida_e_gravada(self, partidas, embaralhador, relogio):
        partida = _com_janela_aberta(partidas)
        BaterNaMesa(partidas, embaralhador, relogio).executar(2, partida.id)
        assert partidas.buscar_por_id(partida.id).bateram == [2]

    def test_resolver_fecha_a_janela_quando_o_tempo_acaba(
        self, partidas, embaralhador, relogio
    ):
        partida = _com_janela_aberta(partidas)
        resolver = ResolverJanelaDoNove(partidas, embaralhador, relogio)
        antes = partidas.salvamentos

        relogio.avancar(segundos=4)
        assert resolver.executar(partida.id).janela_nove_aberta
        assert partidas.salvamentos == antes  # nada mudou, nada gravado

        relogio.avancar(segundos=1)
        resolvida = resolver.executar(partida.id)
        assert not resolvida.janela_nove_aberta
        salva = partidas.buscar_por_id(partida.id)
        assert [len(p.mao) for p in salva.participantes] == [3, 3, 3]


class TestCortarCarta:
    def test_corte_e_gravado(self, partidas, embaralhador, relogio):
        partida = _com_janela_aberta(partidas)
        BaterNaMesa(partidas, embaralhador, relogio).executar(3, partida.id)
        nove = partidas.buscar_por_id(partida.id).participantes[2].mao[0]

        CortarCarta(partidas, embaralhador, relogio).executar(
            3, partida.id, nove.id
        )

        salva = partidas.buscar_por_id(partida.id)
        assert salva.topo == nove
        assert salva.janela_nove_aberta_em == relogio.agora()

    def test_corte_invalido_nao_grava(self, partidas, embaralhador, relogio):
        partida = _com_janela_aberta(partidas)
        antes = partidas.salvamentos
        nove = partida.participantes[2].mao[0]
        with pytest.raises(JogadaInvalida):
            CortarCarta(partidas, embaralhador, relogio).executar(
                3, partida.id, nove.id
            )
        assert partidas.salvamentos == antes


class TestRobosEsperamAJanela:
    def test_robo_da_vez_nao_joga_com_a_janela_aberta(
        self, partidas, embaralhador, relogio
    ):
        partida = _com_janela_aberta(partidas, robos=(2,))
        antes = partidas.salvamentos
        ExecutarJogadasDosRobos(
            partidas, embaralhador, EstrategiaRoboSimples(), relogio
        ).executar(partida.id)
        assert partidas.salvamentos == antes


class TestObterPorCodigo:
    def test_localiza_sem_diferenciar_maiusculas(self, partidas):
        partida = _com_janela_aberta(partidas)
        assert ObterPartida(partidas).por_codigo(" test ").id == partida.id

    @pytest.mark.parametrize("codigo", ["NADA00", "", None])
    def test_codigo_inexistente(self, partidas, codigo):
        with pytest.raises(NaoEncontrado, match="Sala não encontrada"):
            ObterPartida(partidas).por_codigo(codigo)
