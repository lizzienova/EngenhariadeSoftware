"""Entidade Jogador."""

import re
from dataclasses import dataclass
from typing import Optional

from domain.excecoes import ErroDominio

APELIDO_VALIDO = re.compile(r"^[A-Za-z0-9_]{3,20}$")


@dataclass
class Jogador:
    apelido: str
    id: Optional[int] = None
    robo: bool = False

    def __post_init__(self) -> None:
        self.apelido = self.apelido.strip()
        if not APELIDO_VALIDO.match(self.apelido):
            raise ErroDominio(
                "O apelido deve ter de 3 a 20 caracteres: "
                "letras, números e _."
            )

    @property
    def iniciais(self) -> str:
        return iniciais_de(self.apelido)


def iniciais_de(apelido: str) -> str:
    letras = [c for c in apelido if c.isalnum()]
    return "".join(letras[:2]).upper()
