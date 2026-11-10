"""HU1 — Como jogador, quero entrar com um apelido para ser
identificado nas partidas."""

from domain.excecoes import ErroDominio
from domain.jogador import Jogador
from use_cases.portas import RepositorioJogadores


class EntrarJogador:
    def __init__(self, jogadores: RepositorioJogadores) -> None:
        self._jogadores = jogadores

    def executar(self, apelido: str) -> Jogador:
        """Devolve o jogador do apelido, criando-o se ainda não existir."""
        novo = Jogador(apelido)
        existente = self._jogadores.buscar_por_apelido(novo.apelido)
        if existente is None:
            return self._jogadores.salvar(novo)
        if existente.robo:
            raise ErroDominio("Esse apelido é reservado para robôs.")
        return existente
