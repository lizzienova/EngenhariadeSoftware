"""H25 (descarte de várias cartas) e denúncia de "Duno!" não avisado.

Decisões do grupo usadas aqui:
- Descartam juntas cartas de mesmo valor (mesmo número ou mesma ação), de
  qualquer cor; a primeira combina com a mesa e a última define a cor.
- Efeitos de ações iguais somam (dois pular pulam dois; dois +2 valem 4).
- A penalidade do "Duno!" só vem quando outro jogador denuncia, e vale
  enquanto a pessoa estiver com 1 carta sem ter avisado.
"""

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import JogadaInvalida
from domain.regras import RegrasClassicas, RegrasDaCasa
from tests.fabricas import acao, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

EMB = EmbaralhadorQueNaoEmbaralha()
AZUL_5 = num(Cor.AZUL, 5)


def da_casa(maos, topo=AZUL_5, vez=0):
    partida = partida_em_andamento(maos, topo, vez=vez)
    partida.regras = RegrasDaCasa()
    return partida


def extras():
    return [num(Cor.AMARELO, 8), num(Cor.AMARELO, 9)]


def quatro_jogadores(mao_do_primeiro):
    return da_casa(
        [mao_do_primeiro + extras()] + [extras() for _ in range(3)]
    )


class TestDescartarVarias:
    def test_mesmo_numero_de_cores_diferentes_e_a_ultima_define_a_cor(self):
        azul, verde = num(Cor.AZUL, 7), num(Cor.VERDE, 7)
        partida = da_casa(
            [[azul, verde] + extras(), extras()], topo=num(Cor.AZUL, 2)
        )
        partida.descartar(1, [azul.id, verde.id], EMB)
        assert partida.descarte[-2:] == [azul, verde]
        assert partida.cor_atual is Cor.VERDE
        assert partida.vez == 1
        assert "descartou 2 cartas" in partida.lances[-1].texto

    def test_a_primeira_precisa_combinar_com_a_mesa(self):
        verde, azul = num(Cor.VERDE, 7), num(Cor.AZUL, 7)
        partida = da_casa(
            [[verde, azul] + extras(), extras()], topo=num(Cor.AZUL, 2)
        )
        with pytest.raises(JogadaInvalida, match="não combina"):
            partida.descartar(1, [verde.id, azul.id], EMB)
        partida.descartar(1, [azul.id, verde.id], EMB)  # na outra ordem vale

    def test_valores_diferentes_sao_recusados_e_nada_sai_da_mao(self):
        sete, oito = num(Cor.AZUL, 7), num(Cor.AZUL, 8)
        partida = da_casa([[sete, oito] + extras(), extras()])
        with pytest.raises(JogadaInvalida, match="mesmo valor"):
            partida.descartar(1, [sete.id, oito.id], EMB)
        assert len(partida.participante(1).mao) == 4

    def test_dois_pular_pulam_dois_jogadores(self):
        p1 = acao(TipoCarta.PULAR, Cor.AZUL)
        p2 = acao(TipoCarta.PULAR, Cor.VERDE)
        partida = quatro_jogadores([p1, p2])
        partida.descartar(1, [p1.id, p2.id], EMB)
        assert partida.vez == 3

    def test_dois_inverter_voltam_ao_sentido_original(self):
        i1 = acao(TipoCarta.INVERTER, Cor.AZUL)
        i2 = acao(TipoCarta.INVERTER, Cor.VERDE)
        partida = quatro_jogadores([i1, i2])
        partida.descartar(1, [i1.id, i2.id], EMB)
        assert partida.sentido == 1
        assert partida.vez == 1

    def test_tres_inverter_invertem(self):
        cartas = [acao(TipoCarta.INVERTER, cor) for cor in
                  (Cor.AZUL, Cor.VERDE, Cor.AMARELO)]
        partida = quatro_jogadores(cartas)
        partida.descartar(1, [c.id for c in cartas], EMB)
        assert partida.sentido == -1
        assert partida.vez == 3

    def test_dois_mais_dois_acumulam_4(self):
        a, b = acao(TipoCarta.MAIS_DOIS, Cor.AZUL), acao(
            TipoCarta.MAIS_DOIS, Cor.VERDE
        )
        partida = quatro_jogadores([a, b])
        partida.descartar(1, [a.id, b.id], EMB)
        assert partida.compra_acumulada == 4
        assert partida.vez == 1

    def test_regras_classicas_nao_tem_descarte_de_varias(self):
        a, b = acao(TipoCarta.MAIS_DOIS, Cor.AZUL), acao(
            TipoCarta.MAIS_DOIS, Cor.VERDE
        )
        partida = quatro_jogadores([a, b])
        partida.regras = RegrasClassicas()
        with pytest.raises(JogadaInvalida, match="uma carta por vez"):
            partida.descartar(1, [a.id, b.id], EMB)

    def test_mais_dois_em_dobro_responde_ao_acumulo(self):
        a, b = acao(TipoCarta.MAIS_DOIS, Cor.AZUL), acao(
            TipoCarta.MAIS_DOIS, Cor.VERDE
        )
        partida = da_casa(
            [extras(), [a, b] + extras(), extras()],
            topo=acao(TipoCarta.MAIS_DOIS, Cor.AZUL),
            vez=1,
        )
        partida.compra_acumulada = 2
        partida.quem_passou_compra = 0
        partida.descartar(2, [a.id, b.id], EMB)
        assert partida.compra_acumulada == 6
        assert partida.vez == 2

    def test_contra_acumulo_inverter_ou_pular_so_um_por_vez(self):
        i1 = acao(TipoCarta.INVERTER, Cor.AZUL)
        i2 = acao(TipoCarta.INVERTER, Cor.AZUL)
        partida = da_casa(
            [extras(), [i1, i2] + extras()],
            topo=acao(TipoCarta.MAIS_DOIS, Cor.AZUL),
            vez=1,
        )
        partida.compra_acumulada = 2
        partida.quem_passou_compra = 0
        with pytest.raises(JogadaInvalida, match="um por vez|por vez"):
            partida.descartar(2, [i1.id, i2.id], EMB)

    def test_descartar_todas_vence(self):
        a, b = num(Cor.AZUL, 3), num(Cor.VERDE, 3)
        partida = da_casa([[a, b], extras()])
        partida.descartar(1, [a.id, b.id], EMB)
        assert partida.vencedor_id == 1

    def test_mesma_carta_duas_vezes_e_recusada(self):
        a = num(Cor.AZUL, 3)
        partida = da_casa([[a] + extras(), extras()])
        with pytest.raises(JogadaInvalida, match="duas vezes"):
            partida.descartar(1, [a.id, a.id], EMB)

    def test_lista_vazia_e_recusada(self):
        partida = da_casa([extras(), extras()])
        with pytest.raises(JogadaInvalida, match="ao menos uma"):
            partida.descartar(1, [], EMB)

    def test_uma_carta_so_e_a_jogada_normal(self):
        a = num(Cor.AZUL, 3)
        partida = da_casa([[a] + extras(), extras()])
        assert partida.descartar(1, [a.id], EMB) == [a]
        assert partida.topo is a


class TestDenunciarDuno:
    def _sobrou_uma(self):
        """jogador1 joga a penúltima carta sem avisar Duno!."""
        carta = num(Cor.AZUL, 3)
        partida = da_casa(
            [[carta, num(Cor.VERDE, 1)], extras(), extras()]
        )
        partida.jogar_carta(1, carta.id, EMB)
        return partida

    def test_sem_denuncia_nao_ha_penalidade_automatica(self):
        partida = self._sobrou_uma()
        assert len(partida.participante(1).mao) == 1
        assert partida.deve_duno(partida.participante(1))

    def test_denuncia_faz_comprar_2(self):
        partida = self._sobrou_uma()
        partida.denunciar_duno(2, 1, EMB)
        assert len(partida.participante(1).mao) == 3
        assert partida.lances[-1].texto == (
            "jogador2 denunciou jogador1, que não avisou Duno! e comprou "
            "2 cartas"
        )

    def test_vale_mesmo_depois_de_outras_jogadas(self):
        partida = self._sobrou_uma()
        partida.comprar_carta(2, EMB)
        partida.denunciar_duno(3, 1, EMB)
        assert len(partida.participante(1).mao) == 3

    def test_quem_avisou_a_tempo_nao_pode_ser_denunciado(self):
        partida = self._sobrou_uma()
        partida.avisar_duno(1)
        with pytest.raises(JogadaInvalida, match="não está devendo"):
            partida.denunciar_duno(2, 1, EMB)

    def test_nao_denuncia_a_si_mesmo(self):
        partida = self._sobrou_uma()
        with pytest.raises(JogadaInvalida, match="si mesmo"):
            partida.denunciar_duno(1, 1, EMB)

    def test_denunciar_quem_tem_varias_cartas_e_recusado(self):
        partida = self._sobrou_uma()
        with pytest.raises(JogadaInvalida, match="não está devendo"):
            partida.denunciar_duno(1, 2, EMB)

    def test_regras_classicas_seguem_automaticas(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [[carta, num(Cor.VERDE, 1)], extras()], AZUL_5
        )
        partida.jogar_carta(1, carta.id, EMB)
        assert len(partida.participante(1).mao) == 3
        with pytest.raises(JogadaInvalida, match="automática"):
            partida.denunciar_duno(2, 1, EMB)
