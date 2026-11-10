"""Entidade Carta e seus tipos."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Cor(str, Enum):
    VERMELHO = "vermelho"
    AMARELO = "amarelo"
    VERDE = "verde"
    AZUL = "azul"

    @property
    def nome(self) -> str:
        return self.value.capitalize()


class TipoCarta(str, Enum):
    NUMERO = "numero"
    PULAR = "pular"
    INVERTER = "inverter"
    MAIS_DOIS = "mais_dois"
    CURINGA = "curinga"
    CURINGA_MAIS_QUATRO = "curinga_mais_quatro"


TIPOS_CURINGA = frozenset({TipoCarta.CURINGA, TipoCarta.CURINGA_MAIS_QUATRO})

_NOMES_ACAO = {
    TipoCarta.PULAR: "Pular",
    TipoCarta.INVERTER: "Inverter",
    TipoCarta.MAIS_DOIS: "+2",
}


@dataclass(frozen=True)
class Carta:
    """Uma carta do baralho. Imutável: jogar uma carta não a altera."""

    id: int
    tipo: TipoCarta
    cor: Optional[Cor] = None
    numero: Optional[int] = None

    def __post_init__(self) -> None:
        if self.tipo in TIPOS_CURINGA:
            if self.cor is not None:
                raise ValueError("Curingas não têm cor.")
        elif self.cor is None:
            raise ValueError("Cartas que não são curinga precisam de cor.")

        if self.tipo is TipoCarta.NUMERO:
            if self.numero is None or not 0 <= self.numero <= 9:
                raise ValueError("Cartas numéricas vão de 0 a 9.")
        elif self.numero is not None:
            raise ValueError("Só cartas numéricas têm número.")

    @property
    def eh_curinga(self) -> bool:
        return self.tipo in TIPOS_CURINGA

    @property
    def nome(self) -> str:
        if self.tipo is TipoCarta.CURINGA:
            return "Curinga"
        if self.tipo is TipoCarta.CURINGA_MAIS_QUATRO:
            return "Curinga +4"
        if self.tipo is TipoCarta.NUMERO:
            return f"{self.cor.nome} {self.numero}"
        return f"{self.cor.nome} {_NOMES_ACAO[self.tipo]}"
