"""HU3 — Como anfitrião, quero iniciar a partida para que as cartas
sejam embaralhadas e distribuídas."""

from domain.baralho import Embaralhador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import RepositorioPartidas


class IniciarPartida:
    def __init__(
        self, partidas: RepositorioPartidas, embaralhador: Embaralhador
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador

    def executar(self, solicitante_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.iniciar(solicitante_id, self._embaralhador)
        return self._partidas.salvar(partida)
