"""HU9: casos de uso do tempo da vez e da remoção de jogadores."""

import pytest

from domain.carta import Cor
from domain.excecoes import EstadoInvalido
from domain.partida import MotivoRemocao
from tests.fabricas import num, partida_em_andamento
from use_cases.controlar_tempo_da_vez import ControlarTempoDaVez
from use_cases.expulsar_jogador import ExpulsarJogador

AZUL_5 = num(Cor.AZUL, 5)


@pytest.fixture
def salva(partidas):
    return partidas.salvar(
        partida_em_andamento(
            [
                [num(Cor.VERDE, 1)],
                [num(Cor.VERDE, 2)],
                [num(Cor.VERDE, 3)],
            ],
            AZUL_5,
        )
    )


@pytest.fixture
def controlar(partidas, embaralhador, relogio):
    return ControlarTempoDaVez(partidas, embaralhador, relogio)


class TestControlarTempoDaVez:
    def test_primeira_consulta_marca_o_inicio_e_salva(
        self, controlar, partidas, salva, relogio
    ):
        controlar.executar(salva.id)
        assert partidas.buscar_por_id(salva.id).vez_desde == relogio.agora()

    def test_dentro_do_tempo_nao_salva_de_novo(
        self, controlar, partidas, salva, relogio
    ):
        controlar.executar(salva.id)
        antes = partidas.salvamentos
        relogio.avancar(segundos=20)
        partida = controlar.executar(salva.id)
        assert partidas.salvamentos == antes
        assert controlar.segundos_restantes(partida) == 10

    def test_tempo_esgotado_passa_a_vez_e_salva(
        self, controlar, partidas, salva, relogio
    ):
        controlar.executar(salva.id)
        relogio.avancar(segundos=30)
        controlar.executar(salva.id)
        lida = partidas.buscar_por_id(salva.id)
        assert lida.vez == 1
        assert lida.participantes[0].faltas_seguidas == 1

    def test_tres_vezes_sem_jogar_sai_da_partida(
        self, controlar, partidas, salva, relogio
    ):
        controlar.executar(salva.id)
        for _ in range(3 * 3):  # três rodadas com todos ausentes
            relogio.avancar(segundos=30)
            controlar.executar(salva.id)
            lida = partidas.buscar_por_id(salva.id)
            if not lida.tem_jogador(1):
                break
        assert lida.motivo_da_remocao(1) is MotivoRemocao.AUSENCIA


class TestExpulsarJogador:
    def test_anfitriao_remove_e_salva(
        self, partidas, embaralhador, relogio, salva
    ):
        ExpulsarJogador(partidas, embaralhador, relogio).executar(
            1, salva.id, 2
        )
        lida = partidas.buscar_por_id(salva.id)
        assert not lida.tem_jogador(2)
        assert lida.motivo_da_remocao(2) is MotivoRemocao.ANFITRIAO

    def test_quem_nao_e_anfitriao_nao_remove_e_nada_e_salvo(
        self, partidas, embaralhador, relogio, salva
    ):
        antes = partidas.salvamentos
        with pytest.raises(EstadoInvalido):
            ExpulsarJogador(partidas, embaralhador, relogio).executar(
                2, salva.id, 3
            )
        assert partidas.salvamentos == antes
