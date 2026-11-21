"""Regras do jogo como estratégia substituível.

Princípio Aberto/Fechado (OCP): as regras específicas do Duno entram
como uma nova subclasse de ``Regras``, sem alterar a entidade Partida.
"""

from abc import ABC, abstractmethod

from domain.carta import Carta, Cor, TipoCarta


class Regras(ABC):
    min_jogadores = 2
    max_jogadores = 10
    cartas_iniciais = 7
    quantidade_baralhos = 2
    penalidade_sem_duno = 2

    @abstractmethod
    def pode_jogar(self, carta: Carta, topo: Carta, cor_atual: Cor) -> bool:
        """Diz se ``carta`` pode ser jogada sobre ``topo``."""

    @abstractmethod
    def pontos(self, carta: Carta) -> int:
        """Pontos que a carta vale na mão de quem perdeu."""


class RegrasClassicas(Regras):
    """Mecânica-base: mesma cor, mesmo número/ação ou curinga."""

    def pode_jogar(self, carta: Carta, topo: Carta, cor_atual: Cor) -> bool:
        if carta.eh_curinga:
            return True
        if carta.cor == cor_atual:
            return True
        if carta.tipo is not topo.tipo:
            return False
        if carta.tipo is TipoCarta.NUMERO:
            return carta.numero == topo.numero
        return True

    def pontos(self, carta: Carta) -> int:
        if carta.eh_curinga:
            return 50
        if carta.tipo is TipoCarta.NUMERO:
            return carta.numero
        return 20
