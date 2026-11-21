"""Portas (interfaces) que a infraestrutura implementa.

Inversão de Dependência (DIP): os casos de uso dependem destas
abstrações; SQLite, Flask e random ficam do lado de fora.
Segregação de Interfaces (ISP): cada porta tem só o que seus clientes
usam — gerar código e embaralhar são portas separadas dos repositórios.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

from domain.jogador import Jogador
from domain.partida import Partida


class RepositorioJogadores(ABC):
    @abstractmethod
    def buscar_por_id(self, jogador_id: int) -> Optional[Jogador]: ...

    @abstractmethod
    def buscar_robo_por_apelido(self, apelido: str) -> Optional[Jogador]:
        """Só robôs: o apelido de pessoas não é único (H01)."""

    @abstractmethod
    def salvar(self, jogador: Jogador) -> Jogador:
        """Insere ou atualiza; devolve o jogador com ``id`` preenchido."""


class RepositorioPartidas(ABC):
    @abstractmethod
    def buscar_por_id(self, partida_id: int) -> Optional[Partida]: ...

    @abstractmethod
    def buscar_por_codigo(self, codigo: str) -> Optional[Partida]: ...

    @abstractmethod
    def salvar(self, partida: Partida) -> Partida:
        """Insere ou atualiza; devolve a partida com ``id`` preenchido."""

    @abstractmethod
    def listar_abertas(self) -> List[Partida]:
        """Públicas, aguardando jogadores, com vaga e não vazias."""

    @abstractmethod
    def listar_do_jogador(self, jogador_id: int) -> List[Partida]:
        """Todas as partidas de que o jogador participa."""

    @abstractmethod
    def listar_finalizadas(self) -> List[Partida]: ...


class GeradorCodigo(ABC):
    @abstractmethod
    def gerar(self) -> str:
        """Código curto para convidar jogadores (ex.: ``K7Q2``)."""
