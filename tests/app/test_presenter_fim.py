"""H12 — Vencer a partida e ver o resultado (tela de fim)."""

from datetime import datetime

from app.presenters.telas import apresentar_fim
from domain.carta import Cor, TipoCarta
from tests.fabricas import acao, curinga, num, partida_em_andamento


def _partida_vencida_pelo_jogador1():
    ultima = num(Cor.AZUL, 3)
    partida = partida_em_andamento(
        [
            [ultima],
            [num(Cor.VERDE, 9), acao(TipoCarta.PULAR, Cor.VERDE)],
            [curinga()],
        ],
        num(Cor.AZUL, 5),
    )
    fim = datetime(2026, 11, 10, 10, 18)
    partida.jogar_carta(1, ultima.id, None, agora=fim)
    return partida


def test_resultado_mostra_o_vencedor_e_a_classificacao():
    tela = apresentar_fim(_partida_vencida_pelo_jogador1(), jogador_id=1)

    assert tela.vencedor == "jogador1"
    assert tela.venci is True
    assert tela.duracao_min == 18
    assert [linha.apelido for linha in tela.linhas] == [
        "jogador1",  # vencedor primeiro
        "jogador3",  # depois quem ficou com menos cartas
        "jogador2",
    ]
    assert [linha.pontos for linha in tela.linhas] == [0, 50, 29]
    assert [linha.posicao for linha in tela.linhas] == [1, 2, 3]


def test_quem_perdeu_ve_quem_venceu():
    tela = apresentar_fim(_partida_vencida_pelo_jogador1(), jogador_id=2)
    assert tela.venci is False
    assert [linha.voce for linha in tela.linhas] == [False, False, True]
