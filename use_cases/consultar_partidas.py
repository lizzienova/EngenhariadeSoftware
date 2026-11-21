"""Consultas de leitura: lobby e detalhe de uma partida."""

from dataclasses import dataclass
from typing import List

from domain.partida import Partida, StatusPartida
from use_cases._comum import obter_partida
from use_cases.excecoes import NaoEncontrado
from use_cases.portas import RepositorioPartidas


@dataclass(frozen=True)
class Lobby:
    abertas: List[Partida]
    minhas_ativas: List[Partida]


class ConsultarLobby:
    def __init__(self, partidas: RepositorioPartidas) -> None:
        self._partidas = partidas

    def executar(self, jogador_id: int) -> Lobby:
        ativas = (StatusPartida.AGUARDANDO, StatusPartida.EM_ANDAMENTO)
        minhas = [
            p
            for p in self._partidas.listar_do_jogador(jogador_id)
            if p.status in ativas
        ]
        ids_minhas = {p.id for p in minhas}
        abertas = [
            p
            for p in self._partidas.listar_abertas()
            if p.id not in ids_minhas
        ]
        return Lobby(abertas=abertas, minhas_ativas=minhas)


class ObterPartida:
    def __init__(self, partidas: RepositorioPartidas) -> None:
        self._partidas = partidas

    def executar(self, partida_id: int) -> Partida:
        return obter_partida(self._partidas, partida_id)

    def por_codigo(self, codigo: str) -> Partida:
        """Localiza a sala pelo código (sem diferenciar maiúsculas)."""
        codigo = (codigo or "").strip().upper()
        partida = self._partidas.buscar_por_codigo(codigo) if codigo else None
        if partida is None:
            raise NaoEncontrado("Sala não encontrada")
        return partida
