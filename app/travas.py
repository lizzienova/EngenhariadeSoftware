"""EN04 — uma ação por vez em cada sala, na ordem de chegada.

Sem isto, duas requisições simultâneas na mesma sala (dois jogadores
batendo na mesa, um corte e uma jogada) carregariam a mesma partida, e a
última gravação apagaria a primeira. Com a trava, quem chega primeiro é
processado primeiro e o domínio decide o resultado.

A trava vale dentro de um processo, o que combina com a produção de um
processo com threads (exigida também pelo WebSocket). Com vários
processos, seria preciso uma trava compartilhada (ex.: no banco).
"""

from threading import Lock, RLock
from typing import Dict, Hashable


class TravasPorSala:
    def __init__(self) -> None:
        self._travas: Dict[Hashable, RLock] = {}
        self._guarda = Lock()

    def da_sala(self, chave: Hashable) -> RLock:
        with self._guarda:
            return self._travas.setdefault(chave, RLock())
