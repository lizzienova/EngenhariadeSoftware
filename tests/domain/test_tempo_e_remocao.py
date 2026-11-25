"""HU9: tempo da vez, remoção por ausência e remoção pelo anfitrião."""

from datetime import datetime, timedelta

import pytest

from domain.carta import Cor, TipoCarta
from domain.excecoes import EstadoInvalido
from domain.jogador import Jogador
from domain.partida import MotivoRemocao, Partida, StatusPartida
from domain.regras import RegrasDaCasa
from tests.fabricas import acao, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

T0 = datetime(2026, 11, 25, 15, 0)
AZUL_5 = num(Cor.AZUL, 5)


def depois(segundos):
    return T0 + timedelta(seconds=segundos)


@pytest.fixture
def emb():
    return EmbaralhadorQueNaoEmbaralha()


def tres_jogadores(**kwargs):
    return partida_em_andamento(
        [
            [num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
            [num(Cor.VERDE, 3), num(Cor.VERDE, 4)],
            [num(Cor.VERDE, 6), num(Cor.VERDE, 7)],
        ],
        AZUL_5,
        **kwargs,
    )


def cronometrada(partida):
    partida.cronometrar_vez(T0)
    return partida


class TestTempoDaVez:
    def test_padrao_e_30_segundos_e_3_faltas(self):
        regras = RegrasDaCasa()
        assert regras.tempo_da_vez == timedelta(seconds=30)
        assert regras.faltas_para_remover == 3

    def test_sem_marcar_o_inicio_nao_ha_contagem(self, emb):
        partida = tres_jogadores()
        assert partida.segundos_restantes_da_vez(depois(999)) is None
        assert not partida.estourar_tempo_da_vez(depois(999), emb)

    def test_contagem_regressiva(self):
        partida = cronometrada(tres_jogadores())
        assert partida.segundos_restantes_da_vez(T0) == 30
        assert partida.segundos_restantes_da_vez(depois(10)) == 20
        assert partida.segundos_restantes_da_vez(depois(29.5)) == 1
        assert partida.segundos_restantes_da_vez(depois(45)) == 0

    def test_cronometrar_nao_reinicia_a_vez_em_andamento(self):
        partida = cronometrada(tres_jogadores())
        assert not partida.cronometrar_vez(depois(10))
        assert partida.vez_desde == T0

    def test_antes_do_tempo_nada_muda(self, emb):
        partida = cronometrada(tres_jogadores())
        assert not partida.estourar_tempo_da_vez(depois(29.5), emb)
        assert partida.vez == 0

    def test_tempo_esgotado_compra_uma_e_passa_a_vez(self, emb):
        partida = cronometrada(tres_jogadores())
        assert partida.estourar_tempo_da_vez(depois(30), emb)
        atrasado = partida.participantes[0]
        assert len(atrasado.mao) == 3
        assert atrasado.faltas_seguidas == 1
        assert partida.vez == 1
        assert "jogador1 não jogou em 30 s e perdeu a vez" in [
            lance.texto for lance in partida.lances
        ]
        # A vez do próximo começa a contar agora.
        assert partida.vez_desde == depois(30)

    def test_com_compra_acumulada_compra_o_total(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.compra_acumulada = 4
        partida.quem_passou_compra = 2
        partida.estourar_tempo_da_vez(depois(31), emb)
        assert len(partida.participantes[0].mao) == 6
        assert partida.compra_acumulada == 0

    def test_robo_na_vez_nao_tem_contagem(self, emb):
        partida = cronometrada(tres_jogadores(robos=(1,)))
        assert partida.segundos_restantes_da_vez(depois(60)) is None
        assert not partida.estourar_tempo_da_vez(depois(60), emb)

    def test_janela_do_nove_pausa_a_contagem(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.janela_nove_aberta = True
        assert partida.segundos_restantes_da_vez(depois(60)) is None
        assert not partida.estourar_tempo_da_vez(depois(60), emb)

    def test_jogada_com_horario_marca_o_inicio_da_vez_seguinte(self, emb):
        partida = cronometrada(tres_jogadores())
        carta = partida.participantes[0].mao[0]
        partida.descarte = [num(Cor.VERDE, 9)]
        partida.cor_atual = Cor.VERDE
        partida.jogar_carta(1, carta.id, emb, agora=depois(12))
        assert partida.vez == 1
        assert partida.vez_desde == depois(12)
        assert partida.segundos_restantes_da_vez(depois(12)) == 30

    def test_comprar_com_horario_marca_o_inicio_da_vez_seguinte(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.comprar_carta(1, emb, depois(8))
        assert partida.vez_desde == depois(8)

    def test_fechar_a_janela_do_nove_reinicia_a_vez(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.regras = RegrasDaCasa()
        partida.descarte = [num(Cor.VERDE, 5)]
        partida.cor_atual = Cor.VERDE
        nove = num(Cor.VERDE, 9)
        partida.participantes[0].mao.append(nove)
        partida.jogar_carta(1, nove.id, emb, agora=depois(3))
        assert partida.janela_nove_aberta
        assert partida.resolver_janela_do_nove(depois(8), emb)
        assert partida.vez_desde == depois(8)

    def test_jogar_na_propria_vez_zera_as_faltas(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.participantes[0].faltas_seguidas = 2
        partida.comprar_carta(1, emb, depois(5))
        assert partida.participantes[0].faltas_seguidas == 0

    def test_bater_na_mesa_zera_as_faltas(self, emb):
        partida = tres_jogadores()
        partida.janela_nove_aberta = True
        partida.participantes[1].faltas_seguidas = 2
        partida.bater_na_mesa(2, emb)
        assert partida.participantes[1].faltas_seguidas == 0


class TestRemocaoPorAusencia:
    def test_terceira_falta_seguida_tira_da_partida(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.participantes[0].faltas_seguidas = 2
        monte_antes = len(partida.monte)
        partida.estourar_tempo_da_vez(depois(30), emb)
        assert not partida.tem_jogador(1)
        assert partida.motivo_da_remocao(1) is MotivoRemocao.AUSENCIA
        # Sai 1 carta na compra e voltam as 3 da mão (2 + a comprada).
        assert len(partida.monte) == monte_antes - 1 + 3
        assert partida.participante_da_vez.jogador_id == 2
        assert partida.status is StatusPartida.EM_ANDAMENTO

    def test_ausente_anfitriao_passa_o_cargo(self, emb):
        partida = cronometrada(tres_jogadores())
        partida.participantes[0].faltas_seguidas = 2
        partida.estourar_tempo_da_vez(depois(30), emb)
        assert partida.anfitriao_id == 2

    def test_com_dois_jogadores_o_outro_vence(self, emb):
        partida = cronometrada(
            partida_em_andamento(
                [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5
            )
        )
        partida.participantes[0].faltas_seguidas = 2
        partida.estourar_tempo_da_vez(depois(30), emb)
        assert partida.status is StatusPartida.FINALIZADA
        assert partida.vencedor_id == 2
        assert partida.finalizada_em == depois(30)

    def test_se_so_sobram_robos_vence_quem_tem_menos_cartas(self, emb):
        partida = cronometrada(
            partida_em_andamento(
                [
                    [num(Cor.VERDE, 1)],
                    [num(Cor.VERDE, 2), num(Cor.VERDE, 3)],
                    [num(Cor.VERDE, 4)],
                ],
                AZUL_5,
                robos=(2, 3),
            )
        )
        partida.participantes[0].faltas_seguidas = 2
        partida.estourar_tempo_da_vez(depois(30), emb)
        assert partida.status is StatusPartida.FINALIZADA
        assert partida.vencedor_id == 3


class TestExpulsarNaSalaDeEspera:
    def sala(self):
        partida = Partida(codigo="SALA01", nome="Sala", anfitriao_id=1)
        partida.adicionar_jogador(Jogador("dono", id=1))
        partida.adicionar_jogador(Jogador("bia", id=2))
        return partida

    def test_anfitriao_remove_e_a_pessoa_nao_volta(self, emb):
        partida = self.sala()
        partida.expulsar(1, 2, emb)
        assert not partida.tem_jogador(2)
        assert partida.motivo_da_remocao(2) is MotivoRemocao.ANFITRIAO
        with pytest.raises(EstadoInvalido, match="removido desta sala"):
            partida.adicionar_jogador(Jogador("bia", id=2))

    def test_robo_removido_pode_voltar(self, emb):
        partida = self.sala()
        partida.adicionar_jogador(Jogador("robo_1", robo=True, id=3))
        partida.expulsar(1, 3, emb)
        partida.adicionar_jogador(Jogador("robo_1", robo=True, id=3))
        assert partida.tem_jogador(3)

    def test_so_o_anfitriao_remove(self, emb):
        with pytest.raises(EstadoInvalido, match="Só o anfitrião"):
            self.sala().expulsar(2, 1, emb)

    def test_nao_remove_a_si_mesmo(self, emb):
        with pytest.raises(EstadoInvalido, match="a si mesmo"):
            self.sala().expulsar(1, 1, emb)

    def test_alvo_precisa_estar_na_sala(self, emb):
        with pytest.raises(EstadoInvalido, match="não está na sala"):
            self.sala().expulsar(1, 99, emb)

    def test_partida_terminada_nao_remove(self, emb):
        partida = self.sala()
        partida.status = StatusPartida.FINALIZADA
        with pytest.raises(EstadoInvalido, match="já terminou"):
            partida.expulsar(1, 2, emb)


class TestExpulsarNaMesa:
    def test_quem_sai_antes_da_vez_nao_muda_quem_joga(self, emb):
        partida = tres_jogadores(vez=2)
        partida.expulsar(1, 2, emb)
        assert partida.participante_da_vez.jogador_id == 3

    def test_quem_estava_na_vez_passa_para_o_seguinte(self, emb):
        partida = tres_jogadores(vez=1)
        partida.expulsar(1, 2, emb, T0)
        assert partida.participante_da_vez.jogador_id == 3
        assert partida.vez_desde == T0

    def test_no_sentido_anti_horario_passa_para_o_anterior(self, emb):
        partida = tres_jogadores(vez=1)
        partida.sentido = -1
        partida.expulsar(1, 2, emb)
        assert partida.participante_da_vez.jogador_id == 1

    def test_ultimo_da_mesa_na_vez_volta_ao_primeiro(self, emb):
        partida = tres_jogadores(vez=2)
        partida.expulsar(1, 3, emb)
        assert partida.participante_da_vez.jogador_id == 1

    def test_cartas_voltam_para_o_fundo_do_monte(self, emb):
        partida = tres_jogadores()
        mao = list(partida.participantes[1].mao)
        partida.expulsar(1, 2, emb)
        assert partida.monte[: len(mao)] == mao

    def test_compra_acumulada_de_quem_saiu_e_cancelada(self, emb):
        partida = tres_jogadores(vez=1)
        partida.compra_acumulada = 6
        partida.quem_passou_compra = 0
        partida.expulsar(1, 2, emb)
        assert partida.compra_acumulada == 0
        assert partida.quem_passou_compra is None

    def test_se_quem_passou_a_compra_sai_o_inverter_vai_ao_anterior(
        self, emb
    ):
        partida = tres_jogadores(vez=2)
        partida.compra_acumulada = 2
        partida.quem_passou_compra = 1
        partida.expulsar(1, 2, emb)
        assert partida.vez == 1
        assert partida.quem_passou_compra == 0

    def test_indice_de_quem_passou_a_compra_e_corrigido(self, emb):
        partida = partida_em_andamento(
            [[num(Cor.VERDE, n)] for n in range(1, 5)], AZUL_5, vez=3
        )
        partida.compra_acumulada = 2
        partida.quem_passou_compra = 2
        partida.expulsar(1, 2, emb)
        assert partida.vez == 2
        assert partida.quem_passou_compra == 1

    def test_com_dois_jogadores_o_anfitriao_vence(self, emb):
        partida = partida_em_andamento(
            [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5
        )
        partida.expulsar(1, 2, emb)
        assert partida.status is StatusPartida.FINALIZADA
        assert partida.vencedor_id == 1

    def test_janela_do_nove_fecha_se_so_faltava_quem_saiu(self, emb):
        partida = tres_jogadores()
        partida.regras = RegrasDaCasa()
        partida.janela_nove_aberta = True
        partida.bateram = [1, 2]
        partida.expulsar(1, 3, emb)
        assert not partida.janela_nove_aberta
        # Todos que ficaram bateram: o último a bater compra 1.
        assert len(partida.participantes[1].mao) == 3

    def test_quem_saiu_some_da_lista_de_quem_bateu(self, emb):
        partida = tres_jogadores()
        partida.janela_nove_aberta = True
        partida.bateram = [2]
        partida.expulsar(1, 2, emb)
        assert partida.janela_nove_aberta
        assert partida.bateram == []

    def test_carta_de_acao_pendente_nao_quebra_a_mesa(self, emb):
        partida = tres_jogadores(vez=1)
        partida.descarte = [acao(TipoCarta.MAIS_DOIS, Cor.AZUL)]
        partida.expulsar(1, 2, emb)
        assert partida.participante_da_vez.jogador_id == 3
