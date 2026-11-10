"""Utilidades compartilhadas pelos controladores (rotas)."""

from functools import wraps

from flask import current_app, flash, redirect, session, url_for

from app.container import CasosDeUso


def casos() -> CasosDeUso:
    return current_app.extensions["duno"]


def jogador_id() -> int:
    return session["jogador_id"]


def login_obrigatorio(view):
    @wraps(view)
    def _envolvida(*args, **kwargs):
        if "jogador_id" not in session:
            flash("Entre com seu apelido para continuar.", "info")
            return redirect(url_for("auth.entrar"))
        return view(*args, **kwargs)

    return _envolvida
