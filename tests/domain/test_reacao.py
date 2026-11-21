"""F06 — Regras de reação da casa: corte (H19) e bater no 9 (H20).

Decisões do grupo usadas aqui (planejamento.md):
- Depois de um corte, o turno continua a partir de quem cortou.
- No 9, todos batem na mesa em até 5 s; o último a bater compra 1, e
  quem não bate a tempo também compra 1 (cada um).
- Na janela do 9, só corta quem já bateu; com +2 acumulado, um +2
  idêntico corta e soma.
"""

from datetime import datetime, timedelta

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import EstadoInvalido, JogadaInvalida
from domain.regras import RegrasClassicas, RegrasDaCasa
from tests.fabricas import acao, curinga, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

EMB = EmbaralhadorQueNaoEmbaralha()
AGORA = datetime(2026, 11, 21, 10, 0)
EXTRAS = (Cor.AMARELO, 8)


def mesa(maos, topo, regras=None, robos=(), vez=0):
    """Mesa com as regras da casa; cada mão ganha duas cartas extras para
    ninguém ficar perto do "Duno!" durante o teste."""
    completas = [
        list(mao) + [num(*EXTRAS), num(Cor.AMARELO, 7)] for mao in maos
    ]
    partida = partida_em_andamento(completas, topo, robos=robos, vez=vez)
    partida.regras = regras or RegrasDaCasa()
    return partida


def tamanho(partida, jogador_id):
    return len(partida.participante(jogador_id).mao)


class TestRegraDeCorte:
    @pytest.mark.parametrize(
        "carta, topo, compra, esperado",
        [
            (num(Cor.AZUL, 5), num(Cor.AZUL, 5), False, True),
            (num(Cor.VERDE, 5), num(Cor.AZUL, 5), False, False),
            (num(Cor.AZUL, 6), num(Cor.AZUL, 5), False, False),
            (acao(TipoCarta.PULAR, Cor.AZUL), acao(TipoCarta.PULAR, Cor.AZUL),
             False, True),
            (curinga(), curinga(), False, False),
            (acao(TipoCarta.MAIS_DOIS, Cor.AZUL),
             acao(TipoCarta.MAIS_DOIS, Cor.AZUL), True, True),
            (num(Cor.AZUL, 5), num(Cor.AZUL, 5), True, False),
        ],
    )
    def test_so_carta_identica_corta(self, carta, topo, compra, esperado):
        assert RegrasDaCasa().pode_cortar(carta, topo, compra) is esperado

    def test_regras_classicas_nao_tem_corte(self):
        carta = num(Cor.AZUL, 5)
        assert not RegrasClassicas().pode_cortar(carta, carta, False)


class TestH19Cortar:
    def test_corte_fora_da_vez_e_o_turno_segue_de_quem_cortou(self):
        topo = num(Cor.AZUL, 5)
        identica = num(Cor.AZUL, 5)
        partida = mesa(
            [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)], [identica]], topo
        )
        assert partida.cartas_cortaveis(3) == {identica.id}

        partida.cortar(3, identica.id, EMB)

        assert partida.topo is identica
        assert tamanho(partida, 3) == 2
        assert partida.vez == 0  # depois de quem cortou (o 3º), vem o 1º
        assert partida.lances[-1].texto.startswith("jogador3 cortou com")

    def test_corte_com_pular_aplica_o_efeito_a_partir_de_quem_cortou(self):
        topo = acao(TipoCarta.PULAR, Cor.AZUL)
        pular = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = mesa(
            [[num(Cor.VERDE, 1)], [pular], [num(Cor.VERDE, 2)]], topo
        )
        partida.cortar(2, pular.id, EMB)
        assert partida.vez == 0  # o 3º perdeu a vez

    def test_carta_diferente_nao_corta(self):
        topo = num(Cor.AZUL, 5)
        outra_cor = num(Cor.VERDE, 5)
        partida = mesa([[num(Cor.VERDE, 1)], [outra_cor]], topo)
        with pytest.raises(JogadaInvalida, match="mesma cor e o mesmo"):
            partida.cortar(2, outra_cor.id, EMB)
        assert tamanho(partida, 2) == 3

    def test_na_propria_vez_joga_normalmente(self):
        topo = num(Cor.AZUL, 5)
        identica = num(Cor.AZUL, 5)
        partida = mesa([[identica], [num(Cor.VERDE, 1)]], topo)
        assert partida.cartas_cortaveis(1) == set()
        with pytest.raises(JogadaInvalida, match="Na sua vez"):
            partida.cortar(1, identica.id, EMB)

    def test_sem_corte_nas_regras_classicas(self):
        topo = num(Cor.AZUL, 5)
        identica = num(Cor.AZUL, 5)
        partida = mesa(
            [[num(Cor.VERDE, 1)], [identica]], topo, regras=RegrasClassicas()
        )
        assert partida.cartas_cortaveis(2) == set()
        with pytest.raises(JogadaInvalida, match="não vale"):
            partida.cortar(2, identica.id, EMB)

    def test_mais_dois_identico_corta_o_acumulo_e_soma(self):
        primeiro = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        corte = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        numero = num(Cor.AZUL, 4)
        partida = mesa(
            [[primeiro], [num(Cor.VERDE, 1)], [corte, numero],
             [num(Cor.VERDE, 2)]],
            num(Cor.AZUL, 5),
        )
        partida.jogar_carta(1, primeiro.id, EMB)  # compra de 2 para o 2º
        assert partida.cartas_cortaveis(3) == {corte.id}

        partida.cortar(3, corte.id, EMB)

        assert partida.compra_acumulada == 4
        assert partida.vez == 3  # passa ao seguinte de quem cortou
        assert partida.quem_passou_compra == 2

    def test_ultima_carta_no_corte_vence(self):
        topo = num(Cor.AZUL, 5)
        identica = num(Cor.AZUL, 5)
        partida = partida_em_andamento(
            [[num(Cor.VERDE, 1), num(Cor.VERDE, 2)], [identica]], topo
        )
        partida.regras = RegrasDaCasa()
        partida.cortar(2, identica.id, EMB)
        assert partida.vencedor_id == 2


class TestH20BaterNoNove:
    def _nove_jogado(self, robos=()):
        nove = num(Cor.AZUL, 9)
        partida = mesa(
            [[nove], [num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]],
            num(Cor.AZUL, 5),
            robos=robos,
        )
        partida.jogar_carta(1, nove.id, EMB, agora=AGORA)
        return partida

    def test_nove_abre_a_janela_e_segura_a_partida(self):
        partida = self._nove_jogado()
        assert partida.janela_nove_aberta
        assert partida.cartas_jogaveis(2) == set()
        with pytest.raises(EstadoInvalido, match="bater na mesa"):
            partida.comprar_carta(2, EMB)

    def test_todos_batem_e_o_ultimo_compra_1(self):
        partida = self._nove_jogado()
        for jogador_id in (2, 1, 3):
            partida.bater_na_mesa(jogador_id, EMB, AGORA)
        assert not partida.janela_nove_aberta
        assert [tamanho(partida, j) for j in (1, 2, 3)] == [2, 3, 3 + 1]
        assert partida.lances[-1].texto == (
            "jogador3 bateu por último e comprou 1"
        )

    def test_bater_duas_vezes_conta_uma(self):
        partida = self._nove_jogado()
        partida.bater_na_mesa(2, EMB, AGORA)
        partida.bater_na_mesa(2, EMB, AGORA)
        assert partida.bateram == [2]

    def test_quem_nao_bate_em_5_s_compra_1_cada(self):
        partida = self._nove_jogado()
        partida.bater_na_mesa(2, EMB, AGORA + timedelta(seconds=1))
        quase = AGORA + timedelta(seconds=4)
        assert not partida.resolver_janela_do_nove(quase, EMB)

        assert partida.resolver_janela_do_nove(
            AGORA + timedelta(seconds=5), EMB
        )
        assert [tamanho(partida, j) for j in (1, 2, 3)] == [2 + 1, 3, 3 + 1]

    def test_bater_depois_do_tempo_fecha_a_janela_e_e_recusado(self):
        partida = self._nove_jogado()
        with pytest.raises(JogadaInvalida, match="Não há um 9"):
            partida.bater_na_mesa(2, EMB, AGORA + timedelta(seconds=6))
        assert not partida.janela_nove_aberta

    def test_robos_batem_na_hora(self):
        partida = self._nove_jogado(robos=(3,))
        assert partida.bateram == [3]

    def test_jogada_depois_do_tempo_fecha_a_janela_antes(self):
        partida = self._nove_jogado()
        da_vez = partida.participante_da_vez.jogador_id
        verde = next(
            c for c in partida.participante(da_vez).mao if c.cor is Cor.VERDE
        )
        partida.descarte.append(num(Cor.VERDE, 9))
        partida.cor_atual = Cor.VERDE
        partida.jogar_carta(
            da_vez, verde.id, EMB, agora=AGORA + timedelta(seconds=10)
        )
        assert partida.topo is verde

    def test_nove_como_ultima_carta_vence_sem_janela(self):
        nove = num(Cor.AZUL, 9)
        partida = partida_em_andamento(
            [[nove], [num(Cor.VERDE, 1)]], num(Cor.AZUL, 5)
        )
        partida.regras = RegrasDaCasa()
        partida.jogar_carta(1, nove.id, EMB, agora=AGORA)
        assert partida.vencedor_id == 1
        assert not partida.janela_nove_aberta

    def test_regras_classicas_nao_abrem_janela(self):
        nove = num(Cor.AZUL, 9)
        partida = mesa(
            [[nove], [num(Cor.VERDE, 1)]],
            num(Cor.AZUL, 5),
            regras=RegrasClassicas(),
        )
        partida.jogar_carta(1, nove.id, EMB, agora=AGORA)
        assert not partida.janela_nove_aberta

    def test_sem_janela_bater_e_recusado(self):
        partida = mesa([[num(Cor.VERDE, 1)], []], num(Cor.AZUL, 5))
        with pytest.raises(JogadaInvalida, match="Não há um 9"):
            partida.bater_na_mesa(1, EMB, AGORA)


class TestCorteNaJanelaDoNove:
    def _janela_com_nove_no_topo(self):
        nove = num(Cor.AZUL, 9)
        outro_nove = num(Cor.AZUL, 9)
        partida = mesa(
            [[nove], [num(Cor.VERDE, 1)], [outro_nove]], num(Cor.AZUL, 5)
        )
        partida.jogar_carta(1, nove.id, EMB, agora=AGORA)
        return partida, outro_nove

    def test_sem_bater_nao_corta(self):
        partida, outro_nove = self._janela_com_nove_no_topo()
        assert partida.cartas_cortaveis(3) == set()
        with pytest.raises(JogadaInvalida, match="Bata na mesa antes"):
            partida.cortar(3, outro_nove.id, EMB, AGORA)

    def test_depois_de_bater_corta_e_o_nove_abre_nova_janela(self):
        partida, outro_nove = self._janela_com_nove_no_topo()
        partida.bater_na_mesa(3, EMB, AGORA)
        depois = AGORA + timedelta(seconds=2)

        partida.cortar(3, outro_nove.id, EMB, depois)

        assert partida.topo is outro_nove
        assert partida.janela_nove_aberta
        assert partida.janela_nove_aberta_em == depois
        assert partida.bateram == []
