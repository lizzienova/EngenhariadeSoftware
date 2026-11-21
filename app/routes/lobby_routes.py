"""Tela 2 — Partidas (lobby)."""

from flask import Blueprint, redirect, render_template, request, url_for

from app.presenters.telas import apresentar_lobby
from app.routes._apoio import casos, jogador_id, login_obrigatorio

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
    partida = casos().entrar_na_partida.executar(
        jogador_id(), codigo=request.form.get("codigo", "")
    )
    return redirect(url_for("partida.ver", partida_id=partida.id))
