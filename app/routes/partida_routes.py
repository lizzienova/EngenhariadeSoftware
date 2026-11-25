"""Telas 3 a 6 — Sala de espera, mesa, escolha de cor e fim."""

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)

from app.presenters.mesa import apresentar_escolha_de_cor, apresentar_mesa
from app.presenters.telas import apresentar_fim, apresentar_sala
from app.routes._apoio import (
    casos,
    jogador_id,
    login_obrigatorio,
    uma_acao_por_vez_na_sala,
)
from domain.excecoes import EstadoInvalido, JogadaInvalida
from use_cases.excecoes import NaoEncontrado
from domain.partida import MotivoRemocao, Partida, StatusPartida

bp = Blueprint("partida", __name__, url_prefix="/partidas/<int:partida_id>")


def _voltar(partida_id: int):
    return redirect(url_for("partida.ver", partida_id=partida_id))


def _aviso_de_remocao(partida: Partida, motivo: MotivoRemocao) -> str:
    if motivo is MotivoRemocao.AUSENCIA:
        return (
            "Você saiu da partida por ficar "
            f"{partida.regras.faltas_para_remover} vezes seguidas sem jogar."
        )
    return "O anfitrião removeu você desta sala."


@bp.get("")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def ver(partida_id: int):
    casos().encerrar_salas_expiradas.executar()
    casos().resolver_janela_do_nove.executar(partida_id)
    casos().controlar_tempo_da_vez.executar(partida_id)
    partida = casos().executar_jogadas_dos_robos.executar(partida_id)
    eu = jogador_id()
    motivo = partida.motivo_da_remocao(eu)
    if motivo is not None:
        # Uma tela própria (e não flash + redirecionamento): a mesa busca
        # a página por fetch, e o aviso se perderia no caminho.
        return render_template(
            "removido.html",
            nome=partida.nome,
            aviso=_aviso_de_remocao(partida, motivo),
        )
    if partida.status is StatusPartida.EXPIRADA:
        flash(
            "A sala ficou 30 minutos sem a partida começar e foi encerrada.",
            "info",
        )
        return redirect(url_for("lobby.index"))
    if partida.status is StatusPartida.AGUARDANDO:
        return render_template("sala.html", tela=apresentar_sala(partida, eu))
    if not partida.tem_jogador(eu):
        raise EstadoInvalido("Essa partida já começou sem você.")
    if partida.status is StatusPartida.EM_ANDAMENTO:
        segundos = casos().controlar_tempo_da_vez.segundos_restantes(partida)
        mesa = apresentar_mesa(partida, eu, segundos)
        return render_template("mesa.html", mesa=mesa)
    return render_template("fim.html", tela=apresentar_fim(partida, eu))


@bp.get("/versao")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def versao(partida_id: int):
    """EN01: a tela consulta a versão a cada segundo; a consulta também
    é o sinal de presença. Só quem está na sala pode consultar."""
    try:
        atual = casos().sinalizar_presenca.executar(jogador_id(), partida_id)
    except NaoEncontrado as erro:
        return jsonify(erro=str(erro)), 404
    except EstadoInvalido as erro:
        return jsonify(erro=str(erro)), 403
    resposta = jsonify(versao=atual)
    resposta.headers["Cache-Control"] = "no-store"
    return resposta


@bp.post("/entrar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def entrar(partida_id: int):
    casos().encerrar_salas_expiradas.executar()
    casos().entrar_na_partida.executar(jogador_id(), partida_id=partida_id)
    return _voltar(partida_id)


@bp.post("/sair")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def sair(partida_id: int):
    casos().sair_da_partida.executar(jogador_id(), partida_id)
    return redirect(url_for("lobby.index"))


@bp.post("/remover")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def remover(partida_id: int):
    """HU9: o anfitrião tira alguém da sala de espera ou da mesa."""
    alvo = request.form.get("alvo", type=int)
    if alvo is None:
        raise EstadoInvalido("Escolha quem você quer remover.")
    casos().expulsar_jogador.executar(jogador_id(), partida_id, alvo)
    return _voltar(partida_id)


@bp.post("/robos")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def adicionar_robo(partida_id: int):
    casos().adicionar_robo.executar(jogador_id(), partida_id)
    return _voltar(partida_id)


@bp.post("/iniciar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def iniciar(partida_id: int):
    casos().iniciar_partida.executar(jogador_id(), partida_id)
    return _voltar(partida_id)


@bp.post("/jogar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def jogar(partida_id: int):
    carta_id = request.form.get("carta_id", type=int)
    cor = request.form.get("cor")
    if carta_id is None:
        raise JogadaInvalida("Selecione uma carta da sua mão.")
    if not cor and _eh_curinga(partida_id, carta_id):
        return redirect(
            url_for(
                "partida.escolher_cor", partida_id=partida_id, carta=carta_id
            )
        )
    casos().jogar_carta.executar(jogador_id(), partida_id, carta_id, cor)
    return _voltar(partida_id)


@bp.post("/descartar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def descartar(partida_id: int):
    """H25: uma carta ou várias de mesmo valor, na ordem escolhida."""
    carta_ids = _cartas_selecionadas()
    cor = request.form.get("cor")
    if not carta_ids:
        raise JogadaInvalida("Selecione uma carta da sua mão.")
    if not cor and any(_eh_curinga(partida_id, c) for c in carta_ids):
        return redirect(
            url_for(
                "partida.escolher_cor",
                partida_id=partida_id,
                cartas=",".join(str(c) for c in carta_ids),
            )
        )
    casos().descartar_cartas.executar(
        jogador_id(), partida_id, carta_ids, cor
    )
    return _voltar(partida_id)


@bp.post("/denunciar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def denunciar(partida_id: int):
    alvo = request.form.get("alvo", type=int)
    if alvo is None:
        raise JogadaInvalida("Escolha quem você quer denunciar.")
    casos().denunciar_duno.executar(jogador_id(), partida_id, alvo)
    return _voltar(partida_id)


@bp.get("/escolher-cor")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def escolher_cor(partida_id: int):
    partida = casos().obter_partida.executar(partida_id)
    carta_ids = _ids(request.args.get("cartas") or request.args.get("carta"))
    tela = apresentar_escolha_de_cor(partida, jogador_id(), carta_ids)
    return render_template("escolher_cor.html", tela=tela)


@bp.post("/comprar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def comprar(partida_id: int):
    casos().comprar_carta.executar(jogador_id(), partida_id)
    return _voltar(partida_id)


@bp.post("/cortar")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def cortar(partida_id: int):
    selecionadas = _cartas_selecionadas()
    if len(selecionadas) != 1:
        raise JogadaInvalida("Selecione a carta idêntica para cortar.")
    carta_id = selecionadas[0]
    casos().cortar_carta.executar(jogador_id(), partida_id, carta_id)
    return _voltar(partida_id)


@bp.post("/bater")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def bater(partida_id: int):
    casos().bater_na_mesa.executar(jogador_id(), partida_id)
    return _voltar(partida_id)


@bp.post("/duno")
@login_obrigatorio
@uma_acao_por_vez_na_sala
def avisar_duno(partida_id: int):
    casos().avisar_duno.executar(jogador_id(), partida_id)
    return _voltar(partida_id)


def _ids(texto) -> list:
    """'12,7,30' -> [12, 7, 30]; ignora o que não for número."""
    return [int(p) for p in (texto or "").split(",") if p.strip().isdigit()]


def _cartas_selecionadas() -> list:
    """Cartas na ordem em que o jogador clicou (campo "ordem", preenchido
    pela tela) ou, sem JavaScript, na ordem da mão."""
    ordem = _ids(request.form.get("ordem"))
    return ordem or request.form.getlist("carta_id", type=int)


def _eh_curinga(partida_id: int, carta_id: int) -> bool:
    """Só leva à escolha de cor quem está na vez; fora da vez, a jogada
    segue para o caso de uso, que a recusa com a mensagem certa."""
    partida = casos().obter_partida.executar(partida_id)
    if not partida.eh_vez_de(jogador_id()):
        return False
    return partida.participante(jogador_id()).carta(carta_id).eh_curinga
