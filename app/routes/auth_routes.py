"""Tela 1 — Entrar."""

from flask import Blueprint, redirect, render_template, request, session
from flask import url_for

from app.routes._apoio import casos

bp = Blueprint("auth", __name__)


@bp.get("/")
def entrar():
    if "jogador_id" in session:
        return redirect(url_for("lobby.index"))
    return render_template("entrar.html")


@bp.post("/entrar")
def fazer_login():
    jogador = casos().entrar_jogador.executar(request.form.get("apelido", ""))
    session.clear()
    session["jogador_id"] = jogador.id
    session["apelido"] = jogador.apelido
    return redirect(url_for("lobby.index"))


@bp.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("auth.entrar"))
