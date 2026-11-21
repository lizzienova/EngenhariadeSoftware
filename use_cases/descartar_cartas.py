"""HU4 / H25 — Como jogador, quero descartar uma carta, ou várias de mesmo
valor de uma vez, na minha vez."""

from typing import List, Optional

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.jogar_carta import converter_cor
from use_cases.portas import Relogio, RepositorioPartidas


class DescartarCartas:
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
        carta_ids: List[int],
        cor: Optional[str] = None,
    ) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.descartar(
            jogador_id,
            carta_ids,
            self._embaralhador,
            converter_cor(cor),
            self._relogio.agora(),
        )
        return self._partidas.salvar(partida)
