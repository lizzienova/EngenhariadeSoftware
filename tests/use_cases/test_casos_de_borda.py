"""Casos de borda dos casos de uso que os outros testes não exercitavam.

Só testes: nenhum comportamento do jogo foi alterado.
"""

import pytest

from domain.jogador import Jogador
from tests.fakes import GeradorCodigoFixo
from use_cases.criar_partida import CriarPartida


class TestCodigoDeSalaEsgotado:
    def test_falha_se_todos_os_codigos_ja_estao_em_uso(
        self, partidas, jogadores, relogio
    ):
        ana = jogadores.salvar(Jogador("ana"))
        criar = CriarPartida(
            partidas, jogadores, GeradorCodigoFixo("K7Q2MX"), relogio
        )
        criar.executar(ana.id, "Primeira sala")
        with pytest.raises(RuntimeError, match="código de sala livre"):
            criar.executar(ana.id, "Segunda sala")
