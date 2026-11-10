import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import ErroDominio
from domain.jogador import Jogador
from domain.regras import RegrasClassicas
from domain.robo import EstrategiaRoboSimples
from tests.fabricas import acao, curinga, num, partida_em_andamento

AZUL_5 = num(Cor.AZUL, 5)


class TestRegrasClassicas:
    @pytest.mark.parametrize(
        "carta, esperado",
        [
            (num(Cor.AZUL, 3), True),  # mesma cor
            (num(Cor.VERMELHO, 5), True),  # mesmo número
            (num(Cor.VERMELHO, 4), False),  # nada em comum
            (curinga(), True),  # curinga sempre vale
            (acao(TipoCarta.PULAR, Cor.AZUL), True),
            (acao(TipoCarta.PULAR, Cor.VERDE), False),
        ],
    )
    def test_pode_jogar_sobre_azul_5(self, carta, esperado):
        assert (
            RegrasClassicas().pode_jogar(carta, AZUL_5, Cor.AZUL) is esperado
        )

    def test_acao_igual_combina_mesmo_com_outra_cor(self):
        topo = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        carta = acao(TipoCarta.MAIS_DOIS, Cor.VERDE)
        assert RegrasClassicas().pode_jogar(carta, topo, Cor.AZUL)

    def test_depois_do_curinga_vale_a_cor_escolhida(self):
        regras = RegrasClassicas()
        assert regras.pode_jogar(num(Cor.VERDE, 1), curinga(), Cor.VERDE)
        assert not regras.pode_jogar(num(Cor.AZUL, 1), curinga(), Cor.VERDE)

    def test_pontos(self):
        regras = RegrasClassicas()
        assert regras.pontos(num(Cor.AZUL, 7)) == 7
        assert regras.pontos(acao(TipoCarta.PULAR, Cor.AZUL)) == 20
        assert regras.pontos(curinga()) == 50


class TestJogador:
    @pytest.mark.parametrize("apelido", ["ab", "nome com espaço", "x" * 21])
    def test_apelido_invalido(self, apelido):
        with pytest.raises(ErroDominio):
            Jogador(apelido)

    def test_apelido_e_aparado_e_gera_iniciais(self):
        jogador = Jogador("  bia_cartas ")
        assert jogador.apelido == "bia_cartas"
        assert jogador.iniciais == "BI"


class TestEstrategiaRobo:
    def test_prefere_carta_comum_a_curinga(self):
        comum = num(Cor.AZUL, 1)
        partida = partida_em_andamento([[curinga(), comum], []], AZUL_5)
        carta, cor = EstrategiaRoboSimples().escolher(
            partida, partida.participantes[0]
        )
        assert carta is comum and cor is None

    def test_curinga_escolhe_a_cor_mais_frequente(self):
        coringa = curinga()
        mao = [
            coringa,
            num(Cor.VERDE, 1),
            num(Cor.VERDE, 2),
            num(Cor.AMARELO, 3),
        ]
        partida = partida_em_andamento([mao, []], AZUL_5)
        carta, cor = EstrategiaRoboSimples().escolher(
            partida, partida.participantes[0]
        )
        assert carta is coringa and cor is Cor.VERDE

    def test_sem_jogada_devolve_none(self):
        partida = partida_em_andamento([[num(Cor.VERDE, 1)], []], AZUL_5)
        escolha = EstrategiaRoboSimples().escolher(
            partida, partida.participantes[0]
        )
        assert escolha is None
