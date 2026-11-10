"""HU5 — Como jogador, quero avisar "Duno!" quando ficar com uma carta."""

from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import RepositorioPartidas


class AvisarDuno:
    def __init__(self, partidas: RepositorioPartidas) -> None:
        self._partidas = partidas

    def executar(self, jogador_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.avisar_duno(jogador_id)
        return self._partidas.salvar(partida)
