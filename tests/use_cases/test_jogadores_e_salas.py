"""HU1, HU2 e HU3: entrar, criar/entrar em sala, robôs e iniciar."""

import pytest

from domain.excecoes import ErroDominio, EstadoInvalido
from domain.jogador import Jogador
from domain.partida import StatusPartida
from domain.regras import RegrasDaCasa
from tests.fakes import GeradorCodigoFixo, SorteadorFixo
from use_cases.adicionar_robo import AdicionarRobo
from use_cases.criar_partida import CriarPartida
from use_cases.criar_perfil import CriarPerfil
from use_cases.encerrar_salas_expiradas import EncerrarSalasExpiradas
from use_cases.entrar_na_partida import EntrarNaPartida, SairDaPartida
from use_cases.excecoes import NaoEncontrado
from use_cases.iniciar_partida import IniciarPartida


@pytest.fixture
def ana(jogadores):
    return jogadores.salvar(Jogador("ana"))


@pytest.fixture
def bia(jogadores):
    return jogadores.salvar(Jogador("bia"))


@pytest.fixture
def criar(partidas, jogadores, gerador_codigo, relogio):
    return CriarPartida(partidas, jogadores, gerador_codigo, relogio)


class TestCriarPerfil:
    def test_cria_perfil_com_apelido_e_avatar(self, jogadores):
        jogador = CriarPerfil(jogadores).executar("bia_cartas", avatar=5)
        salvo = jogadores.buscar_por_id(jogador.id)
        assert salvo.apelido == "bia_cartas"
        assert salvo.avatar == 5

    def test_sem_avatar_usa_o_primeiro(self, jogadores):
        assert CriarPerfil(jogadores).executar("bia").avatar == 0

    def test_apelido_repetido_cria_outro_perfil(self, jogadores, ana):
        jogador = CriarPerfil(jogadores).executar("ana")
        assert jogador.id != ana.id

    @pytest.mark.parametrize(
        "apelido, mensagem",
        [
            ("ab", "de 3 a 15 caracteres"),
            ("x" * 16, "de 3 a 15 caracteres"),
            ("a b", "letras sem acento"),
        ],
    )
    def test_apelido_invalido_nao_cria_perfil(
        self, jogadores, apelido, mensagem
    ):
        with pytest.raises(ErroDominio, match=mensagem):
            CriarPerfil(jogadores).executar(apelido)
        assert jogadores.buscar_por_id(1) is None

    def test_avatar_invalido_nao_cria_perfil(self, jogadores):
        with pytest.raises(ErroDominio):
            CriarPerfil(jogadores).executar("bia", avatar=12)
        assert jogadores.buscar_por_id(1) is None

    def test_apelido_de_robo_e_reservado(self, jogadores):
        with pytest.raises(ErroDominio, match="robôs"):
            CriarPerfil(jogadores).executar("robo_1")


class TestCriarPartida:
    def test_anfitriao_entra_na_sala_criada(self, criar, partidas, ana):
        partida = criar.executar(ana.id, "Duno da turma", 4)
        salva = partidas.buscar_por_id(partida.id)
        assert salva.codigo == "K7Q2MX"
        assert salva.anfitriao_id == ana.id
        assert salva.tem_jogador(ana.id)
        assert salva.status is StatusPartida.AGUARDANDO

    def test_usa_as_regras_escolhidas_no_container(
        self, partidas, jogadores, gerador_codigo, relogio, ana
    ):
        criar = CriarPartida(
            partidas, jogadores, gerador_codigo, relogio, RegrasDaCasa()
        )
        salva = partidas.buscar_por_id(criar.executar(ana.id, "Sala").id)
        assert salva.regras.acumula_compra

    def test_sem_regras_informadas_usa_as_classicas(self, criar, ana):
        assert not criar.executar(ana.id, "Sala").regras.acumula_compra

    def test_registra_o_horario_de_criacao(self, criar, relogio, ana):
        assert criar.executar(ana.id, "Sala").criada_em == relogio.agora()

    def test_aceita_ate_10_jogadores(self, criar, ana):
        assert criar.executar(ana.id, "Grande", 10).max_jogadores == 10
        with pytest.raises(EstadoInvalido, match="de 2 a 10"):
            criar.executar(ana.id, "Grande demais", 11)

    def test_jogador_inexistente(self, criar):
        with pytest.raises(NaoEncontrado):
            criar.executar(999, "Sala")

    def test_codigo_repetido_gera_outro(
        self, partidas, jogadores, relogio, ana
    ):
        gerador = GeradorCodigoFixo("AAAAAA", "AAAAAA", "BBBBBB")
        criar = CriarPartida(partidas, jogadores, gerador, relogio)
        criar.executar(ana.id, "Primeira")
        segunda = criar.executar(ana.id, "Segunda")
        assert segunda.codigo == "BBBBBB"


class TestEntrarESairDaSala:
    def test_entrar_pelo_codigo_ignora_maiusculas(
        self, criar, partidas, jogadores, ana, bia
    ):
        partida = criar.executar(ana.id, "Sala")
        EntrarNaPartida(partidas, jogadores).executar(bia.id, codigo="k7q2mx ")
        assert partidas.buscar_por_id(partida.id).tem_jogador(bia.id)

    def test_codigo_valido_entra_e_aparece_na_lista(
        self, criar, partidas, jogadores, ana, bia
    ):
        partida = criar.executar(ana.id, "Sala")
        EntrarNaPartida(partidas, jogadores).executar(
            bia.id, codigo=partida.codigo
        )
        apelidos = [
            p.apelido for p in partidas.buscar_por_id(partida.id).participantes
        ]
        assert apelidos == ["ana", "bia"]

    @pytest.mark.parametrize("codigo", ["ZZZZZZ", "", "   "])
    def test_codigo_inexistente(self, partidas, jogadores, bia, codigo):
        with pytest.raises(NaoEncontrado) as erro:
            EntrarNaPartida(partidas, jogadores).executar(
                bia.id, codigo=codigo
            )
        assert str(erro.value) == "Sala não encontrada"

    def test_sala_com_10_jogadores_esta_cheia(
        self, criar, partidas, jogadores, ana
    ):
        partida = criar.executar(ana.id, "Lotada", max_jogadores=10)
        entrar = EntrarNaPartida(partidas, jogadores)
        for numero in range(2, 11):
            convidado = jogadores.salvar(Jogador(f"jog{numero}"))
            entrar.executar(convidado.id, codigo=partida.codigo)
        decimo_primeiro = jogadores.salvar(Jogador("atrasado"))
        with pytest.raises(EstadoInvalido) as erro:
            entrar.executar(decimo_primeiro.id, codigo=partida.codigo)
        assert str(erro.value) == "Sala cheia"
        assert len(partidas.buscar_por_id(partida.id).participantes) == 10

    def test_partida_em_andamento(
        self,
        criar,
        partidas,
        jogadores,
        embaralhador,
        relogio,
        sorteador,
        ana,
        bia,
    ):
        partida = criar.executar(ana.id, "Sala")
        entrar = EntrarNaPartida(partidas, jogadores)
        entrar.executar(bia.id, codigo=partida.codigo)
        IniciarPartida(partidas, embaralhador, relogio, sorteador).executar(
            ana.id, partida.id
        )
        carol = jogadores.salvar(Jogador("carol"))
        with pytest.raises(EstadoInvalido) as erro:
            entrar.executar(carol.id, codigo=partida.codigo)
        assert str(erro.value) == "Partida em andamento, aguarde a próxima"

    def test_quem_ja_esta_na_sala_cheia_pode_reabrir(
        self, criar, partidas, jogadores, ana, bia
    ):
        partida = criar.executar(ana.id, "Dupla", max_jogadores=2)
        entrar = EntrarNaPartida(partidas, jogadores)
        entrar.executar(bia.id, codigo=partida.codigo)
        entrar.executar(bia.id, codigo=partida.codigo)
        assert len(partidas.buscar_por_id(partida.id).participantes) == 2

    def test_sair_da_sala(self, criar, partidas, jogadores, ana, bia):
        partida = criar.executar(ana.id, "Sala")
        EntrarNaPartida(partidas, jogadores).executar(
            bia.id, partida_id=partida.id
        )
        SairDaPartida(partidas).executar(ana.id, partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert not salva.tem_jogador(ana.id)
        assert salva.anfitriao_id == bia.id


class TestAdicionarRobo:
    def test_anfitriao_adiciona_robos_diferentes(
        self, criar, partidas, jogadores, ana
    ):
        partida = criar.executar(ana.id, "Sala")
        adicionar = AdicionarRobo(partidas, jogadores)
        adicionar.executar(ana.id, partida.id)
        adicionar.executar(ana.id, partida.id)
        apelidos = [
            p.apelido for p in partidas.buscar_por_id(partida.id).participantes
        ]
        assert apelidos == ["ana", "robo_1", "robo_2"]

    def test_participante_leva_o_avatar_do_jogador(
        self, criar, partidas, jogadores
    ):
        dono = CriarPerfil(jogadores).executar("dono", avatar=7)
        partida = criar.executar(dono.id, "Sala")
        AdicionarRobo(partidas, jogadores).executar(dono.id, partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert [p.avatar for p in salva.participantes] == [7, 0]

    def test_reaproveita_o_robo_em_outra_sala(
        self, criar, partidas, jogadores, ana, bia
    ):
        sala_ana = criar.executar(ana.id, "Sala da Ana")
        sala_bia = criar.executar(bia.id, "Sala da Bia")
        adicionar = AdicionarRobo(partidas, jogadores)
        robo_ana = adicionar.executar(ana.id, sala_ana.id).participantes[1]
        robo_bia = adicionar.executar(bia.id, sala_bia.id).participantes[1]
        assert robo_bia.apelido == "robo_1"
        assert robo_bia.jogador_id == robo_ana.jogador_id

    def test_so_o_anfitriao_adiciona(
        self, criar, partidas, jogadores, ana, bia
    ):
        partida = criar.executar(ana.id, "Sala")
        with pytest.raises(EstadoInvalido, match="anfitrião"):
            AdicionarRobo(partidas, jogadores).executar(bia.id, partida.id)


class TestIniciarPartida:
    def test_inicia_e_persiste(
        self,
        criar,
        partidas,
        jogadores,
        embaralhador,
        relogio,
        sorteador,
        ana,
        bia,
    ):
        partida = criar.executar(ana.id, "Sala")
        EntrarNaPartida(partidas, jogadores).executar(
            bia.id, partida_id=partida.id
        )
        relogio.avancar(5)
        IniciarPartida(partidas, embaralhador, relogio, sorteador).executar(
            ana.id, partida.id
        )
        salva = partidas.buscar_por_id(partida.id)
        assert salva.status is StatusPartida.EM_ANDAMENTO
        assert all(len(p.mao) == 7 for p in salva.participantes)
        assert embaralhador.chamadas == 1
        assert salva.iniciada_em == relogio.agora()

    def test_falha_nao_altera_o_que_esta_salvo(
        self, criar, partidas, embaralhador, relogio, sorteador, ana
    ):
        partida = criar.executar(ana.id, "Sala")
        iniciar = IniciarPartida(partidas, embaralhador, relogio, sorteador)
        with pytest.raises(EstadoInvalido):
            iniciar.executar(ana.id, partida.id)
        salva = partidas.buscar_por_id(partida.id)
        assert salva.status is StatusPartida.AGUARDANDO

    def test_partida_inexistente(
        self, partidas, embaralhador, relogio, sorteador
    ):
        with pytest.raises(NaoEncontrado):
            IniciarPartida(
                partidas, embaralhador, relogio, sorteador
            ).executar(1, 42)


class TestEncerrarSalasExpiradas:
    def test_encerra_so_depois_de_30_minutos(
        self, criar, partidas, relogio, ana
    ):
        partida = criar.executar(ana.id, "Sala")
        encerrar = EncerrarSalasExpiradas(partidas, relogio)

        relogio.avancar(29)
        assert encerrar.executar() == []
        status = partidas.buscar_por_id(partida.id).status
        assert status is StatusPartida.AGUARDANDO

        relogio.avancar(1)
        assert [p.id for p in encerrar.executar()] == [partida.id]
        status = partidas.buscar_por_id(partida.id).status
        assert status is StatusPartida.EXPIRADA

    def test_sala_com_partida_iniciada_nao_e_encerrada(
        self,
        criar,
        partidas,
        jogadores,
        embaralhador,
        relogio,
        sorteador,
        ana,
        bia,
    ):
        partida = criar.executar(ana.id, "Sala")
        EntrarNaPartida(partidas, jogadores).executar(
            bia.id, partida_id=partida.id
        )
        IniciarPartida(partidas, embaralhador, relogio, sorteador).executar(
            ana.id, partida.id
        )
        relogio.avancar(60)
        assert EncerrarSalasExpiradas(partidas, relogio).executar() == []

    def test_sala_expirada_some_do_lobby_e_recusa_entrada(
        self, criar, partidas, jogadores, relogio, ana, bia
    ):
        partida = criar.executar(ana.id, "Sala")
        relogio.avancar(30)
        EncerrarSalasExpiradas(partidas, relogio).executar()
        assert partidas.listar_abertas() == []
        with pytest.raises(EstadoInvalido, match="expirou"):
            EntrarNaPartida(partidas, jogadores).executar(
                bia.id, codigo=partida.codigo
            )


class TestIniciarComSorteio:
    """H05: quem começa é sorteado pela porta Sorteador."""

    @pytest.fixture
    def sala_de_tres(self, criar, partidas, jogadores, ana, bia):
        partida = criar.executar(ana.id, "Sala")
        entrar = EntrarNaPartida(partidas, jogadores)
        entrar.executar(bia.id, codigo=partida.codigo)
        carol = jogadores.salvar(Jogador("carol"))
        entrar.executar(carol.id, codigo=partida.codigo)
        return partida

    def test_quem_comeca_vem_do_sorteio(
        self, partidas, embaralhador, relogio, sala_de_tres, ana
    ):
        sorteador = SorteadorFixo(indice=2)
        IniciarPartida(partidas, embaralhador, relogio, sorteador).executar(
            ana.id, sala_de_tres.id
        )
        salva = partidas.buscar_por_id(sala_de_tres.id)
        assert sorteador.totais == [3]
        assert salva.participante_da_vez.apelido == "carol"

    def test_distribui_sete_cartas_e_monte_tem_216_menos_7n_menos_1(
        self, partidas, embaralhador, relogio, sorteador, sala_de_tres, ana
    ):
        IniciarPartida(partidas, embaralhador, relogio, sorteador).executar(
            ana.id, sala_de_tres.id
        )
        salva = partidas.buscar_por_id(sala_de_tres.id)
        assert [len(p.mao) for p in salva.participantes] == [7, 7, 7]
        assert len(salva.monte) == 216 - 7 * 3 - 1
        assert not salva.topo.eh_curinga

    def test_so_o_dono_inicia(
        self, partidas, embaralhador, relogio, sorteador, sala_de_tres, bia
    ):
        iniciar = IniciarPartida(partidas, embaralhador, relogio, sorteador)
        with pytest.raises(EstadoInvalido, match="anfitrião"):
            iniciar.executar(bia.id, sala_de_tres.id)
        salva = partidas.buscar_por_id(sala_de_tres.id)
        assert salva.status is StatusPartida.AGUARDANDO
