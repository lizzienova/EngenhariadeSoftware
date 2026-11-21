"""Entidade Jogador (H01 — perfil de convidado com apelido e avatar)."""

import re
from dataclasses import dataclass
from typing import Optional

from domain.excecoes import ErroDominio

APELIDO_MIN = 3
APELIDO_MAX = 15
CARACTERES_VALIDOS = re.compile(r"^[A-Za-z0-9_]+$")
PREFIXO_ROBO = "robo_"
TOTAL_AVATARES = 12


@dataclass
class Jogador:
    """O apelido não é único: o jogador é identificado pelo ``id``.

    O avatar é só um índice (0 a 11); como ele aparece na tela é
    decisão da camada de apresentação.
    """

    apelido: str
    id: Optional[int] = None
    robo: bool = False
    avatar: int = 0

    def __post_init__(self) -> None:
        self.apelido = self.apelido.strip()
        validar_apelido(self.apelido)
        if not self.robo and self.apelido.lower().startswith(PREFIXO_ROBO):
            raise ErroDominio("Esse apelido é reservado para robôs.")
        if not 0 <= self.avatar < TOTAL_AVATARES:
            raise ErroDominio(f"Escolha um dos {TOTAL_AVATARES} avatares.")

    @property
    def iniciais(self) -> str:
        return iniciais_de(self.apelido)


def validar_apelido(apelido: str) -> None:
    if not APELIDO_MIN <= len(apelido) <= APELIDO_MAX:
        raise ErroDominio(
            f"O apelido deve ter de {APELIDO_MIN} a {APELIDO_MAX} "
            "caracteres."
        )
    if not CARACTERES_VALIDOS.match(apelido):
        raise ErroDominio(
            "O apelido aceita apenas letras sem acento, números e _."
        )


def iniciais_de(apelido: str) -> str:
    letras = [c for c in apelido if c.isalnum()]
    return "".join(letras[:2]).upper()
