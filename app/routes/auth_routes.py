"""Tela 1 — Criar perfil (H01)."""

from flask import Blueprint, redirect, render_template, request, session
from flask import url_for

from app.presenters.avatares import todos_os_avatares
from app.routes._apoio import casos
from domain.jogador import APELIDO_MAX, APELIDO_MIN

bp = Blueprint("auth", __name__)


@bp.get("/")
def entrar():
    if "jogador_id" in session:
        return redirect(url_for("lobby.index"))
    return render_template(
        "entrar.html",
        avatares=todos_os_avatares(),
        apelido_min=APELIDO_MIN,
        apelido_max=APELIDO_MAX,
    )


@bp.post("/perfil")
def criar_perfil():
    jogador = casos().criar_perfil.executar(
        request.form.get("apelido", ""),
        request.form.get("avatar", 0, type=int),
    )
    session.clear()
    session.permanent = True
    session["jogador_id"] = jogador.id
    session["apelido"] = jogador.apelido
    session["avatar"] = jogador.avatar
    return redirect(url_for("lobby.index"))


@bp.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("auth.entrar"))
