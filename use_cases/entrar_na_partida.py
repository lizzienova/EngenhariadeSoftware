"""HU2 — Como jogador, quero entrar numa sala (pela lista ou pelo
código) para jogar com a turma."""

from typing import Optional

from domain.partida import Partida
from use_cases._comum import obter_jogador, obter_partida
from use_cases.excecoes import NaoEncontrado
from use_cases.portas import RepositorioJogadores, RepositorioPartidas


class EntrarNaPartida:
    def __init__(
        self, partidas: RepositorioPartidas, jogadores: RepositorioJogadores
    ) -> None:
        self._partidas = partidas
        self._jogadores = jogadores

    def executar(
        self,
        jogador_id: int,
        partida_id: Optional[int] = None,
        codigo: Optional[str] = None,
    ) -> Partida:
        jogador = obter_jogador(self._jogadores, jogador_id)
        partida = self._localizar(partida_id, codigo)
        partida.adicionar_jogador(jogador)
        return self._partidas.salvar(partida)

    def _localizar(self, partida_id, codigo) -> Partida:
        if partida_id is not None:
            return obter_partida(self._partidas, partida_id)
        codigo = (codigo or "").strip().upper()
        partida = self._partidas.buscar_por_codigo(codigo) if codigo else None
        if partida is None:
            raise NaoEncontrado(f"Nenhuma sala com o código “{codigo}”.")
        return partida


class SairDaPartida:
    def __init__(self, partidas: RepositorioPartidas) -> None:
        self._partidas = partidas

    def executar(self, jogador_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        partida.remover_jogador(jogador_id)
        return self._partidas.salvar(partida)
