"""Faz os robôs jogarem enquanto for a vez de algum deles."""

from domain.baralho import Embaralhador
from domain.partida import Partida, StatusPartida
from domain.robo import EstrategiaRobo
from use_cases._comum import obter_partida
from use_cases.portas import Relogio, RepositorioPartidas

LIMITE_DE_JOGADAS = 200


class ExecutarJogadasDosRobos:
    def __init__(
        self,
        partidas: RepositorioPartidas,
        embaralhador: Embaralhador,
        estrategia: EstrategiaRobo,
        relogio: Relogio,
    ) -> None:
        self._partidas = partidas
        self._embaralhador = embaralhador
        self._estrategia = estrategia
        self._relogio = relogio

    def executar(self, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        jogou = False
        for _ in range(LIMITE_DE_JOGADAS):
            if not self._vez_de_robo(partida):
                break
            self._jogar_um_turno(partida)
            jogou = True
        return self._partidas.salvar(partida) if jogou else partida

    @staticmethod
    def _vez_de_robo(partida: Partida) -> bool:
        return (
            partida.status is StatusPartida.EM_ANDAMENTO
            and not partida.janela_nove_aberta
            and partida.participante_da_vez.robo
        )

    def _jogar_um_turno(self, partida: Partida) -> None:
        robo = partida.participante_da_vez
        jogada = self._estrategia.escolher(partida, robo)
        if jogada is None:
            partida.comprar_carta(
                robo.jogador_id, self._embaralhador, self._relogio.agora()
            )
            return
        if len(robo.mao) == 2:
            partida.avisar_duno(robo.jogador_id)
        carta, cor = jogada
        partida.jogar_carta(
            robo.jogador_id,
            carta.id,
            self._embaralhador,
            cor,
            self._relogio.agora(),
        )
