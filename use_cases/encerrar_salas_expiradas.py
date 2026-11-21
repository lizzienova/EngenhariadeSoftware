"""H03 — Uma sala sem partida iniciada expira após 30 minutos.

Roda de forma preguiçosa: as rotas chamam este caso de uso antes de
mostrar o lobby ou uma sala, em vez de um agendador em segundo plano.
Para o tamanho deste projeto isso basta, não exige processo extra e
mantém o comportamento testável com um relógio fixo.
"""

from typing import List

from domain.partida import Partida
from use_cases.portas import Relogio, RepositorioPartidas


class EncerrarSalasExpiradas:
    def __init__(
        self, partidas: RepositorioPartidas, relogio: Relogio
    ) -> None:
        self._partidas = partidas
        self._relogio = relogio

    def executar(self) -> List[Partida]:
        """Encerra as salas expiradas e devolve as que foram encerradas."""
        agora = self._relogio.agora()
        encerradas = []
        for partida in self._partidas.listar_aguardando():
            if partida.expirar(agora):
                encerradas.append(self._partidas.salvar(partida))
        return encerradas
