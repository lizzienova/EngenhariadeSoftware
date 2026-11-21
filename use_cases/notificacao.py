"""EN01 — avisar a sala sempre que uma partida for salva.

Decorador do repositório (OCP): em vez de cada caso de uso chamar o
notificador, o repositório de partidas é envolvido por este, que avisa
a sala a cada ``salvar``. Os casos de uso não mudam, e trocar o aviso
(nulo hoje, WebSocket depois) é só trocar o NotificadorSala no container.
"""

from typing import List, Optional

from domain.partida import Partida
from use_cases.portas import NotificadorSala, RepositorioPartidas


class RepositorioPartidasQueNotifica(RepositorioPartidas):
    def __init__(
        self, interno: RepositorioPartidas, notificador: NotificadorSala
    ) -> None:
        self._interno = interno
        self._notificador = notificador

    def salvar(self, partida: Partida) -> Partida:
        salva = self._interno.salvar(partida)
        self._notificador.notificar(salva.codigo, salva.versao)
        return salva

    def buscar_por_id(self, partida_id: int) -> Optional[Partida]:
        return self._interno.buscar_por_id(partida_id)

    def buscar_por_codigo(self, codigo: str) -> Optional[Partida]:
        return self._interno.buscar_por_codigo(codigo)

    def listar_abertas(self) -> List[Partida]:
        return self._interno.listar_abertas()

    def listar_aguardando(self) -> List[Partida]:
        return self._interno.listar_aguardando()

    def listar_do_jogador(self, jogador_id: int) -> List[Partida]:
        return self._interno.listar_do_jogador(jogador_id)

    def listar_finalizadas(self) -> List[Partida]:
        return self._interno.listar_finalizadas()
