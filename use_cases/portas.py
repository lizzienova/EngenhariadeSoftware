"""Portas (interfaces) que a infraestrutura implementa.

Inversão de Dependência (DIP): os casos de uso dependem destas
abstrações; SQLite, Flask e random ficam do lado de fora.
Segregação de Interfaces (ISP): cada porta tem só o que seus clientes
usam — gerar código e embaralhar são portas separadas dos repositórios.
"""

from abc import ABC, abstractmethod
from datetime import datetime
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
    def listar_aguardando(self) -> List[Partida]:
        """Todas as salas que ainda não começaram (públicas ou não)."""

    @abstractmethod
    def listar_do_jogador(self, jogador_id: int) -> List[Partida]:
        """Todas as partidas de que o jogador participa."""

    @abstractmethod
    def listar_finalizadas(self) -> List[Partida]: ...


class GeradorCodigo(ABC):
    @abstractmethod
    def gerar(self) -> str:
        """Código para convidar jogadores (ex.: ``K7Q2MX``)."""


class NotificadorSala(ABC):
    """Porta para avisar quem está numa sala que o estado mudou (EN01).

    Só os jogadores daquela sala são avisados. A implementação nula não
    faz nada (as telas consultam a versão); a de WebSocket empurra o
    aviso na hora."""

    @abstractmethod
    def notificar(self, codigo: str, versao: int) -> None: ...


class Sorteador(ABC):
    """Porta para sortear quem começa a partida (H05).

    Separada do Embaralhador (ISP): embaralhar cartas e sortear um
    jogador são necessidades diferentes, e cada caso de uso recebe só a
    que usa."""

    @abstractmethod
    def sortear_indice(self, total: int) -> int:
        """Devolve um índice de 0 a ``total - 1``."""


class Relogio(ABC):
    """Porta para o horário atual (DIP): o domínio e os casos de uso
    nunca chamam datetime.now(); os testes usam um relógio fixo."""

    @abstractmethod
    def agora(self) -> datetime: ...
