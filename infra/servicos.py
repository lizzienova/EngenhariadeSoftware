"""Implementações concretas de portas que dependem de aleatoriedade ou
do horário do sistema."""

import random
from datetime import datetime
from typing import List, Optional

from domain.baralho import Embaralhador
from domain.carta import Carta
from use_cases.portas import (
    GeradorCodigo,
    NotificadorSala,
    Relogio,
    Sorteador,
)

# H03: sem 0/O e 1/I (e também sem L), para ninguém errar ao digitar.
ALFABETO_CODIGO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"


class EmbaralhadorAleatorio(Embaralhador):
    def __init__(self, gerador: Optional[random.Random] = None) -> None:
        self._gerador = gerador or random.SystemRandom()

    def embaralhar(self, cartas: List[Carta]) -> None:
        self._gerador.shuffle(cartas)


class GeradorCodigoAleatorio(GeradorCodigo):
    def __init__(self, tamanho: int = 6) -> None:
        self._tamanho = tamanho
        self._gerador = random.SystemRandom()

    def gerar(self) -> str:
        return "".join(
            self._gerador.choice(ALFABETO_CODIGO) for _ in range(self._tamanho)
        )


class RelogioDoSistema(Relogio):
    def agora(self) -> datetime:
        return datetime.now().replace(microsecond=0)


class SorteadorAleatorio(Sorteador):
    def __init__(self, gerador: Optional[random.Random] = None) -> None:
        self._gerador = gerador or random.SystemRandom()

    def sortear_indice(self, total: int) -> int:
        return self._gerador.randrange(total)


class NotificadorNulo(NotificadorSala):
    """Não avisa ninguém. É o padrão quando o container é montado sem
    notificador (ex.: scripts); a aplicação web usa NotificadorWebSocket."""

    def notificar(self, codigo: str, versao: int) -> None:
        return None
