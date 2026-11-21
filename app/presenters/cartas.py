"""Como cada carta aparece na tela."""

from dataclasses import dataclass
from typing import Optional

from domain.carta import Carta, Cor, TipoCarta

# Cada cor também tem uma forma, para não depender só da cor.
FORMAS = {
    Cor.VERMELHO: "circulo",
    Cor.AMARELO: "triangulo",
    Cor.VERDE: "quadrado",
    Cor.AZUL: "losango",
}

_ICONES = {
    TipoCarta.PULAR: "pular",
    TipoCarta.INVERTER: "inverter",
    TipoCarta.CURINGA: "roda",
    TipoCarta.CURINGA_MAIS_QUATRO: "roda",
}

_TEXTOS = {
    TipoCarta.MAIS_DOIS: "+2",
    TipoCarta.CURINGA_MAIS_QUATRO: "+4",
}


@dataclass(frozen=True)
class CartaVM:
    id: int
    nome: str
    cor: str
    canto: str
    centro: str
    icone: Optional[str]
    forma: Optional[str]
    jogavel: bool = False
    cortavel: bool = False
    curinga: bool = False
    # Pode acompanhar outra carta de mesmo valor num descarte (H25).
    combinavel: bool = False


def apresentar_carta(
    carta: Carta,
    jogavel: bool = False,
    cortavel: bool = False,
    combinavel: bool = False,
) -> CartaVM:
    if carta.tipo is TipoCarta.NUMERO:
        texto = str(carta.numero)
    else:
        texto = _TEXTOS.get(carta.tipo, "")
    icone = _ICONES.get(carta.tipo)
    return CartaVM(
        id=carta.id,
        nome=carta.nome,
        cor=carta.cor.value if carta.cor else "curinga",
        canto=texto,
        centro="" if icone else texto,
        icone=icone,
        forma=FORMAS.get(carta.cor),
        jogavel=jogavel,
        cortavel=cortavel,
        curinga=carta.eh_curinga,
        combinavel=combinavel,
    )
