from collections import Counter

import pytest

from domain.baralho import criar_baralho
from domain.carta import Carta, Cor, TipoCarta


class TestCarta:
    def test_curinga_nao_pode_ter_cor(self):
        with pytest.raises(ValueError):
            Carta(1, TipoCarta.CURINGA, Cor.AZUL)

    def test_carta_comum_precisa_de_cor(self):
        with pytest.raises(ValueError):
            Carta(1, TipoCarta.PULAR)

    @pytest.mark.parametrize("numero", [None, -1, 10])
    def test_numero_deve_ir_de_0_a_9(self, numero):
        with pytest.raises(ValueError):
            Carta(1, TipoCarta.NUMERO, Cor.AZUL, numero)

    def test_acao_nao_tem_numero(self):
        with pytest.raises(ValueError):
            Carta(1, TipoCarta.MAIS_DOIS, Cor.AZUL, 2)

    @pytest.mark.parametrize(
        "carta, nome",
        [
            (Carta(1, TipoCarta.NUMERO, Cor.AZUL, 5), "Azul 5"),
            (Carta(2, TipoCarta.MAIS_DOIS, Cor.VERDE), "Verde +2"),
            (Carta(3, TipoCarta.INVERTER, Cor.VERMELHO), "Vermelho Inverter"),
            (Carta(4, TipoCarta.CURINGA), "Curinga"),
            (Carta(5, TipoCarta.CURINGA_MAIS_QUATRO), "Curinga +4"),
        ],
    )
    def test_nome_legivel(self, carta, nome):
        assert carta.nome == nome


class TestBaralho:
    def test_tem_108_cartas_com_ids_unicos(self):
        baralho = criar_baralho()
        assert len(baralho) == 108
        assert len({c.id for c in baralho}) == 108

    def test_composicao(self):
        tipos = Counter(c.tipo for c in criar_baralho())
        assert tipos[TipoCarta.CURINGA] == 4
        assert tipos[TipoCarta.CURINGA_MAIS_QUATRO] == 4
        assert tipos[TipoCarta.NUMERO] == 76

    def test_cada_cor_tem_25_cartas(self):
        cores = Counter(c.cor for c in criar_baralho() if c.cor)
        assert set(cores.values()) == {25}

    def test_dois_baralhos_tem_216_cartas_com_ids_unicos(self):
        baralho = criar_baralho(2)
        assert len(baralho) == 216
        assert len({c.id for c in baralho}) == 216

    def test_dois_baralhos_dobram_a_composicao(self):
        tipos = Counter(c.tipo for c in criar_baralho(2))
        assert tipos[TipoCarta.CURINGA] == 8
        assert tipos[TipoCarta.CURINGA_MAIS_QUATRO] == 8
        assert tipos[TipoCarta.NUMERO] == 152

    def test_quantidade_menor_que_um_e_recusada(self):
        with pytest.raises(ValueError):
            criar_baralho(0)
