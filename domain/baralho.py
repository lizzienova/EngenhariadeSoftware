"""Montagem do baralho e a abstração de embaralhamento."""

from abc import ABC, abstractmethod
from itertools import count
from typing import List

from domain.carta import Carta, Cor, TipoCarta

ACOES_COLORIDAS = (TipoCarta.PULAR, TipoCarta.INVERTER, TipoCarta.MAIS_DOIS)


class Embaralhador(ABC):
    """Porta para a aleatoriedade (DIP).

    A entidade Partida depende desta abstração, nunca do módulo random:
    os testes injetam um embaralhador determinístico.
    """

    @abstractmethod
    def embaralhar(self, cartas: List[Carta]) -> None:
        """Reordena a lista no lugar."""


def criar_baralho(quantidade: int = 1) -> List[Carta]:
    """Cria ``quantidade`` jogos completos de 108 cartas, com ids únicos
    em todo o monte.

    Cada jogo tem, por cor, um 0, dois de cada 1–9 e duas de cada ação;
    mais 4 curingas e 4 curingas +4. A partida usa dois jogos (216 cartas).
    """
    if quantidade < 1:
        raise ValueError("O monte precisa de pelo menos um baralho.")
    ids = count()
    cartas: List[Carta] = []
    for _ in range(quantidade):
        cartas.extend(_um_jogo(ids))
    return cartas


def _um_jogo(ids) -> List[Carta]:
    cartas: List[Carta] = []
    for cor in Cor:
        cartas.append(Carta(next(ids), TipoCarta.NUMERO, cor, 0))
        for _ in range(2):
            for numero in range(1, 10):
                cartas.append(Carta(next(ids), TipoCarta.NUMERO, cor, numero))
            for tipo in ACOES_COLORIDAS:
                cartas.append(Carta(next(ids), tipo, cor))
    for _ in range(4):
        cartas.append(Carta(next(ids), TipoCarta.CURINGA))
        cartas.append(Carta(next(ids), TipoCarta.CURINGA_MAIS_QUATRO))
    return cartas
