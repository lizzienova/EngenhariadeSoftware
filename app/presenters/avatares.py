"""Como cada um dos 12 avatares aparece na tela (H01).

O domínio guarda só o índice do avatar; cor e símbolo são decisão da
apresentação. O símbolo garante que o avatar seja reconhecível sem
depender só da cor (acessibilidade, DoD).
"""

from dataclasses import dataclass
from typing import List

from domain.jogador import TOTAL_AVATARES


@dataclass(frozen=True)
class AvatarVM:
    indice: int
    nome: str
    simbolo: str
    cor: str


AVATARES = (
    AvatarVM(0, "Estrela", "★", "#2F6FDB"),
    AvatarVM(1, "Espadas", "♠", "#C8372F"),
    AvatarVM(2, "Copas", "♥", "#168152"),
    AvatarVM(3, "Ouros", "♦", "#7A4FC9"),
    AvatarVM(4, "Paus", "♣", "#B45309"),
    AvatarVM(5, "Sol", "☀", "#0E7490"),
    AvatarVM(6, "Lua", "☾", "#9D174D"),
    AvatarVM(7, "Nota", "♪", "#4D7C0F"),
    AvatarVM(8, "Flor", "✿", "#1D4ED8"),
    AvatarVM(9, "Trevo", "☘", "#A16207"),
    AvatarVM(10, "Bandeira", "⚑", "#475569"),
    AvatarVM(11, "Brilho", "✦", "#BE123C"),
)
assert len(AVATARES) == TOTAL_AVATARES


def avatar_vm(indice: int) -> AvatarVM:
    """Índice fora da faixa cai no primeiro avatar, para a tela nunca
    quebrar por causa de um dado antigo."""
    if 0 <= indice < len(AVATARES):
        return AVATARES[indice]
    return AVATARES[0]


def todos_os_avatares() -> List[AvatarVM]:
    return list(AVATARES)
