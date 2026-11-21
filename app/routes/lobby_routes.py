"""Tela 2 — Partidas (lobby)."""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app.presenters.telas import apresentar_lobby
from app.routes._apoio import casos, jogador_id, login_obrigatorio
from domain.excecoes import ErroDominio
from use_cases.excecoes import NaoEncontrado

# Erros da entrada por código aparecem logo abaixo do campo (H04).
CATEGORIA_ERRO_CODIGO = "erro-codigo"

bp = Blueprint("lobby", __name__, url_prefix="/partidas")


@bp.get("")
@login_obrigatorio
def index():
    casos().encerrar_salas_expiradas.executar()
    lobby = casos().consultar_lobby.executar(jogador_id())
    return render_template("lobby.html", tela=apresentar_lobby(lobby))


@bp.post("")
@login_obrigatorio
def criar():
    partida = casos().criar_partida.executar(
        anfitriao_id=jogador_id(),
        nome=request.form.get("nome", ""),
        max_jogadores=request.form.get("max_jogadores", 10, type=int),
        privada=bool(request.form.get("privada")),
    )
    return redirect(url_for("partida.ver", partida_id=partida.id))


@bp.post("/entrar-por-codigo")
@login_obrigatorio
def entrar_por_codigo():
    casos().encerrar_salas_expiradas.executar()
    try:
        sala = casos().obter_partida.por_codigo(request.form.get("codigo"))
        with current_app.extensions["duno_travas"].da_sala(sala.id):
            partida = casos().entrar_na_partida.executar(
                jogador_id(), partida_id=sala.id
            )
    except (ErroDominio, NaoEncontrado) as erro:
        flash(str(erro), CATEGORIA_ERRO_CODIGO)
        return redirect(url_for("lobby.index"))
    return redirect(url_for("partida.ver", partida_id=partida.id))
