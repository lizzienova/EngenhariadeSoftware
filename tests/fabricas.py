"""Atalhos para montar cartas e partidas em estados específicos."""

from datetime import datetime
from itertools import count

from domain.carta import Carta, Cor, TipoCarta
from domain.partida import Participante, Partida, StatusPartida

_ids = count(1000)


def num(cor: Cor, numero: int) -> Carta:
    return Carta(next(_ids), TipoCarta.NUMERO, cor, numero)


def acao(tipo: TipoCarta, cor: Cor = None) -> Carta:
    return Carta(next(_ids), tipo, cor)


def curinga() -> Carta:
    return acao(TipoCarta.CURINGA)


def monte_padrao(tamanho: int = 20):
    return [num(Cor.VERDE, n % 10) for n in range(tamanho)]


def partida_em_andamento(
    maos, topo, monte=None, cor_atual=None, vez=0, robos=()
) -> Partida:
    """Jogadores têm ids 1..N e apelidos jogador1..jogadorN."""
    partida = Partida(
        codigo="TEST", nome="Teste", anfitriao_id=1, max_jogadores=6
    )
    for indice, mao in enumerate(maos, start=1):
        partida.participantes.append(
            Participante(
                jogador_id=indice,
                apelido=f"jogador{indice}",
                robo=indice in robos,
                mao=list(mao),
            )
        )
    partida.status = StatusPartida.EM_ANDAMENTO
    partida.descarte = [topo]
    partida.cor_atual = cor_atual or topo.cor
    partida.monte = monte_padrao() if monte is None else list(monte)
    partida.vez = vez
    partida.turno = 1
    partida.iniciada_em = datetime(2026, 11, 10, 10, 0)
    return partida
