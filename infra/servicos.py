"""Implementações concretas de portas que dependem de aleatoriedade."""

import random
from typing import List, Optional

from domain.baralho import Embaralhador
from domain.carta import Carta
from use_cases.portas import GeradorCodigo

# Sem 0/O e 1/I/L, para ninguém errar ao digitar o código.
ALFABETO_CODIGO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


class EmbaralhadorAleatorio(Embaralhador):
    def __init__(self, gerador: Optional[random.Random] = None) -> None:
        self._gerador = gerador or random.SystemRandom()

    def embaralhar(self, cartas: List[Carta]) -> None:
        self._gerador.shuffle(cartas)


class GeradorCodigoAleatorio(GeradorCodigo):
    def __init__(self, tamanho: int = 4) -> None:
        self._tamanho = tamanho
        self._gerador = random.SystemRandom()

    def gerar(self) -> str:
        return "".join(
            self._gerador.choice(ALFABETO_CODIGO) for _ in range(self._tamanho)
        )
