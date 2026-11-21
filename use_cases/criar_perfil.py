"""HU1 / H01 — Como jogador, quero criar um perfil com apelido e avatar,
para que meus amigos me reconheçam na sala."""

from domain.jogador import Jogador
from use_cases.portas import RepositorioJogadores


class CriarPerfil:
    def __init__(self, jogadores: RepositorioJogadores) -> None:
        self._jogadores = jogadores

    def executar(self, apelido: str, avatar: int = 0) -> Jogador:
        """Sempre cria um perfil novo: o apelido não precisa ser único,
        porque o jogador é identificado pelo id interno."""
        return self._jogadores.salvar(Jogador(apelido, avatar=avatar))
