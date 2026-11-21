"""EN01 — a tela aberta dá sinal ao servidor e recebe a versão atual.

Cada consulta de versão também é o sinal de presença do jogador. Quem
fica 60 s sem sinal é marcado como desconectado, e a versão aumenta para
que os outros jogadores vejam o aviso.
"""

from datetime import timedelta

from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas

# Grava o sinal no banco no máximo a cada 15 s por jogador, para a
# consulta de versão (a cada segundo) não virar uma escrita por segundo.
INTERVALO_PARA_GRAVAR_SINAL = timedelta(seconds=15)


class SinalizarPresenca:
    def __init__(
        self, partidas: RepositorioPartidas, relogio: Relogio
    ) -> None:
        self._partidas = partidas
        self._relogio = relogio

    def executar(self, jogador_id: int, partida_id: int) -> int:
        """Devolve a versão atual da partida."""
        partida = obter_partida(self._partidas, partida_id)
        agora = self._relogio.agora()
        anterior = partida.participante(jogador_id).ultimo_sinal

        voltou = partida.registrar_sinal(jogador_id, agora)
        caidos = partida.marcar_desconectados(agora)
        sinal_velho = (
            anterior is None or agora - anterior >= INTERVALO_PARA_GRAVAR_SINAL
        )
        if voltou or caidos or sinal_velho:
            self._partidas.salvar(partida)
        return partida.versao
