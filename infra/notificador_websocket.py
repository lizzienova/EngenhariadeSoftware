"""EN01, passo 6b: avisa por WebSocket os jogadores de uma sala.

Cada tela aberta é um canal registrado sob o código da sala. Quando uma
partida é salva, só os canais daquela sala recebem a nova versão.

Limitação conhecida: os canais ficam na memória do processo. Com mais de
um processo (vários workers), seria preciso um intermediário de mensagens
(ex.: Redis pub/sub) entre eles. Para este projeto, um processo com
threads basta.
"""

import json
import logging
from threading import Lock
from typing import Dict, Set

from use_cases.portas import NotificadorSala

log = logging.getLogger(__name__)


class CanalDaSala:
    """Uma conexão WebSocket. A trava evita que dois avisos simultâneos
    misturem os bytes de mensagens diferentes na mesma conexão."""

    def __init__(self, conexao) -> None:
        self._conexao = conexao
        self._trava = Lock()

    def enviar_versao(self, versao: int) -> None:
        with self._trava:
            self._conexao.send(json.dumps({"versao": versao}))


class NotificadorWebSocket(NotificadorSala):
    def __init__(self) -> None:
        self._canais: Dict[str, Set[CanalDaSala]] = {}
        self._trava = Lock()

    def registrar(self, codigo: str, conexao) -> CanalDaSala:
        canal = CanalDaSala(conexao)
        with self._trava:
            self._canais.setdefault(codigo, set()).add(canal)
        return canal

    def remover(self, codigo: str, canal: CanalDaSala) -> None:
        with self._trava:
            canais = self._canais.get(codigo)
            if canais is None:
                return
            canais.discard(canal)
            if not canais:
                del self._canais[codigo]

    def conexoes(self, codigo: str) -> int:
        with self._trava:
            return len(self._canais.get(codigo, ()))

    def notificar(self, codigo: str, versao: int) -> None:
        with self._trava:
            canais = list(self._canais.get(codigo, ()))
        for canal in canais:
            try:
                canal.enviar_versao(versao)
            except Exception:  # conexão caiu: o navegador reconecta
                log.info("Canal da sala %s fechado; removendo.", codigo)
                self.remover(codigo, canal)
