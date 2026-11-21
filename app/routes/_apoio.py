"""Utilidades compartilhadas pelos controladores (rotas)."""

from functools import wraps

from flask import current_app, flash, redirect, session, url_for

from app.container import CasosDeUso


def casos() -> CasosDeUso:
    return current_app.extensions["duno"]


def jogador_id() -> int:
    return session["jogador_id"]


def uma_acao_por_vez_na_sala(view):
    """EN04: serializa as ações de cada sala (ver app/travas.py)."""

    @wraps(view)
    def _envolvida(*args, **kwargs):
        travas = current_app.extensions["duno_travas"]
        with travas.da_sala(kwargs["partida_id"]):
            return view(*args, **kwargs)

    return _envolvida


def login_obrigatorio(view):
    @wraps(view)
    def _envolvida(*args, **kwargs):
        if "jogador_id" not in session:
            flash("Entre com seu apelido para continuar.", "info")
            return redirect(url_for("auth.entrar"))
        return view(*args, **kwargs)

    return _envolvida
