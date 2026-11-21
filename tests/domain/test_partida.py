from datetime import datetime, timedelta

import pytest

from domain.baralho import Embaralhador
from domain.carta import Cor, TipoCarta
from domain.excecoes import EstadoInvalido, ForaDaVez, JogadaInvalida
from domain.jogador import Jogador
from domain.partida import Partida, StatusPartida
from tests.fabricas import acao, curinga, num, partida_em_andamento
from tests.fakes import EmbaralhadorQueNaoEmbaralha

EMB = EmbaralhadorQueNaoEmbaralha()
AZUL_5 = num(Cor.AZUL, 5)


class EmbaralhadorComProximas(Embaralhador):
    """Põe uma carta de cada tipo pedido logo depois das cartas que serão
    distribuídas, na ordem em que serão viradas."""

    def __init__(self, tipos, distribuidas):
        self._tipos = tipos
        self._distribuidas = distribuidas
        self.movidas = set()

    def embaralhar(self, cartas):
        escolhidas = []
        for tipo in self._tipos:
            carta = next(c for c in cartas if c.tipo is tipo)
            cartas.remove(carta)
            escolhidas.append(carta)
        self.movidas = {c.id for c in escolhidas}
        corte = len(cartas) - self._distribuidas
        cartas[corte:corte] = list(reversed(escolhidas))


def sala(max_jogadores=4, *apelidos):
    partida = Partida(
        codigo="K7Q2", nome="Sala", anfitriao_id=1, max_jogadores=max_jogadores
    )
    for indice, apelido in enumerate(apelidos, start=1):
        partida.adicionar_jogador(Jogador(apelido, id=indice))
    return partida


class TestSalaDeEspera:
    def test_nome_vazio_e_recusado(self):
        with pytest.raises(EstadoInvalido):
            Partida(codigo="X", nome="  ", anfitriao_id=1)

    def test_limite_de_jogadores_fora_da_regra(self):
        with pytest.raises(EstadoInvalido):
            Partida(codigo="X", nome="Sala", anfitriao_id=1, max_jogadores=11)

    def test_aceita_ate_dez_jogadores(self):
        apelidos = [f"jog{n}" for n in range(1, 11)]
        partida = sala(10, *apelidos)
        assert len(partida.participantes) == 10

    def test_sala_cheia_recusa_novo_jogador(self):
        partida = sala(2, "ana", "bia")
        with pytest.raises(EstadoInvalido, match="^Sala cheia$"):
            partida.adicionar_jogador(Jogador("carol", id=3))

    def test_entrar_duas_vezes_nao_duplica(self):
        partida = sala(4, "ana")
        partida.adicionar_jogador(Jogador("ana", id=1))
        assert len(partida.participantes) == 1

    def test_anfitriao_que_sai_passa_o_posto(self):
        partida = sala(4, "ana", "bia")
        partida.remover_jogador(1)
        assert partida.anfitriao_id == 2


CRIADA = datetime(2026, 11, 21, 10, 0)


class TestExpiracao:
    def _sala(self):
        partida = sala(4, "ana", "bia")
        partida.criada_em = CRIADA
        return partida

    def test_29_minutos_nao_expira(self):
        partida = self._sala()
        assert not partida.expirada(CRIADA + timedelta(minutes=29))
        assert not partida.expirar(CRIADA + timedelta(minutes=29))
        assert partida.status is StatusPartida.AGUARDANDO

    def test_30_minutos_expira(self):
        partida = self._sala()
        agora = CRIADA + timedelta(minutes=30)
        assert partida.expirar(agora)
        assert partida.status is StatusPartida.EXPIRADA
        assert partida.finalizada_em == agora
        assert "expirou" in partida.lances[-1].texto

    def test_partida_iniciada_nunca_expira(self):
        partida = self._sala()
        partida.iniciar(1, EMB, CRIADA + timedelta(minutes=10))
        assert not partida.expirada(CRIADA + timedelta(hours=5))

    def test_sem_horario_de_criacao_nao_expira(self):
        partida = sala(4, "ana")
        assert not partida.expirada(CRIADA + timedelta(days=1))

    def test_sala_expirada_nao_aceita_jogador_nem_inicia(self):
        partida = self._sala()
        partida.expirar(CRIADA + timedelta(minutes=30))
        with pytest.raises(EstadoInvalido, match="expirou"):
            partida.adicionar_jogador(Jogador("carol", id=3))
        with pytest.raises(EstadoInvalido, match="expirou"):
            partida.iniciar(1, EMB)


class TestHorarios:
    def test_iniciar_e_vencer_registram_o_horario_recebido(self):
        partida = sala(4, "ana", "bia")
        inicio = datetime(2026, 11, 21, 10, 5)
        partida.iniciar(1, EMB, inicio)
        assert partida.iniciada_em == inicio

        ultima = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [[ultima], [num(Cor.VERDE, 1)]], AZUL_5
        )
        fim = datetime(2026, 11, 21, 10, 20)
        partida.jogar_carta(1, ultima.id, EMB, agora=fim)
        assert partida.finalizada_em == fim

    def test_sem_horario_o_dominio_nao_inventa_um(self):
        partida = sala(4, "ana", "bia")
        partida.iniciar(1, EMB)
        assert partida.iniciada_em is None


class TestIniciar:
    def test_so_o_anfitriao_inicia(self):
        partida = sala(4, "ana", "bia")
        with pytest.raises(EstadoInvalido, match="anfitrião"):
            partida.iniciar(2, EMB)

    def test_precisa_de_dois_jogadores(self):
        partida = sala(4, "ana")
        with pytest.raises(EstadoInvalido, match="pelo menos 2"):
            partida.iniciar(1, EMB)

    def test_distribui_sete_cartas_e_vira_a_primeira_carta(self):
        partida = sala(4, "ana", "bia")
        partida.iniciar(1, EMB)
        assert partida.status is StatusPartida.EM_ANDAMENTO
        assert [len(p.mao) for p in partida.participantes] == [7, 7]
        assert not partida.topo.eh_curinga
        assert partida.cor_atual is partida.topo.cor

    @pytest.mark.parametrize("jogadores", [2, 10])
    def test_monte_tem_216_menos_maos_menos_a_primeira_carta(
        self, jogadores
    ):
        apelidos = [f"jog{n}" for n in range(1, jogadores + 1)]
        partida = sala(jogadores, *apelidos)
        partida.iniciar(1, EMB)
        assert len(partida.monte) == 216 - 7 * jogadores - 1

    def test_curinga_e_mais_quatro_viram_e_voltam_ao_fundo_do_monte(self):
        partida = sala(4, "ana", "bia")
        embaralhador = EmbaralhadorComProximas(
            [TipoCarta.CURINGA, TipoCarta.CURINGA_MAIS_QUATRO],
            distribuidas=14,
        )
        partida.iniciar(1, embaralhador)
        assert not partida.topo.eh_curinga
        assert {c.id for c in partida.monte[:2]} == embaralhador.movidas
        assert len(partida.monte) == 216 - 14 - 1

    def test_primeira_carta_de_acao_vale_sem_aplicar_o_efeito(self):
        partida = sala(4, "ana", "bia")
        embaralhador = EmbaralhadorComProximas(
            [TipoCarta.MAIS_DOIS], distribuidas=14
        )
        partida.iniciar(1, embaralhador)
        assert partida.topo.tipo is TipoCarta.MAIS_DOIS
        assert partida.vez == 0
        assert [len(p.mao) for p in partida.participantes] == [7, 7]

    def test_quem_comeca_e_o_indice_recebido_na_ordem_de_entrada(self):
        partida = sala(4, "ana", "bia", "carol")
        partida.iniciar(1, EMB, primeiro=2)
        assert [p.apelido for p in partida.participantes] == [
            "ana",
            "bia",
            "carol",
        ]
        assert partida.participante_da_vez.apelido == "carol"
        assert partida.lances[-1].texto == "carol começa jogando"

    @pytest.mark.parametrize("primeiro", [-1, 2])
    def test_jogador_inicial_fora_da_mesa(self, primeiro):
        partida = sala(4, "ana", "bia")
        with pytest.raises(EstadoInvalido, match="fora da mesa"):
            partida.iniciar(1, EMB, primeiro=primeiro)
        assert partida.status is StatusPartida.AGUARDANDO

    def test_nao_aceita_jogador_depois_de_iniciada(self):
        partida = sala(4, "ana", "bia")
        partida.iniciar(1, EMB)
        with pytest.raises(EstadoInvalido):
            partida.adicionar_jogador(Jogador("carol", id=3))


class TestJogarCarta:
    def test_jogada_valida_vai_para_o_descarte_e_passa_a_vez(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [
                [carta, num(Cor.VERDE, 1), num(Cor.VERDE, 2)],
                [num(Cor.VERDE, 9)],
            ],
            AZUL_5,
        )
        partida.jogar_carta(1, carta.id, EMB)
        assert partida.topo is carta
        assert len(partida.participantes[0].mao) == 2
        assert partida.vez == 1

    def test_carta_que_nao_combina_e_recusada(self):
        carta = num(Cor.VERMELHO, 1)
        partida = partida_em_andamento([[carta, num(Cor.AZUL, 2)], []], AZUL_5)
        with pytest.raises(JogadaInvalida, match="não combina"):
            partida.jogar_carta(1, carta.id, EMB)
        assert carta in partida.participantes[0].mao

    def test_fora_da_vez(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento([[num(Cor.AZUL, 1)], [carta]], AZUL_5)
        with pytest.raises(ForaDaVez, match="jogador1"):
            partida.jogar_carta(2, carta.id, EMB)

    def test_carta_que_nao_esta_na_mao(self):
        partida = partida_em_andamento([[num(Cor.AZUL, 1)], []], AZUL_5)
        with pytest.raises(JogadaInvalida, match="não está na sua mão"):
            partida.jogar_carta(1, 99999, EMB)

    def test_curinga_exige_e_define_a_cor(self):
        coringa = curinga()
        partida = partida_em_andamento(
            [
                [coringa, num(Cor.AZUL, 1), num(Cor.AZUL, 2)],
                [num(Cor.AZUL, 9)],
            ],
            AZUL_5,
        )
        with pytest.raises(JogadaInvalida, match="cor"):
            partida.jogar_carta(1, coringa.id, EMB)
        partida.jogar_carta(1, coringa.id, EMB, Cor.VERDE)
        assert partida.cor_atual is Cor.VERDE


class TestEfeitos:
    def _tres_jogadores(self, carta):
        return partida_em_andamento(
            [
                [carta, num(Cor.AZUL, 1), num(Cor.AZUL, 2)],
                [num(Cor.VERDE, 1)],
                [num(Cor.VERDE, 2)],
            ],
            AZUL_5,
        )

    def test_pular_faz_o_proximo_perder_a_vez(self):
        carta = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = self._tres_jogadores(carta)
        partida.jogar_carta(1, carta.id, EMB)
        assert partida.vez == 2

    def test_inverter_muda_o_sentido(self):
        carta = acao(TipoCarta.INVERTER, Cor.AZUL)
        partida = self._tres_jogadores(carta)
        partida.jogar_carta(1, carta.id, EMB)
        assert partida.sentido == -1
        assert partida.vez == 2

    def test_inverter_com_dois_jogadores_funciona_como_pular(self):
        carta = acao(TipoCarta.INVERTER, Cor.AZUL)
        partida = partida_em_andamento(
            [[carta, num(Cor.AZUL, 1), num(Cor.AZUL, 2)], [num(Cor.VERDE, 1)]],
            AZUL_5,
        )
        partida.jogar_carta(1, carta.id, EMB)
        assert partida.vez == 0

    def test_mais_dois_faz_o_proximo_comprar_e_perder_a_vez(self):
        carta = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        partida = self._tres_jogadores(carta)
        partida.jogar_carta(1, carta.id, EMB)
        assert len(partida.participantes[1].mao) == 3
        assert partida.vez == 2

    def test_curinga_mais_quatro(self):
        carta = acao(TipoCarta.CURINGA_MAIS_QUATRO)
        partida = self._tres_jogadores(carta)
        partida.jogar_carta(1, carta.id, EMB, Cor.AMARELO)
        assert len(partida.participantes[1].mao) == 5
        assert partida.cor_atual is Cor.AMARELO
        assert partida.vez == 2


class TestDuno:
    def test_esquecer_de_avisar_custa_duas_cartas(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [[carta, num(Cor.VERDE, 1)], [num(Cor.VERDE, 9)]], AZUL_5
        )
        partida.jogar_carta(1, carta.id, EMB)
        assert len(partida.participantes[0].mao) == 3
        assert "não avisou Duno!" in partida.lances[-1].texto

    def test_avisar_antes_de_jogar_a_penultima_evita_penalidade(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [[carta, num(Cor.VERDE, 1)], [num(Cor.VERDE, 9)]], AZUL_5
        )
        partida.avisar_duno(1)
        partida.jogar_carta(1, carta.id, EMB)
        assert len(partida.participantes[0].mao) == 1

    def test_avisar_com_muitas_cartas_e_recusado(self):
        partida = partida_em_andamento(
            [[num(Cor.AZUL, n) for n in range(3)], []], AZUL_5
        )
        with pytest.raises(JogadaInvalida, match="Você tem 3"):
            partida.avisar_duno(1)

    def test_comprar_carta_cancela_o_aviso(self):
        partida = partida_em_andamento(
            [[num(Cor.AZUL, 1)], [num(Cor.VERDE, 1)]], AZUL_5
        )
        partida.avisar_duno(1)
        partida.comprar_carta(1, EMB)
        assert partida.participantes[0].avisou_duno is False


class TestFimDeJogo:
    def test_jogar_a_ultima_carta_vence(self):
        carta = num(Cor.AZUL, 3)
        partida = partida_em_andamento(
            [[carta], [num(Cor.VERDE, 9), num(Cor.VERDE, 8)]], AZUL_5
        )
        partida.jogar_carta(1, carta.id, EMB, agora=CRIADA)
        assert partida.status is StatusPartida.FINALIZADA
        assert partida.vencedor_id == 1
        assert partida.classificacao()[0].jogador_id == 1
        assert partida.finalizada_em == CRIADA


class TestComprar:
    def test_comprar_pega_uma_carta_e_passa_a_vez(self):
        partida = partida_em_andamento(
            [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5
        )
        comprada = partida.comprar_carta(1, EMB)
        assert comprada in partida.participantes[0].mao
        assert partida.vez == 1

    def test_monte_vazio_reaproveita_o_descarte(self):
        partida = partida_em_andamento(
            [[num(Cor.VERDE, 1)], []], AZUL_5, monte=[]
        )
        antigas = [num(Cor.AMARELO, 1), num(Cor.AMARELO, 2)]
        partida.descarte = antigas + [AZUL_5]
        emb = EmbaralhadorQueNaoEmbaralha()
        partida.comprar_carta(1, emb)
        assert len(partida.participantes[0].mao) == 2
        assert partida.descarte == [AZUL_5]
        assert emb.chamadas == 1


class TestVersao:
    """EN01: a versão aumenta a cada mudança de estado."""

    def test_aumenta_ao_entrar_sair_iniciar_jogar_e_comprar(self):
        partida = sala(4)
        versoes = [partida.versao]
        partida.adicionar_jogador(Jogador("ana", id=1))
        versoes.append(partida.versao)
        partida.adicionar_jogador(Jogador("bia", id=2))
        partida.adicionar_jogador(Jogador("carol", id=3))
        partida.remover_jogador(3)
        versoes.append(partida.versao)
        partida.iniciar(1, EMB)
        versoes.append(partida.versao)
        da_vez = partida.participante_da_vez
        jogavel = next(iter(partida.cartas_jogaveis(da_vez.jogador_id)), None)
        if jogavel is None:
            partida.comprar_carta(da_vez.jogador_id, EMB)
        else:
            partida.jogar_carta(da_vez.jogador_id, jogavel, EMB)
        versoes.append(partida.versao)
        partida.comprar_carta(partida.participante_da_vez.jogador_id, EMB)
        versoes.append(partida.versao)
        assert versoes == sorted(set(versoes))

    def test_entrar_de_novo_nao_muda_a_versao(self):
        partida = sala(4, "ana")
        antes = partida.versao
        partida.adicionar_jogador(Jogador("ana", id=1))
        assert partida.versao == antes


class TestPresenca:
    """EN01: jogador sem sinal por 60 s é considerado desconectado."""

    INICIO = datetime(2026, 11, 21, 10, 0)

    def _mesa(self):
        partida = partida_em_andamento(
            [[num(Cor.AZUL, 1)], [num(Cor.AZUL, 2)], [num(Cor.AZUL, 3)]],
            AZUL_5,
            robos=(3,),
        )
        for jogador_id in (1, 2):
            partida.registrar_sinal(jogador_id, self.INICIO)
        return partida

    def test_59_segundos_sem_sinal_ainda_conectado(self):
        partida = self._mesa()
        agora = self.INICIO + timedelta(seconds=59)
        assert partida.marcar_desconectados(agora) == []

    def test_60_segundos_sem_sinal_desconecta_e_avisa_a_mesa(self):
        partida = self._mesa()
        partida.registrar_sinal(1, self.INICIO + timedelta(seconds=30))
        antes = partida.versao
        caidos = partida.marcar_desconectados(
            self.INICIO + timedelta(seconds=60)
        )
        assert [p.jogador_id for p in caidos] == [2]
        assert partida.participante(2).desconectado
        assert not partida.participante(1).desconectado
        assert partida.lances[-1].texto == "jogador2 perdeu a conexão"
        assert partida.versao > antes

    def test_robo_e_quem_nunca_deu_sinal_nao_sao_marcados(self):
        partida = partida_em_andamento(
            [[num(Cor.AZUL, 1)], [num(Cor.AZUL, 2)]], AZUL_5, robos=(2,)
        )
        assert partida.marcar_desconectados(self.INICIO) == []

    def test_quem_volta_e_desmarcado_e_a_mesa_ve(self):
        partida = self._mesa()
        partida.marcar_desconectados(self.INICIO + timedelta(minutes=2))
        antes = partida.versao
        assert partida.registrar_sinal(2, self.INICIO + timedelta(minutes=3))
        assert not partida.participante(2).desconectado
        assert partida.lances[-1].texto == "jogador2 voltou para a mesa"
        assert partida.versao > antes

    def test_sinal_comum_nao_muda_a_versao(self):
        partida = self._mesa()
        antes = partida.versao
        agora = self.INICIO + timedelta(seconds=5)
        assert not partida.registrar_sinal(1, agora)
        assert partida.versao == antes

    def test_partida_encerrada_nao_marca_ninguem(self):
        partida = self._mesa()
        partida.status = StatusPartida.FINALIZADA
        agora = self.INICIO + timedelta(minutes=5)
        assert partida.marcar_desconectados(agora) == []

    def test_quem_nao_esta_na_partida_nao_da_sinal(self):
        with pytest.raises(EstadoInvalido):
            self._mesa().registrar_sinal(99, self.INICIO)


class TestLacunasDaSprint2:
    """Etapa 7a: casos do backlog (H08 a H11) que ainda não tinham teste."""

    def test_h08_sem_monte_e_sem_descarte_para_repor_so_passa_a_vez(self):
        partida = partida_em_andamento(
            [[num(Cor.VERDE, 1)], [num(Cor.VERDE, 2)]], AZUL_5, monte=[]
        )
        assert partida.comprar_carta(1, EMB) is None
        assert len(partida.participantes[0].mao) == 1
        assert partida.vez == 1

    def test_h08_mais_dois_com_monte_acabando_reaproveita_o_descarte(self):
        carta = acao(TipoCarta.MAIS_DOIS, Cor.AZUL)
        partida = partida_em_andamento(
            [[carta, num(Cor.AZUL, 1)], [num(Cor.VERDE, 1)]],
            AZUL_5,
            monte=[num(Cor.AMARELO, 9)],
        )
        partida.descarte = [num(Cor.AMARELO, 1), num(Cor.AMARELO, 2), AZUL_5]
        partida.avisar_duno(1)
        partida.jogar_carta(1, carta.id, EMB)
        assert len(partida.participantes[1].mao) == 3
        assert partida.topo is carta

    def test_h09_pular_com_dois_jogadores_volta_para_quem_jogou(self):
        carta = acao(TipoCarta.PULAR, Cor.AZUL)
        partida = partida_em_andamento(
            [[carta, num(Cor.AZUL, 1), num(Cor.AZUL, 2)], [num(Cor.VERDE, 1)]],
            AZUL_5,
        )
        partida.jogar_carta(1, carta.id, EMB)
        assert partida.vez == 0

    def test_h09_depois_de_inverter_a_vez_segue_no_sentido_contrario(self):
        inverter = acao(TipoCarta.INVERTER, Cor.AZUL)
        do_terceiro = num(Cor.AZUL, 7)
        partida = partida_em_andamento(
            [
                [inverter, num(Cor.AZUL, 1), num(Cor.AZUL, 2)],
                [num(Cor.VERDE, 1), num(Cor.VERDE, 3)],
                [do_terceiro, num(Cor.VERDE, 2), num(Cor.VERDE, 4)],
            ],
            AZUL_5,
        )
        partida.jogar_carta(1, inverter.id, EMB)
        assert partida.vez == 2
        partida.jogar_carta(3, do_terceiro.id, EMB)
        assert partida.vez == 1

    def test_h10_mais_quatro_sem_escolher_a_cor_e_recusado(self):
        carta = acao(TipoCarta.CURINGA_MAIS_QUATRO)
        partida = partida_em_andamento(
            [[carta, num(Cor.AZUL, 1)], [num(Cor.VERDE, 1)]], AZUL_5
        )
        with pytest.raises(JogadaInvalida, match="Escolha a cor"):
            partida.jogar_carta(1, carta.id, EMB)
        assert carta in partida.participantes[0].mao
        assert partida.vez == 0

    def test_h11_avisar_com_duas_cartas_fora_da_vez_e_recusado(self):
        partida = partida_em_andamento(
            [[num(Cor.AZUL, 1)], [num(Cor.VERDE, 1), num(Cor.VERDE, 2)]],
            AZUL_5,
        )
        with pytest.raises(JogadaInvalida, match="Você tem 2"):
            partida.avisar_duno(2)

    def test_h11_avisar_fora_de_uma_partida_em_andamento(self):
        partida = sala(4, "ana", "bia")
        with pytest.raises(EstadoInvalido, match="não está em andamento"):
            partida.avisar_duno(1)
