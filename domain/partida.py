"""Entidade Partida: o agregado que concentra as regras de uma rodada."""

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Set

from domain.baralho import Embaralhador, criar_baralho
from domain.carta import Carta, Cor, TipoCarta
from domain.excecoes import EstadoInvalido, ForaDaVez, JogadaInvalida
from domain.jogador import Jogador, iniciais_de
from domain.regras import Regras, RegrasClassicas


class StatusPartida(str, Enum):
    AGUARDANDO = "aguardando"
    EM_ANDAMENTO = "em_andamento"
    FINALIZADA = "finalizada"
    EXPIRADA = "expirada"


class MotivoRemocao(str, Enum):
    """Por que alguém saiu da sala à força (e não pode voltar)."""

    ANFITRIAO = "anfitriao"
    AUSENCIA = "ausencia"


# H03: sala sem partida iniciada expira depois deste tempo.
TEMPO_PARA_EXPIRAR = timedelta(minutes=30)

# EN01: jogador sem dar sinal por este tempo é considerado desconectado.
TEMPO_SEM_SINAL = timedelta(seconds=60)


@dataclass
class Participante:
    jogador_id: int
    apelido: str
    robo: bool = False
    mao: List[Carta] = field(default_factory=list)
    avisou_duno: bool = False
    avatar: int = 0
    ultimo_sinal: Optional[datetime] = None
    desconectado: bool = False
    # Vezes seguidas em que o tempo da vez acabou sem a pessoa jogar.
    faltas_seguidas: int = 0

    @property
    def iniciais(self) -> str:
        return iniciais_de(self.apelido)

    def carta(self, carta_id: int) -> Carta:
        for carta in self.mao:
            if carta.id == carta_id:
                return carta
        raise JogadaInvalida("Essa carta não está na sua mão.")


@dataclass(frozen=True)
class Lance:
    """Uma linha do registro de jogadas."""

    turno: int
    texto: str


@dataclass
class Partida:
    """O domínio não lê o relógio: os horários chegam como parâmetro
    (``agora``), vindos da porta Relogio usada pelos casos de uso. Sem
    ``agora``, o horário simplesmente não é registrado."""

    codigo: str
    nome: str
    anfitriao_id: int
    max_jogadores: int = 4
    privada: bool = False
    id: Optional[int] = None
    status: StatusPartida = StatusPartida.AGUARDANDO
    participantes: List[Participante] = field(default_factory=list)
    monte: List[Carta] = field(default_factory=list)
    descarte: List[Carta] = field(default_factory=list)
    cor_atual: Optional[Cor] = None
    vez: int = 0
    sentido: int = 1
    turno: int = 0
    vencedor_id: Optional[int] = None
    lances: List[Lance] = field(default_factory=list)
    # EN01: aumenta a cada mudança de estado; as telas comparam a versão
    # que mostram com a do servidor para saber se precisam atualizar.
    versao: int = 0
    # F04: cartas que o jogador da vez terá de comprar se não responder,
    # e o índice de quem passou a compra para ele (alvo do inverter).
    compra_acumulada: int = 0
    quem_passou_compra: Optional[int] = None
    # F06: janela do 9 aberta (quando abriu) e quem já bateu, em ordem.
    janela_nove_aberta: bool = False
    janela_nove_aberta_em: Optional[datetime] = None
    bateram: List[int] = field(default_factory=list)
    # Tempo da vez: quando a vez atual começou a contar. Fica None até
    # alguém marcar o início (ver ``cronometrar_vez``).
    vez_desde: Optional[datetime] = None
    # Quem saiu à força (pelo anfitrião ou por ausência) não pode voltar.
    removidos: Dict[int, MotivoRemocao] = field(default_factory=dict)
    criada_em: Optional[datetime] = None
    iniciada_em: Optional[datetime] = None
    finalizada_em: Optional[datetime] = None
    regras: Regras = field(
        default_factory=RegrasClassicas, compare=False, repr=False
    )

    def __post_init__(self) -> None:
        self.nome = self.nome.strip()
        if not self.nome:
            raise EstadoInvalido("Dê um nome para a sala.")
        minimo, maximo = self.regras.min_jogadores, self.regras.max_jogadores
        if not minimo <= self.max_jogadores <= maximo:
            raise EstadoInvalido(
                f"A sala aceita de {minimo} a {maximo} jogadores."
            )

    # ----------------------------------------------------------------
    # Consultas
    # ----------------------------------------------------------------
    @property
    def topo(self) -> Optional[Carta]:
        return self.descarte[-1] if self.descarte else None

    @property
    def esta_cheia(self) -> bool:
        return len(self.participantes) >= self.max_jogadores

    @property
    def participante_da_vez(self) -> Participante:
        return self.participantes[self.vez]

    @property
    def proximo_participante(self) -> Participante:
        return self.participantes[self._indice_apos(1)]

    def expirada(self, agora: datetime) -> bool:
        """Sala aguardando há 30 minutos ou mais sem começar."""
        return (
            self.status is StatusPartida.AGUARDANDO
            and self.criada_em is not None
            and agora - self.criada_em >= TEMPO_PARA_EXPIRAR
        )

    def tem_jogador(self, jogador_id: int) -> bool:
        return any(p.jogador_id == jogador_id for p in self.participantes)

    def participante(self, jogador_id: int) -> Participante:
        for participante in self.participantes:
            if participante.jogador_id == jogador_id:
                return participante
        raise EstadoInvalido("Você não está nesta partida.")

    def eh_vez_de(self, jogador_id: int) -> bool:
        return (
            self.status is StatusPartida.EM_ANDAMENTO
            and self.participante_da_vez.jogador_id == jogador_id
        )

    def pode_jogar(self, carta: Carta) -> bool:
        if self.compra_acumulada:
            return self.regras.pode_responder_compra(
                carta, self.topo, self.cor_atual
            )
        return self.regras.pode_jogar(carta, self.topo, self.cor_atual)

    def pode_cortar(self, carta: Carta) -> bool:
        return self.regras.pode_cortar(
            carta, self.topo, bool(self.compra_acumulada)
        )

    def cartas_cortaveis(self, jogador_id: int) -> Set[int]:
        """Cartas com que o jogador pode cortar agora, fora da vez."""
        if (
            self.status is not StatusPartida.EM_ANDAMENTO
            or not self.regras.permite_corte
            or self.eh_vez_de(jogador_id)
            or (self.janela_nove_aberta and jogador_id not in self.bateram)
        ):
            return set()
        mao = self.participante(jogador_id).mao
        return {carta.id for carta in mao if self.pode_cortar(carta)}

    def cartas_jogaveis(self, jogador_id: int) -> Set[int]:
        if not self.eh_vez_de(jogador_id) or self.janela_nove_aberta:
            return set()
        mao = self.participante(jogador_id).mao
        return {carta.id for carta in mao if self.pode_jogar(carta)}

    def motivo_da_remocao(self, jogador_id: int) -> Optional[MotivoRemocao]:
        """Se o jogador foi tirado desta sala, diz por quê."""
        return self.removidos.get(jogador_id)

    def segundos_restantes_da_vez(self, agora: datetime) -> Optional[int]:
        """Segundos que o jogador da vez ainda tem (None sem contagem:
        robô na vez, janela do 9 aberta ou partida parada)."""
        if not self._vez_cronometrada():
            return None
        restante = self.regras.tempo_da_vez - (agora - self.vez_desde)
        return max(0, math.ceil(restante.total_seconds()))

    def classificacao(self) -> List[Participante]:
        """Vencedor primeiro; depois quem ficou com menos cartas."""
        return sorted(
            self.participantes,
            key=lambda p: (p.jogador_id != self.vencedor_id, len(p.mao)),
        )

    def pontos_na_mao(self, participante: Participante) -> int:
        return sum(self.regras.pontos(carta) for carta in participante.mao)

    # ----------------------------------------------------------------
    # Comandos da sala de espera
    # ----------------------------------------------------------------
    def adicionar_jogador(self, jogador: Jogador) -> None:
        """H04: as mensagens seguem o texto do backlog."""
        if self.tem_jogador(jogador.id):
            return
        if jogador.id in self.removidos:
            raise EstadoInvalido(
                "Você foi removido desta sala e não pode voltar."
            )
        if self.status is StatusPartida.EM_ANDAMENTO:
            raise EstadoInvalido("Partida em andamento, aguarde a próxima")
        if self.status is StatusPartida.FINALIZADA:
            raise EstadoInvalido("Esta partida já terminou.")
        self._exigir_sala_aberta()
        if self.esta_cheia:
            raise EstadoInvalido("Sala cheia")
        self.participantes.append(
            Participante(
                jogador.id, jogador.apelido, jogador.robo,
                avatar=jogador.avatar,
            )
        )
        self._mudou()

    def remover_jogador(self, jogador_id: int) -> None:
        self._exigir_status(
            StatusPartida.AGUARDANDO,
            "Não é possível sair de uma partida em andamento.",
        )
        self.participantes.remove(self.participante(jogador_id))
        humanos = [p for p in self.participantes if not p.robo]
        if jogador_id == self.anfitriao_id and humanos:
            self.anfitriao_id = humanos[0].jogador_id
        self._mudou()

    # ----------------------------------------------------------------
    # Anfitrião e ausência: remover jogadores e tempo da vez
    # ----------------------------------------------------------------
    def expulsar(
        self,
        solicitante_id: int,
        alvo_id: int,
        embaralhador: Embaralhador,
        agora: Optional[datetime] = None,
    ) -> None:
        """O anfitrião tira alguém da sala de espera ou da mesa.

        Quem é removido não pode voltar para esta sala. Na mesa, as cartas
        da pessoa voltam para o fundo do monte e a partida segue sem ela.
        """
        if self.status not in (
            StatusPartida.AGUARDANDO,
            StatusPartida.EM_ANDAMENTO,
        ):
            raise EstadoInvalido("Esta partida já terminou.")
        if solicitante_id != self.anfitriao_id:
            raise EstadoInvalido("Só o anfitrião pode remover jogadores.")
        if alvo_id == solicitante_id:
            raise EstadoInvalido("Você não pode remover a si mesmo.")
        alvo = next(
            (p for p in self.participantes if p.jogador_id == alvo_id), None
        )
        if alvo is None:
            raise EstadoInvalido("Esse jogador não está na sala.")
        anfitriao = self.participante(solicitante_id)
        self._registrar(f"{anfitriao.apelido} removeu {alvo.apelido}")
        self._retirar(alvo, MotivoRemocao.ANFITRIAO, embaralhador, agora)
        self._acertar_relogio_da_vez(agora)

    def cronometrar_vez(self, agora: datetime) -> bool:
        """Começa a contar o tempo da vez, se ainda não começou.

        Os comandos que recebem ``agora`` já marcam o início da vez nova;
        isto cobre o resto (por exemplo, uma partida salva antes do tempo
        da vez existir). Diz se marcou."""
        if self.vez_desde is not None or (
            self.status is not StatusPartida.EM_ANDAMENTO
        ):
            return False
        self.vez_desde = agora
        return True

    def estourar_tempo_da_vez(
        self, agora: datetime, embaralhador: Embaralhador
    ) -> bool:
        """Quem não jogou dentro do tempo perde a vez e compra (1 carta,
        ou o total de uma compra acumulada). Depois de
        ``regras.faltas_para_remover`` vezes seguidas, sai da partida por
        ausência. Diz se o tempo tinha acabado."""
        if self.segundos_restantes_da_vez(agora) != 0:
            return False
        atrasado = self.participante_da_vez
        atrasado.faltas_seguidas += 1
        segundos = int(self.regras.tempo_da_vez.total_seconds())
        self._registrar(
            f"{atrasado.apelido} não jogou em {segundos} s e perdeu a vez"
        )
        self._comprar_e_passar_a_vez(atrasado, embaralhador)
        limite = self.regras.faltas_para_remover
        if atrasado.faltas_seguidas >= limite:
            self._registrar(
                f"{atrasado.apelido} saiu por ausência ({limite} vezes "
                "seguidas sem jogar)"
            )
            self._retirar(
                atrasado, MotivoRemocao.AUSENCIA, embaralhador, agora
            )
        self._acertar_relogio_da_vez(agora)
        return True

    # ----------------------------------------------------------------
    # Presença (EN01)
    # ----------------------------------------------------------------
    def registrar_sinal(self, jogador_id: int, agora: datetime) -> bool:
        """Registra que o jogador está com a tela aberta.

        Devolve True se isso mudou o que os outros veem (o jogador estava
        marcado como desconectado e voltou).
        """
        participante = self.participante(jogador_id)
        participante.ultimo_sinal = agora
        if not participante.desconectado:
            return False
        participante.desconectado = False
        self._registrar(f"{participante.apelido} voltou para a mesa")
        return True

    def marcar_desconectados(self, agora: datetime) -> List[Participante]:
        """Marca quem está sem sinal há 60 s ou mais e avisa a mesa.

        Robôs não dão sinal, e quem ainda não deu nenhum sinal não é
        marcado (acabou de entrar e a tela ainda está carregando).
        """
        if self.status not in (
            StatusPartida.AGUARDANDO,
            StatusPartida.EM_ANDAMENTO,
        ):
            return []
        caidos = [
            p
            for p in self.participantes
            if not p.robo
            and not p.desconectado
            and p.ultimo_sinal is not None
            and agora - p.ultimo_sinal >= TEMPO_SEM_SINAL
        ]
        for participante in caidos:
            participante.desconectado = True
            self._registrar(f"{participante.apelido} perdeu a conexão")
        return caidos

    def expirar(self, agora: datetime) -> bool:
        """Encerra a sala se ela expirou; diz se encerrou."""
        if not self.expirada(agora):
            return False
        self.status = StatusPartida.EXPIRADA
        self.finalizada_em = agora
        self._registrar("A sala expirou: 30 minutos sem a partida começar")
        return True

    def iniciar(
        self,
        solicitante_id: int,
        embaralhador: Embaralhador,
        agora: Optional[datetime] = None,
        primeiro: int = 0,
    ) -> None:
        """H05: ``primeiro`` é o índice, na ordem de entrada, de quem
        começa. O sorteio é feito fora do domínio (porta Sorteador)."""
        self._exigir_sala_aberta()
        if solicitante_id != self.anfitriao_id:
            raise EstadoInvalido("Só o anfitrião pode iniciar a partida.")
        if len(self.participantes) < self.regras.min_jogadores:
            raise EstadoInvalido(
                f"São necessários pelo menos {self.regras.min_jogadores} "
                "jogadores."
            )
        if not 0 <= primeiro < len(self.participantes):
            raise EstadoInvalido("Jogador inicial fora da mesa.")

        self.monte = criar_baralho(self.regras.quantidade_baralhos)
        embaralhador.embaralhar(self.monte)
        for _ in range(self.regras.cartas_iniciais):
            for participante in self.participantes:
                participante.mao.append(self.monte.pop())
        primeira = self._virar_primeira_carta()

        self.status = StatusPartida.EM_ANDAMENTO
        self.vez = primeiro
        self.sentido = 1
        self.turno = 1
        self.iniciada_em = agora
        self._registrar(f"Partida iniciada. Primeira carta: {primeira.nome}.")
        self._registrar(f"{self.participante_da_vez.apelido} começa jogando")
        self._acertar_relogio_da_vez(agora)

    # ----------------------------------------------------------------
    # Comandos da mesa
    # ----------------------------------------------------------------
    def jogar_carta(
        self,
        jogador_id: int,
        carta_id: int,
        embaralhador: Embaralhador,
        cor_escolhida: Optional[Cor] = None,
        agora: Optional[datetime] = None,
    ) -> Carta:
        if agora is not None:
            self.resolver_janela_do_nove(agora, embaralhador)
        self._exigir_janela_fechada()
        participante = self._exigir_vez(jogador_id)
        carta = participante.carta(carta_id)
        self._validar_primeira_carta(carta, cor_escolhida)

        participante.mao.remove(carta)
        self.descarte.append(carta)
        self.cor_atual = cor_escolhida if carta.eh_curinga else carta.cor
        texto = f"{participante.apelido} jogou {carta.nome}"
        if carta.eh_curinga:
            texto += f" → {self.cor_atual.nome}"
        self._registrar(texto)
        self._depois_de_descartar(participante, carta, embaralhador, agora)
        self._acertar_relogio_da_vez(agora)
        return carta

    def descartar(
        self,
        jogador_id: int,
        carta_ids: List[int],
        embaralhador: Embaralhador,
        cor_escolhida: Optional[Cor] = None,
        agora: Optional[datetime] = None,
    ) -> List[Carta]:
        """H25: descarta de uma vez várias cartas de mesmo valor.

        As cartas valem na ordem escolhida: a primeira precisa combinar com
        a mesa e a última define a cor. Os efeitos de ações iguais somam
        (dois pular pulam dois jogadores; dois +2 valem 4). Com uma carta
        só, é a jogada normal.
        """
        if not carta_ids:
            raise JogadaInvalida("Selecione ao menos uma carta.")
        if len(carta_ids) == 1:
            return [
                self.jogar_carta(
                    jogador_id, carta_ids[0], embaralhador, cor_escolhida,
                    agora,
                )
            ]
        if not self.regras.permite_descarte_multiplo:
            raise JogadaInvalida("Nesta sala, descarte uma carta por vez.")
        if len(set(carta_ids)) != len(carta_ids):
            raise JogadaInvalida("A mesma carta foi escolhida duas vezes.")
        if agora is not None:
            self.resolver_janela_do_nove(agora, embaralhador)
        self._exigir_janela_fechada()
        participante = self._exigir_vez(jogador_id)
        cartas = [participante.carta(carta_id) for carta_id in carta_ids]
        primeira = cartas[0]
        if any(not _mesmo_valor(carta, primeira) for carta in cartas[1:]):
            raise JogadaInvalida(
                "Para descartar juntas, as cartas precisam ter o mesmo "
                "valor (o mesmo número ou a mesma ação)."
            )
        if self.compra_acumulada and primeira.tipo in (
            TipoCarta.INVERTER,
            TipoCarta.PULAR,
        ):
            raise JogadaInvalida(
                "Contra a compra acumulada, responda com um inverter ou um "
                "pular por vez."
            )
        self._validar_primeira_carta(primeira, cor_escolhida)

        for carta in cartas:
            participante.mao.remove(carta)
            self.descarte.append(carta)
        ultima = cartas[-1]
        self.cor_atual = cor_escolhida if ultima.eh_curinga else ultima.cor
        nomes = ", ".join(carta.nome for carta in cartas)
        texto = (
            f"{participante.apelido} descartou {len(cartas)} cartas: "
            f"{nomes}"
        )
        if ultima.eh_curinga:
            texto += f" → {self.cor_atual.nome}"
        self._registrar(texto)

        if not participante.mao:
            self._finalizar(participante, agora)
            return cartas
        self._verificar_duno(participante, embaralhador)
        self._aplicar_efeito_de_varias(primeira, len(cartas), embaralhador)
        if self.regras.bate_no_nove and primeira.numero == 9:
            self._abrir_janela_do_nove(agora)
        self._acertar_relogio_da_vez(agora)
        return cartas

    def denunciar_duno(
        self,
        denunciante_id: int,
        denunciado_id: int,
        embaralhador: Embaralhador,
    ) -> None:
        """Quem ficou com 1 carta sem avisar "Duno!" compra a penalidade
        quando outro jogador denuncia (vale enquanto tiver 1 carta)."""
        self._exigir_status(
            StatusPartida.EM_ANDAMENTO, "A partida não está em andamento."
        )
        if not self.regras.duno_por_denuncia:
            raise JogadaInvalida(
                "Nesta sala, a penalidade do Duno! é automática."
            )
        denunciante = self.participante(denunciante_id)
        denunciado = self.participante(denunciado_id)
        if denunciante is denunciado:
            raise JogadaInvalida("Você não pode denunciar a si mesmo.")
        if not self.deve_duno(denunciado):
            raise JogadaInvalida(
                f"{denunciado.apelido} não está devendo o Duno!."
            )
        penalidade = self.regras.penalidade_sem_duno
        self._comprar_para(denunciado, penalidade, embaralhador)
        self._registrar(
            f"{denunciante.apelido} denunciou {denunciado.apelido}, que não "
            f"avisou Duno! e comprou {penalidade} cartas"
        )

    def deve_duno(self, participante: Participante) -> bool:
        """Está com 1 carta, não avisou "Duno!" e pode ser denunciado."""
        return (
            self.regras.duno_por_denuncia
            and self.status is StatusPartida.EM_ANDAMENTO
            and len(participante.mao) == 1
            and not participante.avisou_duno
        )

    def cortar(
        self,
        jogador_id: int,
        carta_id: int,
        embaralhador: Embaralhador,
        agora: Optional[datetime] = None,
    ) -> Carta:
        """H19: joga fora da vez uma carta idêntica à do topo.

        O efeito vale como se quem cortou tivesse jogado, e o turno segue
        a partir de quem cortou (decisão 5). Na janela do 9, só corta quem
        já bateu na mesa.
        """
        self._exigir_status(
            StatusPartida.EM_ANDAMENTO, "A partida não está em andamento."
        )
        if not self.regras.permite_corte:
            raise JogadaInvalida("O corte não vale nas regras desta sala.")
        if agora is not None:
            self.resolver_janela_do_nove(agora, embaralhador)
        participante = self.participante(jogador_id)
        if self.eh_vez_de(jogador_id):
            raise JogadaInvalida("Na sua vez, jogue a carta normalmente.")
        if self.janela_nove_aberta and jogador_id not in self.bateram:
            raise JogadaInvalida("Bata na mesa antes de cortar.")
        carta = participante.carta(carta_id)
        if not self.pode_cortar(carta):
            raise JogadaInvalida(
                f"{carta.nome} não é idêntica a {self.topo.nome}: "
                "para cortar, a carta precisa ter a mesma cor e o mesmo "
                "valor."
            )

        participante.mao.remove(carta)
        participante.faltas_seguidas = 0
        self.descarte.append(carta)
        self.cor_atual = carta.cor
        self.vez = self.participantes.index(participante)
        self._registrar(f"{participante.apelido} cortou com {carta.nome}")
        self._depois_de_descartar(participante, carta, embaralhador, agora)
        self._acertar_relogio_da_vez(agora)
        return carta

    # ----------------------------------------------------------------
    # Bater na mesa quando sai um 9 (H20)
    # ----------------------------------------------------------------
    def bater_na_mesa(
        self,
        jogador_id: int,
        embaralhador: Embaralhador,
        agora: Optional[datetime] = None,
    ) -> None:
        self._exigir_status(
            StatusPartida.EM_ANDAMENTO, "A partida não está em andamento."
        )
        participante = self.participante(jogador_id)
        if agora is not None:
            self.resolver_janela_do_nove(agora, embaralhador)
        if not self.janela_nove_aberta:
            raise JogadaInvalida("Não há um 9 esperando batida na mesa.")
        if jogador_id in self.bateram:
            return
        self.bateram.append(jogador_id)
        participante.faltas_seguidas = 0
        self._registrar(f"{participante.apelido} bateu na mesa")
        if len(self.bateram) == len(self.participantes):
            self._fechar_janela_do_nove(embaralhador)
        self._acertar_relogio_da_vez(agora)

    def resolver_janela_do_nove(
        self, agora: datetime, embaralhador: Embaralhador
    ) -> bool:
        """Fecha a janela do 9 se o tempo acabou; diz se fechou."""
        if not self.janela_nove_aberta or self.janela_nove_aberta_em is None:
            return False
        if agora - self.janela_nove_aberta_em < self.regras.tempo_para_bater:
            return False
        self._fechar_janela_do_nove(embaralhador)
        self._acertar_relogio_da_vez(agora)
        return True

    def comprar_carta(
        self,
        jogador_id: int,
        embaralhador: Embaralhador,
        agora: Optional[datetime] = None,
    ) -> Optional[Carta]:
        """Compra uma carta e passa a vez (regra provisória).

        Com compra acumulada (F04), compra o total e perde a vez."""
        self._exigir_janela_fechada()
        participante = self._exigir_vez(jogador_id)
        comprada = self._comprar_e_passar_a_vez(participante, embaralhador)
        self._acertar_relogio_da_vez(agora)
        return comprada

    def _comprar_e_passar_a_vez(
        self, participante: Participante, embaralhador: Embaralhador
    ) -> Optional[Carta]:
        if self.compra_acumulada:
            total = self.compra_acumulada
            compradas = self._comprar_para(participante, total, embaralhador)
            self.compra_acumulada = 0
            self.quem_passou_compra = None
            self._registrar(
                f"{participante.apelido} comprou {total} e perdeu a vez"
            )
            self._avancar(1)
            return compradas[-1] if compradas else None
        compradas = self._comprar_para(participante, 1, embaralhador)
        self._registrar(f"{participante.apelido} comprou 1 carta")
        self._avancar(1)
        return compradas[0] if compradas else None

    def avisar_duno(self, jogador_id: int) -> None:
        self._exigir_status(
            StatusPartida.EM_ANDAMENTO, "A partida não está em andamento."
        )
        participante = self.participante(jogador_id)
        tamanho = len(participante.mao)
        permitido = tamanho == 1 or (
            tamanho == 2 and self.eh_vez_de(jogador_id)
        )
        if not permitido:
            raise JogadaInvalida(
                "Duno! só vale com 1 carta na mão, ou com 2 na sua vez. "
                f"Você tem {tamanho}."
            )
        if participante.avisou_duno:
            return
        participante.avisou_duno = True
        self._registrar(f"{participante.apelido} avisou Duno!")

    # ----------------------------------------------------------------
    # Regras internas
    # ----------------------------------------------------------------
    def _virar_primeira_carta(self) -> Carta:
        """Curinga e +4 voltam para o fundo do monte (backlog, H05).

        Qualquer outra carta vale como primeira, mas o efeito dela NÃO é
        aplicado: um +2, pular ou inverter virado no início não afeta o
        primeiro jogador. Decisão provisória até a Etapa 0 do
        planejamento.md confirmar a regra com o grupo.
        """
        while True:
            carta = self.monte.pop()
            if not carta.eh_curinga:
                self.descarte = [carta]
                self.cor_atual = carta.cor
                return carta
            self.monte.insert(0, carta)

    def _verificar_duno(
        self, participante: Participante, embaralhador: Embaralhador
    ) -> None:
        if len(participante.mao) != 1 or participante.avisou_duno:
            return
        if self.regras.duno_por_denuncia:
            return  # a penalidade só vem se outro jogador denunciar
        penalidade = self.regras.penalidade_sem_duno
        self._comprar_para(participante, penalidade, embaralhador)
        self._registrar(
            f"{participante.apelido} não avisou Duno! e comprou "
            f"{penalidade} cartas"
        )

    def _aplicar_efeito(self, carta: Carta, embaralhador: Embaralhador):
        if self.regras.acumula_compra and self._responde_ou_acumula(carta):
            return
        if carta.tipo is TipoCarta.INVERTER:
            self.sentido *= -1
            self._registrar("O sentido do jogo foi invertido")
            # Com dois jogadores, inverter funciona como pular.
            self._avancar(2 if len(self.participantes) == 2 else 1)
        elif carta.tipo is TipoCarta.PULAR:
            self._registrar(
                f"{self.proximo_participante.apelido} perdeu a vez"
            )
            self._avancar(2)
        elif carta.tipo is TipoCarta.MAIS_DOIS:
            self._fazer_proximo_comprar(2, embaralhador)
        elif carta.tipo is TipoCarta.CURINGA_MAIS_QUATRO:
            self._fazer_proximo_comprar(4, embaralhador)
        else:
            self._avancar(1)

    def _depois_de_descartar(
        self,
        participante: Participante,
        carta: Carta,
        embaralhador: Embaralhador,
        agora: Optional[datetime],
    ) -> None:
        if not participante.mao:
            self._finalizar(participante, agora)
            return
        self._verificar_duno(participante, embaralhador)
        self._aplicar_efeito(carta, embaralhador)
        if self.regras.bate_no_nove and carta.numero == 9:
            self._abrir_janela_do_nove(agora)

    def _abrir_janela_do_nove(self, agora: Optional[datetime]) -> None:
        """Todos precisam bater na mesa; os robôs batem na hora."""
        self.janela_nove_aberta = True
        self.janela_nove_aberta_em = agora
        self.bateram = []
        self._registrar("Saiu um 9: todos batem na mesa!")
        for robo in (p for p in self.participantes if p.robo):
            self.bateram.append(robo.jogador_id)
            self._registrar(f"{robo.apelido} bateu na mesa")

    def _fechar_janela_do_nove(self, embaralhador: Embaralhador) -> None:
        """Decisão 4: o último a bater compra 1; quem não bateu dentro do
        tempo também compra 1 (cada um)."""
        faltaram = [
            p for p in self.participantes if p.jogador_id not in self.bateram
        ]
        if faltaram:
            penalizados = faltaram
        else:
            penalizados = [self.participante(self.bateram[-1])]
        self.janela_nove_aberta = False
        self.janela_nove_aberta_em = None
        self.bateram = []
        # A vez volta a contar do zero quando a janela fecha.
        self.vez_desde = None
        quantidade = self.regras.penalidade_bater
        for participante in penalizados:
            self._comprar_para(participante, quantidade, embaralhador)
            motivo = "não bateu na mesa" if faltaram else "bateu por último"
            self._registrar(
                f"{participante.apelido} {motivo} e comprou {quantidade}"
            )

    def _validar_primeira_carta(
        self, carta: Carta, cor_escolhida: Optional[Cor]
    ) -> None:
        if not self.pode_jogar(carta):
            if self.compra_acumulada:
                raise JogadaInvalida(
                    f"{carta.nome} não responde à compra acumulada de "
                    f"{self.compra_acumulada}. Responda com outra carta "
                    "permitida ou compre."
                )
            raise JogadaInvalida(
                f"{carta.nome} não combina com {self.topo.nome} "
                f"(cor atual: {self.cor_atual.nome})."
            )
        if carta.eh_curinga and cor_escolhida is None:
            raise JogadaInvalida("Escolha a cor do curinga.")

    def _aplicar_efeito_de_varias(
        self, carta: Carta, quantidade: int, embaralhador: Embaralhador
    ) -> None:
        """Efeitos de várias cartas iguais somam (decisão do grupo)."""
        valores = {TipoCarta.MAIS_DOIS: 2, TipoCarta.CURINGA_MAIS_QUATRO: 4}
        dois_jogadores = len(self.participantes) == 2
        if carta.tipo in valores:
            total = valores[carta.tipo] * quantidade
            if self.regras.acumula_compra:
                self.compra_acumulada += total
                self._passar_compra(self._indice_apos(1))
            else:
                self._fazer_proximo_comprar(total, embaralhador)
        elif carta.tipo is TipoCarta.PULAR or (
            carta.tipo is TipoCarta.INVERTER and dois_jogadores
        ):
            # Com dois jogadores, inverter funciona como pular.
            self._registrar(f"{quantidade} vezes pulado(s)")
            self._avancar(quantidade + 1)
        elif carta.tipo is TipoCarta.INVERTER:
            if quantidade % 2:
                self.sentido *= -1
                self._registrar("O sentido do jogo foi invertido")
            else:
                self._registrar("O sentido do jogo voltou ao que era")
            self._avancar(1)
        else:
            self._avancar(1)

    def _exigir_janela_fechada(self) -> None:
        if self.janela_nove_aberta:
            raise EstadoInvalido(
                "Saiu um 9: todos precisam bater na mesa antes da próxima "
                "jogada."
            )

    def _responde_ou_acumula(self, carta: Carta) -> bool:
        """F04: efeitos com acúmulo de compra; diz se tratou a carta."""
        valores = {TipoCarta.MAIS_DOIS: 2, TipoCarta.CURINGA_MAIS_QUATRO: 4}
        if carta.tipo in valores:
            self.compra_acumulada += valores[carta.tipo]
            self._passar_compra(self._indice_apos(1))
            return True
        if not self.compra_acumulada:
            return False
        if carta.tipo is TipoCarta.INVERTER:
            # Decisão 3: a compra volta para quem a passou, com o total.
            self.sentido *= -1
            destino = self.quem_passou_compra
            self._registrar("O sentido do jogo foi invertido")
            self._passar_compra(destino)
            return True
        # Pular: quem pulou escapa e a compra vai para o seguinte.
        self._passar_compra(self._indice_apos(1))
        return True

    def _passar_compra(self, destino: int) -> None:
        self.quem_passou_compra = self.vez
        self.vez = destino
        self.turno += 1
        self.vez_desde = None
        self._registrar(
            f"{self.participante_da_vez.apelido} tem de responder ou "
            f"comprar {self.compra_acumulada}"
        )

    def _fazer_proximo_comprar(self, quantidade, embaralhador) -> None:
        alvo = self.proximo_participante
        self._comprar_para(alvo, quantidade, embaralhador)
        self._registrar(f"{alvo.apelido} comprou {quantidade} e perdeu a vez")
        self._avancar(2)

    def _comprar_para(
        self,
        participante: Participante,
        quantidade: int,
        embaralhador: Embaralhador,
    ) -> List[Carta]:
        compradas = []
        for _ in range(quantidade):
            if not self.monte:
                self._repor_monte(embaralhador)
            if not self.monte:
                break
            compradas.append(self.monte.pop())
        participante.mao.extend(compradas)
        if len(participante.mao) > 1:
            participante.avisou_duno = False
        return compradas

    def _repor_monte(self, embaralhador: Embaralhador) -> None:
        """Monte vazio: o descarte (menos o topo) vira o novo monte."""
        if len(self.descarte) <= 1:
            return
        topo = self.descarte.pop()
        self.monte, self.descarte = self.descarte, [topo]
        embaralhador.embaralhar(self.monte)

    def _finalizar(
        self, vencedor: Participante, agora: Optional[datetime]
    ) -> None:
        self.status = StatusPartida.FINALIZADA
        self.vencedor_id = vencedor.jogador_id
        self.finalizada_em = agora
        self._registrar(f"{vencedor.apelido} ficou sem cartas e venceu")

    def _indice_apos(self, passos: int) -> int:
        return (self.vez + passos * self.sentido) % len(self.participantes)

    def _avancar(self, passos: int) -> None:
        self.vez = self._indice_apos(passos)
        self.turno += 1
        self.vez_desde = None

    def _acertar_relogio_da_vez(self, agora: Optional[datetime]) -> None:
        """Depois de um comando, a vez nova começa a contar agora."""
        if agora is not None:
            self.cronometrar_vez(agora)

    def _vez_cronometrada(self) -> bool:
        return (
            self.status is StatusPartida.EM_ANDAMENTO
            and not self.janela_nove_aberta
            and self.vez_desde is not None
            and not self.participante_da_vez.robo
        )

    def _retirar(
        self,
        participante: Participante,
        motivo: MotivoRemocao,
        embaralhador: Embaralhador,
        agora: Optional[datetime],
    ) -> None:
        """Tira o participante da sala (anfitrião ou ausência)."""
        indice = self.participantes.index(participante)
        if not participante.robo:
            self.removidos[participante.jogador_id] = motivo
        self.participantes.pop(indice)
        if participante.jogador_id in self.bateram:
            self.bateram.remove(participante.jogador_id)
        if participante.jogador_id == self.anfitriao_id:
            humanos = [p for p in self.participantes if not p.robo]
            if humanos:
                self.anfitriao_id = humanos[0].jogador_id
                self._registrar(f"{humanos[0].apelido} agora é o anfitrião")
        if self.status is not StatusPartida.EM_ANDAMENTO:
            self._mudou()
            return
        # As cartas de quem saiu voltam para o fundo do monte.
        self.monte[0:0] = participante.mao
        participante.mao = []
        self._ajustar_vez_apos_saida(indice)
        if self._encerrar_se_faltar_gente(agora):
            return
        if self.janela_nove_aberta and len(self.bateram) == len(
            self.participantes
        ):
            self._fechar_janela_do_nove(embaralhador)

    def _ajustar_vez_apos_saida(self, indice: int) -> None:
        """Corrige os índices da mesa depois que o participante da
        posição ``indice`` saiu."""
        era_da_vez = indice == self.vez
        if indice < self.vez:
            self.vez -= 1
        elif era_da_vez:
            # A vez passa para quem jogaria depois de quem saiu.
            total = len(self.participantes)
            self.vez = (indice if self.sentido == 1 else indice - 1) % total
        if self.quem_passou_compra is not None:
            if self.quem_passou_compra > indice:
                self.quem_passou_compra -= 1
            elif self.quem_passou_compra == indice:
                self.quem_passou_compra = None
        if era_da_vez:
            if self.compra_acumulada:
                self._registrar(
                    f"A compra acumulada de {self.compra_acumulada} foi "
                    "cancelada"
                )
            self.compra_acumulada = 0
            self.quem_passou_compra = None
            self.turno += 1
            self.vez_desde = None
            self._registrar(f"Vez de {self.participante_da_vez.apelido}")
        elif self.compra_acumulada and self.quem_passou_compra is None:
            # Quem passou a compra saiu: um inverter devolve ao anterior.
            self.quem_passou_compra = self._indice_apos(-1)

    def _encerrar_se_faltar_gente(self, agora: Optional[datetime]) -> bool:
        """Com um só participante, ou só robôs, a partida acaba: vence
        quem tem menos cartas."""
        humanos = [p for p in self.participantes if not p.robo]
        if len(self.participantes) >= 2 and humanos:
            return False
        vencedor = min(self.participantes, key=lambda p: len(p.mao))
        self.status = StatusPartida.FINALIZADA
        self.vencedor_id = vencedor.jogador_id
        self.finalizada_em = agora
        self.janela_nove_aberta = False
        self.janela_nove_aberta_em = None
        self.bateram = []
        self.compra_acumulada = 0
        self.quem_passou_compra = None
        if len(self.participantes) == 1:
            self._registrar(
                f"{vencedor.apelido} venceu: não sobrou adversário na mesa"
            )
        else:
            self._registrar(
                "Só sobraram robôs na mesa; venceu quem tinha menos cartas: "
                f"{vencedor.apelido}"
            )
        return True

    def _exigir_vez(self, jogador_id: int) -> Participante:
        self._exigir_status(
            StatusPartida.EM_ANDAMENTO, "A partida não está em andamento."
        )
        participante = self.participante(jogador_id)
        da_vez = self.participante_da_vez
        if da_vez.jogador_id != jogador_id:
            raise ForaDaVez(f"Agora é a vez de {da_vez.apelido}.")
        # Agir na própria vez mostra que a pessoa está presente. Se a
        # jogada for recusada, nada é salvo, e as faltas continuam valendo.
        participante.faltas_seguidas = 0
        return participante

    def _exigir_sala_aberta(self) -> None:
        if self.status is StatusPartida.EXPIRADA:
            raise EstadoInvalido("Esta sala expirou. Crie uma sala nova.")
        self._exigir_status(StatusPartida.AGUARDANDO, "A partida já começou.")

    def _exigir_status(self, status: StatusPartida, mensagem: str) -> None:
        if self.status is not status:
            raise EstadoInvalido(mensagem)

    def _registrar(self, texto: str) -> None:
        """Toda jogada registrada é uma mudança de estado."""
        self.lances.append(Lance(self.turno, texto))
        self._mudou()

    def _mudou(self) -> None:
        self.versao += 1


def _mesmo_valor(carta: Carta, outra: Carta) -> bool:
    """Mesmo número ou mesma ação, de qualquer cor (H25)."""
    return carta.tipo is outra.tipo and carta.numero == outra.numero
