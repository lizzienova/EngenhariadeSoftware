"""Como anfitrião, quero completar a sala com jogadores robôs."""

from domain.excecoes import EstadoInvalido
from domain.jogador import TOTAL_AVATARES, Jogador
from domain.partida import Partida
from use_cases._comum import obter_partida
from use_cases.portas import RepositorioJogadores, RepositorioPartidas

MAX_ROBOS = 10


class AdicionarRobo:
    def __init__(
        self, partidas: RepositorioPartidas, jogadores: RepositorioJogadores
    ) -> None:
        self._partidas = partidas
        self._jogadores = jogadores

    def executar(self, solicitante_id: int, partida_id: int) -> Partida:
        partida = obter_partida(self._partidas, partida_id)
        if solicitante_id != partida.anfitriao_id:
            raise EstadoInvalido("Só o anfitrião pode adicionar robôs.")
        partida.adicionar_jogador(self._robo_livre(partida))
        return self._partidas.salvar(partida)

    def _robo_livre(self, partida: Partida) -> Jogador:
        for numero in range(1, MAX_ROBOS + 1):
            apelido = f"robo_{numero}"
            robo = self._jogadores.buscar_robo_por_apelido(apelido)
            if robo is None:
                avatar = (numero - 1) % TOTAL_AVATARES
                return self._jogadores.salvar(
                    Jogador(apelido, robo=True, avatar=avatar)
                )
            if not partida.tem_jogador(robo.id):
                return robo
        raise EstadoInvalido("Limite de robôs atingido.")
