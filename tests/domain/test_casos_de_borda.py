"""Casos de borda do domínio que os outros testes não exercitavam.

Só testes: nenhum comportamento do jogo foi alterado.
"""

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import EstadoInvalido
from domain.jogador import Jogador
from domain.partida import StatusPartida
from domain.regras import RegrasDaCasa
from domain.robo import EstrategiaRoboSimples
from tests.fabricas import acao, curinga, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

EMB = EmbaralhadorQueNaoEmbaralha()
AZUL_5 = num(Cor.AZUL, 5)


def extras():
    return [num(Cor.AMARELO, 8), num(Cor.AMARELO, 9)]


class RegrasSemAcumulo(RegrasDaCasa):
    """Descarte de várias cartas ligado, mas sem acúmulo de compra."""

    acumula_compra = False


class TestParticipante:
    def test_iniciais_vem_do_apelido(self):
        partida = partida_em_andamento([[AZUL_5], []], AZUL_5)
        participante = partida.participantes[0]
        participante.apelido = "bia_cartas"
        assert participante.iniciais == "BI"


class TestEntrarEmPartidaFinalizada:
    def test_nao_deixa_entrar_depois_que_terminou(self):
        partida = partida_em_andamento([[AZUL_5], []], AZUL_5)
        partida.status = StatusPartida.FINALIZADA
        novo = Jogador("novato")
        novo.id = 99
        with pytest.raises(EstadoInvalido, match="já terminou"):
            partida.adicionar_jogador(novo)
        assert not partida.tem_jogador(99)


class TestDescartarVariasComCuringa:
    def test_dois_curingas_registram_a_cor_escolhida(self):
        primeiro, segundo = curinga(), curinga()
        partida = partida_em_andamento(
            [[primeiro, segundo] + extras(), extras()], AZUL_5
        )
        partida.regras = RegrasDaCasa()
        partida.descartar(
            1, [primeiro.id, segundo.id], EMB, cor_escolhida=Cor.VERMELHO
        )
        assert partida.cor_atual is Cor.VERMELHO
        assert "descartou 2 cartas" in partida.lances[-1].texto
        assert partida.lances[-1].texto.endswith(Cor.VERMELHO.nome)


class TestDescartarVariosMaisDoisSemAcumulo:
    def test_proximo_compra_a_soma_e_perde_a_vez(self):
        azul, verde = (
            acao(TipoCarta.MAIS_DOIS, Cor.AZUL),
            acao(TipoCarta.MAIS_DOIS, Cor.VERDE),
        )
        partida = partida_em_andamento(
            [[azul, verde] + extras(), extras(), extras()], AZUL_5
        )
        partida.regras = RegrasSemAcumulo()
        partida.descartar(1, [azul.id, verde.id], EMB)
        assert partida.compra_acumulada == 0
        assert len(partida.participantes[1].mao) == 2 + 4
        assert partida.vez == 2


class TestAvisarDunoDuasVezes:
    def test_segundo_aviso_nao_registra_de_novo(self):
        partida = partida_em_andamento([[AZUL_5], extras()], AZUL_5, vez=1)
        partida.avisar_duno(1)
        lances = len(partida.lances)
        partida.avisar_duno(1)
        assert partida.participantes[0].avisou_duno
        assert len(partida.lances) == lances


class TestRoboSoComCuringas:
    def test_sem_outra_cor_na_mao_escolhe_vermelho(self):
        partida = partida_em_andamento(
            [[curinga(), curinga()], []], AZUL_5
        )
        carta, cor = EstrategiaRoboSimples().escolher(
            partida, partida.participantes[0]
        )
        assert carta.eh_curinga
        assert cor is Cor.VERMELHO
