"""HU4 e HU5: jogar, comprar, avisar Duno! e a vez dos robôs."""

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import ForaDaVez, JogadaInvalida
from domain.partida import StatusPartida
from domain.regras import RegrasDaCasa
from domain.robo import EstrategiaRoboSimples
from tests.fabricas import acao, curinga, num, partida_em_andamento
from tests.fakes import RelogioFixo
from use_cases.avisar_duno import AvisarDuno
from use_cases.comprar_carta import ComprarCarta
from use_cases.executar_jogadas_dos_robos import ExecutarJogadasDosRobos
from use_cases.jogar_carta import JogarCarta

AZUL_5 = num(Cor.AZUL, 5)


@pytest.fixture
def salvar(partidas):
    def _salvar(partida):
        return partidas.salvar(partida)

    return _salvar


class TestJogarCarta:
    def test_jogada_valida_e_persistida(self, partidas, embaralhador, salvar):
        carta = num(Cor.AZUL, 3)
        partida = salvar(
            partida_em_andamento(
                [
                    [carta, num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
                    [num(Cor.AZUL, 9)],
                ],
                AZUL_5,
            )
        )
        JogarCarta(partidas, embaralhador, RelogioFixo()).executar(
            1, partida.id, carta.id
        )
        salva = partidas.buscar_por_id(partida.id)
        assert salva.topo == carta
        assert salva.vez == 1

    def test_jogada_invalida_nao_salva_nada(
        self, partidas, embaralhador, salvar
    ):
        carta = num(Cor.VERMELHO, 1)
        partida = salvar(
            partida_em_andamento(
                [[carta, num(Cor.VERDE, 2)], [num(Cor.AZUL, 9)]], AZUL_5
            )
        )
        salvamentos = partidas.salvamentos
        with pytest.raises(JogadaInvalida):
            JogarCarta(partidas, embaralhador, RelogioFixo()).executar(
                1, partida.id, carta.id
            )
        assert partidas.salvamentos == salvamentos
        assert partidas.buscar_por_id(partida.id).topo == AZUL_5

    def test_curinga_recebe_a_cor_como_texto(
        self, partidas, embaralhador, salvar
    ):
        coringa = curinga()
        partida = salvar(
            partida_em_andamento(
                [
                    [coringa, num(Cor.AZUL, 1), num(Cor.AZUL, 2)],
                    [num(Cor.AZUL, 9)],
                ],
                AZUL_5,
            )
        )
        JogarCarta(partidas, embaralhador, RelogioFixo()).executar(
            1, partida.id, coringa.id, "verde"
        )
        assert partidas.buscar_por_id(partida.id).cor_atual is Cor.VERDE

    def test_cor_desconhecida(self, partidas, embaralhador, salvar):
        coringa = curinga()
        partida = salvar(partida_em_andamento([[coringa], []], AZUL_5))
        with pytest.raises(JogadaInvalida, match="roxo"):
            JogarCarta(partidas, embaralhador, RelogioFixo()).executar(
                1, partida.id, coringa.id, "roxo"
            )

    def test_ultima_carta_finaliza_a_partida(
        self, partidas, embaralhador, salvar
    ):
        carta = num(Cor.AZUL, 7)
        partida = salvar(
            partida_em_andamento([[carta], [num(Cor.AZUL, 9)]], AZUL_5)
        )
        JogarCarta(partidas, embaralhador, RelogioFixo()).executar(
            1, partida.id, carta.id
        )
        salva = partidas.buscar_por_id(partida.id)
        assert salva.status is StatusPartida.FINALIZADA
        assert salva.vencedor_id == 1


class TestComprarCarta:
    def test_compra_e_passa_a_vez(self, partidas, embaralhador, salvar):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5
            )
        )
        comprar = ComprarCarta(partidas, embaralhador, RelogioFixo())
        comprar.executar(1, partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert len(salva.participantes[0].mao) == 2
        assert salva.vez == 1

    def test_fora_da_vez(self, partidas, embaralhador, salvar):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5
            )
        )
        with pytest.raises(ForaDaVez):
            ComprarCarta(partidas, embaralhador, RelogioFixo()).executar(
                2, partida.id
            )


class TestAvisarDuno:
    def test_aviso_fica_salvo(self, partidas, salvar):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.AZUL, 1), num(Cor.AZUL, 2)], [num(Cor.VERDE, 2)]],
                AZUL_5,
            )
        )
        AvisarDuno(partidas).executar(1, partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert salva.participantes[0].avisou_duno is True
        assert salva.lances[-1].texto == "jogador1 avisou Duno!"


class TestJogadasDosRobos:
    def _executar(self, partidas, embaralhador, partida_id):
        caso = ExecutarJogadasDosRobos(
            partidas, embaralhador, EstrategiaRoboSimples(), RelogioFixo()
        )
        return caso.executar(partida_id)

    def test_robos_jogam_ate_chegar_a_vez_de_um_humano(
        self, partidas, embaralhador, salvar
    ):
        partida = salvar(
            partida_em_andamento(
                [
                    [num(Cor.VERDE, 1)],
                    [num(Cor.AZUL, 1), num(Cor.AZUL, 2), num(Cor.AZUL, 3)],
                    [num(Cor.AZUL, 4), num(Cor.AZUL, 6), num(Cor.AZUL, 7)],
                ],
                AZUL_5,
                vez=1,
                robos=(2, 3),
            )
        )
        resultado = self._executar(partidas, embaralhador, partida.id)
        assert resultado.vez == 0
        assert len(resultado.participantes[1].mao) == 2
        assert len(resultado.participantes[2].mao) == 2
        assert partidas.buscar_por_id(partida.id).vez == 0

    def test_robo_sem_jogada_compra(self, partidas, embaralhador, salvar):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.VERMELHO, 1)]],
                AZUL_5,
                vez=1,
                robos=(2,),
            )
        )
        resultado = self._executar(partidas, embaralhador, partida.id)
        assert len(resultado.participantes[1].mao) == 2
        assert resultado.vez == 0

    def test_robo_avisa_duno_antes_da_penultima(
        self, partidas, embaralhador, salvar
    ):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.AZUL, 1), num(Cor.VERDE, 2)]],
                AZUL_5,
                vez=1,
                robos=(2,),
            )
        )
        resultado = self._executar(partidas, embaralhador, partida.id)
        robo = resultado.participantes[1]
        assert len(robo.mao) == 1
        assert robo.avisou_duno is True

    def test_vez_de_humano_nao_salva_nada(
        self, partidas, embaralhador, salvar
    ):
        partida = salvar(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.AZUL, 1)]], AZUL_5, robos=(2,)
            )
        )
        salvamentos = partidas.salvamentos
        self._executar(partidas, embaralhador, partida.id)
        assert partidas.salvamentos == salvamentos


class TestRoboComAcumulo:
    """F04: o robô responde à compra acumulada quando pode."""

    def _mesa_da_casa(self, maos, vez):
        topo = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        partida = partida_em_andamento(maos, topo, vez=vez, robos=(2,))
        partida.regras = RegrasDaCasa()
        partida.compra_acumulada = 2
        partida.quem_passou_compra = 0
        return partida

    def test_robo_responde_com_mais_dois(self, partidas, embaralhador):
        resposta = acao(TipoCarta.MAIS_DOIS, Cor.VERDE)
        partida = partidas.salvar(
            self._mesa_da_casa(
                [
                    [num(Cor.AMARELO, 1), num(Cor.AMARELO, 2)],
                    [resposta, num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
                ],
                vez=1,
            )
        )
        ExecutarJogadasDosRobos(
            partidas, embaralhador, EstrategiaRoboSimples(), RelogioFixo()
        ).executar(partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert salva.topo == resposta
        assert salva.compra_acumulada == 4
        assert salva.vez == 0

    def test_robo_sem_resposta_compra_o_total(self, partidas, embaralhador):
        partida = partidas.salvar(
            self._mesa_da_casa(
                [
                    [num(Cor.AMARELO, 1), num(Cor.AMARELO, 2)],
                    [num(Cor.AZUL, 1), num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
                ],
                vez=1,
            )
        )
        ExecutarJogadasDosRobos(
            partidas, embaralhador, EstrategiaRoboSimples(), RelogioFixo()
        ).executar(partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert len(salva.participantes[1].mao) == 3 + 2
        assert salva.compra_acumulada == 0
        assert salva.vez == 0
