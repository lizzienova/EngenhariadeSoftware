"""HU4 — Como jogador, quero jogar uma carta válida na minha vez."""

from typing import Optional

from domain.baralho import Embaralhador
from domain.carta import Cor
from domain.excecoes import JogadaInvalida
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas


class JogarCarta:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        relogio: Relogio,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._relogio = relogio

    def executar(
        self,
        jogador_id: int,
        partida_id: int,
        carta_id: int,
        cor: Optional[str] = None,
    ) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.jogar_carta(
            jogador_id,
            carta_id,
            self._embaralhador,
            _converter_cor(cor),
            self._relogio.agora(),
        )
        return self._partidas.salvar(partida)


def _converter_cor(cor: Optional[str]) -> Optional[Cor]:
    if not cor:
        return None
    try:
        return Cor(cor)
    except ValueError:
        raise JogadaInvalida(f"Cor desconhecida: {cor}.") from None
