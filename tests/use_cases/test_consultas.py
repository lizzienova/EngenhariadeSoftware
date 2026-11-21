"""HU6 e lobby: consultas de leitura."""

from datetime import datetime

import pytest

from domain.carta import Cor
from domain.jogador import Jogador
from domain.partida import Participante, Partida, StatusPartida
from tests.fabricas import num
from tests.fakes import GeradorCodigoFixo, RelogioFixo
from use_cases.consultar_historico import ConsultarHistorico
from use_cases.consultar_partidas import ConsultarLobby, ObterPartida
from use_cases.criar_partida import CriarPartida
from use_cases.excecoes import NaoEncontrado


def partida_finalizada(codigo, participantes, vencedor_id, dia):
    """participantes: lista de (Jogador, cartas que sobraram na mão)."""
    partida = Partida(
        codigo=codigo,
        nome=f"Sala {codigo}",
        anfitriao_id=participantes[0][0].id,
    )
    for jogador, sobra in participantes:
        partida.participantes.append(
            Participante(
                jogador.id,
                jogador.apelido,
                jogador.robo,
                mao=[num(Cor.AZUL, 1) for _ in range(sobra)],
            )
        )
    partida.status = StatusPartida.FINALIZADA
    partida.vencedor_id = vencedor_id
    partida.iniciada_em = datetime(2026, 11, dia, 10, 0)
    partida.finalizada_em = datetime(2026, 11, dia, 10, 18)
    return partida


@pytest.fixture
def turma(jogadores):
    return [jogadores.salvar(Jogador(nome)) for nome in ("ana", "bia", "leo")]


class TestConsultarLobby:
    def test_separa_minhas_partidas_das_abertas(
        self, partidas, jogadores, gerador_codigo, relogio, turma
    ):
        ana, bia, leo = turma
        criar = CriarPartida(partidas, jogadores, gerador_codigo, relogio)
        minha = criar.executar(bia.id, "Minha")
        publica = criar.executar(ana.id, "Pública")
        criar.executar(leo.id, "Secreta", privada=True)

        lobby = ConsultarLobby(partidas).executar(bia.id)
        assert [p.id for p in lobby.minhas_ativas] == [minha.id]
        assert [p.id for p in lobby.abertas] == [publica.id]


class TestObterPartida:
    def test_devolve_a_partida_salva(self, partidas, jogadores):
        ana = jogadores.salvar(Jogador("ana", avatar=2))
        criada = CriarPartida(
            partidas, jogadores, GeradorCodigoFixo("K7Q2MX"), RelogioFixo()
        ).executar(ana.id, "Sala")
        partida = ObterPartida(partidas).executar(criada.id)
        assert partida == criada
        assert partida.participante(ana.id).avatar == 2

    def test_partida_inexistente(self, partidas):
        with pytest.raises(NaoEncontrado, match="Partida não encontrada"):
            ObterPartida(partidas).executar(999)


class TestConsultarHistorico:
    @pytest.fixture
    def historico(self, partidas, jogadores, turma):
        ana, bia, leo = turma
        robo = jogadores.salvar(Jogador("robo_1", robo=True))
        partidas.salvar(
            partida_finalizada("A", [(bia, 0), (ana, 3)], bia.id, 1)
        )
        partidas.salvar(
            partida_finalizada("B", [(bia, 2), (leo, 0), (ana, 5)], leo.id, 2)
        )
        partidas.salvar(
            partida_finalizada("C", [(leo, 0), (ana, 1)], leo.id, 3)
        )
        partidas.salvar(
            partida_finalizada("D", [(robo, 0), (bia, 4)], robo.id, 4)
        )
        return ConsultarHistorico(partidas, jogadores)

    def test_resume_as_partidas_do_jogador(self, historico, turma):
        bia = turma[1]
        resultado = historico.executar(bia.id)
        assert resultado.jogadas == 3
        assert resultado.vitorias == 1
        assert resultado.taxa_vitoria == 33
        assert [r.nome for r in resultado.partidas] == [
            "Sala D",
            "Sala B",
            "Sala A",
        ]
        assert [r.posicao for r in resultado.partidas] == [2, 2, 1]
        assert resultado.partidas[0].duracao_min == 18

    def test_ranking_ignora_robos(self, historico, turma):
        resultado = historico.executar(turma[1].id)
        assert resultado.ranking == [("leo", 2), ("bia", 1)]
        assert resultado.posicao_no_ranking == 2

    @pytest.mark.parametrize(
        "filtro, esperado", [("vitorias", 1), ("derrotas", 2), ("xyz", 3)]
    )
    def test_filtro(self, historico, turma, filtro, esperado):
        resultado = historico.executar(turma[1].id, filtro)
        assert len(resultado.partidas) == esperado
        assert resultado.jogadas == 3

    def test_jogador_sem_partidas(self, partidas, jogadores):
        novo = jogadores.salvar(Jogador("novato"))
        resultado = ConsultarHistorico(partidas, jogadores).executar(novo.id)
        assert resultado.jogadas == 0
        assert resultado.taxa_vitoria == 0
        assert resultado.posicao_no_ranking is None

    def test_jogador_inexistente(self, partidas, jogadores):
        with pytest.raises(NaoEncontrado):
            ConsultarHistorico(partidas, jogadores).executar(404)
