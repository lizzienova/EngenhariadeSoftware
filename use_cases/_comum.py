"""Funções de apoio compartilhadas pelos casos de uso."""

from domain.jogador import Jogador
from domain.partida import Partida
from use_cases.excecoes import NaoEncontrado
from use_cases.portas import RepositorioJogadores, RepositorioPartidas


def obter_partida(
    repositorio: RepositorioPartidas, partida_id: int
) -> Partida:
    partida = repositorio.buscar_por_id(partida_id)
    if partida is None:
        raise NaoEncontrado("Partida não encontrada.")
    return partida


def obter_jogador(
    repositorio: RepositorioJogadores, jogador_id: int
) -> Jogador:
    jogador = repositorio.buscar_por_id(jogador_id)
    if jogador is None:
        raise NaoEncontrado("Jogador não encontrado.")
    return jogador
