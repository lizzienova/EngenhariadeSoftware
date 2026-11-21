"""F04 — Acúmulo de compra (regras 2, 3 e 4 da casa): H13 a H16.

Decisões do grupo usadas aqui (planejamento.md):
- +2 sobre +2 soma; o +4 também soma (+2 seguido de +4 = 6).
- Inverter devolve o total a quem passou a compra; quem recebe pode
  responder, e o inverter só vale na mesma cor da carta anterior.
- Pular passa a compra ao jogador seguinte.
"""

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import JogadaInvalida
from domain.regras import RegrasClassicas, RegrasDaCasa, regras_por_nome
from tests.fabricas import acao, curinga, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

EMB = EmbaralhadorQueNaoEmbaralha()
AZUL_5 = num(Cor.AZUL, 5)


def mais_dois(cor):
    return acao(TipoCarta.MAIS_DOIS, cor)


def mais_quatro():
    return acao(TipoCarta.CURINGA_MAIS_QUATRO)


def mesa(*maos, regras=None):
    """Mesa com as regras da casa; cada mão recebe cartas extras para que
    ninguém fique perto do "Duno!" durante o teste."""
    extras = [[num(Cor.AMARELO, 9), num(Cor.AMARELO, 8)] for _ in maos]
    partida = partida_em_andamento(
        [list(mao) + extra for mao, extra in zip(maos, extras)], AZUL_5
    )
    partida.regras = regras or RegrasDaCasa()
    return partida


def mao(partida, jogador_id):
    return len(partida.participante(jogador_id).mao)


class TestRegrasDaCasa:
    @pytest.mark.parametrize(
        "carta, topo, cor_atual, esperado",
        [
            (mais_dois(Cor.VERDE), mais_dois(Cor.AZUL), Cor.AZUL, True),
            (mais_quatro(), mais_dois(Cor.AZUL), Cor.AZUL, True),
            (mais_dois(Cor.VERDE), mais_quatro(), Cor.VERDE, True),
            (mais_dois(Cor.AZUL), mais_quatro(), Cor.VERDE, False),
            (acao(TipoCarta.INVERTER, Cor.AZUL), mais_dois(Cor.AZUL),
             Cor.AZUL, True),
            (acao(TipoCarta.INVERTER, Cor.VERDE), mais_dois(Cor.AZUL),
             Cor.AZUL, False),
            (acao(TipoCarta.PULAR, Cor.VERDE), mais_quatro(), Cor.VERDE,
             False),
            (num(Cor.AZUL, 2), mais_dois(Cor.AZUL), Cor.AZUL, False),
            (curinga(), mais_dois(Cor.AZUL), Cor.AZUL, False),
        ],
    )
    def test_respostas_a_compra(self, carta, topo, cor_atual, esperado):
        regras = RegrasDaCasa()
        assert regras.pode_responder_compra(carta, topo, cor_atual) is (
            esperado
        )

    def test_regras_classicas_nao_aceitam_resposta(self):
        assert not RegrasClassicas().pode_responder_compra(
            mais_dois(Cor.AZUL), mais_dois(Cor.AZUL), Cor.AZUL
        )

    def test_regras_sao_recriadas_pelo_nome(self):
        assert isinstance(regras_por_nome("casa"), RegrasDaCasa)
        assert isinstance(regras_por_nome("classicas"), RegrasClassicas)
        assert isinstance(regras_por_nome("desconhecida"), RegrasClassicas)


class TestH13MaisDoisSobreMaisDois:
    def test_mais_dois_passa_a_compra_em_vez_de_comprar_na_hora(self):
        do_1 = mais_dois(Cor.AZUL)
        partida = mesa([do_1], [num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB)
        assert partida.compra_acumulada == 2
        assert partida.vez == 1
        assert mao(partida, 2) == 3  # ainda não comprou

    def test_mais_dois_sobre_mais_dois_soma_e_o_seguinte_compra_4(self):
        do_1, do_2 = mais_dois(Cor.AZUL), mais_dois(Cor.VERDE)
        partida = mesa([do_1], [do_2], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, do_2.id, EMB)
        assert partida.compra_acumulada == 4
        assert partida.vez == 2

        partida.comprar_carta(3, EMB)
        assert mao(partida, 3) == 3 + 4
        assert partida.compra_acumulada == 0
        assert partida.vez == 0  # quem comprou perdeu a vez
        assert partida.lances[-1].texto == "jogador3 comprou 4 e perdeu a vez"

    def test_com_compra_pendente_carta_comum_e_recusada(self):
        do_1 = mais_dois(Cor.AZUL)
        azul = num(Cor.AZUL, 7)
        partida = mesa([do_1], [azul], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB)
        assert partida.cartas_jogaveis(2) == set()
        with pytest.raises(JogadaInvalida, match="compra acumulada de 2"):
            partida.jogar_carta(2, azul.id, EMB)


class TestH14MaisQuatroSobreMaisDois:
    def test_mais_quatro_sobre_mais_dois_soma_6_e_define_a_cor(self):
        do_1, do_2 = mais_dois(Cor.AZUL), mais_quatro()
        partida = mesa([do_1], [do_2], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, do_2.id, EMB, Cor.VERMELHO)
        assert partida.compra_acumulada == 6
        assert partida.cor_atual is Cor.VERMELHO
        partida.comprar_carta(3, EMB)
        assert mao(partida, 3) == 3 + 6


class TestH15MaisDoisSobreMaisQuatro:
    def test_so_na_cor_escolhida(self):
        do_1 = mais_quatro()
        verde, azul = mais_dois(Cor.VERDE), mais_dois(Cor.AZUL)
        partida = mesa([do_1], [azul, verde], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB, Cor.VERDE)
        assert partida.cartas_jogaveis(2) == {verde.id}
        with pytest.raises(JogadaInvalida):
            partida.jogar_carta(2, azul.id, EMB)
        partida.jogar_carta(2, verde.id, EMB)
        assert partida.compra_acumulada == 6


class TestH16InverterOuPularContraOMaisDois:
    def test_inverter_da_mesma_cor_devolve_o_total(self):
        do_1, do_2 = mais_dois(Cor.AZUL), mais_dois(Cor.AZUL)
        inverter = acao(TipoCarta.INVERTER, Cor.AZUL)
        partida = mesa([do_1], [do_2], [inverter])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, do_2.id, EMB)
        partida.jogar_carta(3, inverter.id, EMB)
        assert partida.compra_acumulada == 4
        assert partida.vez == 1  # quem passou a compra para o jogador3
        assert partida.sentido == -1

    def test_com_dois_jogadores_volta_para_quem_jogou_o_mais_dois(self):
        do_1 = mais_dois(Cor.AZUL)
        inverter = acao(TipoCarta.INVERTER, Cor.AZUL)
        partida = mesa([do_1], [inverter])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, inverter.id, EMB)
        assert partida.vez == 0
        assert partida.compra_acumulada == 2

    def test_inverter_de_outra_cor_e_recusado(self):
        do_1 = mais_dois(Cor.AZUL)
        inverter = acao(TipoCarta.INVERTER, Cor.VERDE)
        partida = mesa([do_1], [inverter])
        partida.jogar_carta(1, do_1.id, EMB)
        with pytest.raises(JogadaInvalida):
            partida.jogar_carta(2, inverter.id, EMB)

    def test_quem_recebe_de_volta_pode_responder_com_inverter_da_cor(self):
        do_1 = mais_dois(Cor.AZUL)
        inverte_2 = acao(TipoCarta.INVERTER, Cor.AZUL)
        inverte_1_azul = acao(TipoCarta.INVERTER, Cor.AZUL)
        inverte_1_verde = acao(TipoCarta.INVERTER, Cor.VERDE)
        partida = mesa([do_1, inverte_1_azul, inverte_1_verde], [inverte_2])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, inverte_2.id, EMB)

        assert partida.cartas_jogaveis(1) == {inverte_1_azul.id}
        partida.jogar_carta(1, inverte_1_azul.id, EMB)
        assert partida.vez == 1
        assert partida.compra_acumulada == 2

    def test_pular_da_mesma_cor_passa_a_compra_ao_seguinte(self):
        do_1 = mais_dois(Cor.AZUL)
        pular = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = mesa([do_1], [pular], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, pular.id, EMB)
        assert partida.vez == 2
        assert partida.compra_acumulada == 2
        assert mao(partida, 2) == 2  # quem pulou escapou

    def test_pular_com_dois_jogadores_volta_para_quem_jogou(self):
        do_1 = mais_dois(Cor.AZUL)
        pular = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = mesa([do_1], [pular])
        partida.jogar_carta(1, do_1.id, EMB)
        partida.jogar_carta(2, pular.id, EMB)
        assert partida.vez == 0

    def test_contra_mais_quatro_inverter_e_pular_nao_valem(self):
        do_1 = mais_quatro()
        inverter = acao(TipoCarta.INVERTER, Cor.VERDE)
        partida = mesa([do_1], [inverter])
        partida.jogar_carta(1, do_1.id, EMB, Cor.VERDE)
        assert partida.cartas_jogaveis(2) == set()


class TestSemAcumulo:
    def test_regras_classicas_mantem_o_mais_dois_imediato(self):
        do_1 = mais_dois(Cor.AZUL)
        partida = mesa(
            [do_1], [num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)],
            regras=RegrasClassicas(),
        )
        partida.jogar_carta(1, do_1.id, EMB)
        assert partida.compra_acumulada == 0
        assert mao(partida, 2) == 3 + 2
        assert partida.vez == 2

    def test_pular_e_inverter_sem_compra_pendente_seguem_normais(self):
        pular = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = mesa([pular], [num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)])
        partida.jogar_carta(1, pular.id, EMB)
        assert partida.vez == 2
        assert partida.compra_acumulada == 0
