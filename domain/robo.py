"""Estratégia de jogo dos jogadores robôs."""

from abc import ABC, abstractmethod
from collections import Counter
from typing import Optional, Tuple

from domain.carta import Carta, Cor
from domain.partida import Participante, Partida

Jogada = Tuple[Carta, Optional[Cor]]


class EstrategiaRobo(ABC):
    """Abstração (DIP/OCP): robôs mais espertos são novas subclasses."""

    @abstractmethod
    def escolher(
        self, partida: Partida, participante: Participante
    ) -> Optional[Jogada]:
        """Devolve (carta, cor_do_curinga) ou None para comprar."""


class EstrategiaRoboSimples(EstrategiaRobo):
    """Joga a primeira carta comum válida; curinga só em último caso."""

    def escolher(
        self, partida: Partida, participante: Participante
    ) -> Optional[Jogada]:
        jogaveis = [c for c in participante.mao if partida.pode_jogar(c)]
        if not jogaveis:
            return None
        carta = sorted(jogaveis, key=lambda c: c.eh_curinga)[0]
        if not carta.eh_curinga:
            return carta, None
        return carta, self._cor_preferida(participante, carta)

    @staticmethod
    def _cor_preferida(participante: Participante, jogada: Carta) -> Cor:
        cores = Counter(
            c.cor for c in participante.mao if c.cor and c is not jogada
        )
        if not cores:
            return Cor.VERMELHO
        return cores.most_common(1)[0][0]
