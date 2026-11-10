"""HU4 — Como jogador, quero comprar do monte quando não tiver jogada."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import RepositorioPartidas


class ComprarCarta:
    def __init__(
        self, partidas: RepositorioPartidas, embaralhador: Embaralhador
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador

    def executar(self, jogador_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.comprar_carta(jogador_id, self._embaralhador)
        return self._partidas.salvar(partida)
