"""Fábrica da aplicação Flask (camada de frameworks & drivers)."""

import os
from datetime import timedelta
from typing import Optional

from flask import Flask, flash, redirect, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from app.container import (
    criar_notificador_tempo_real,
    montar_casos_de_uso,
)
from app.presenters.avatares import avatar_vm
from app.travas import TravasPorSala
from app.routes import registrar_rotas
from domain.excecoes import ErroDominio
from use_cases.excecoes import NaoEncontrado

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(config: Optional[dict] = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("DUNO_SECRET_KEY", "dev-troque-esta-chave"),
        DATABASE=os.environ.get("DUNO_DB", os.path.join(RAIZ, "duno.db")),
        # H01: o perfil de convidado fica salvo no dispositivo.
        PERMANENT_SESSION_LIFETIME=timedelta(days=365),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # EN01/DoD: em homologação e produção, só WebSocket criptografado
        # (WSS). Atrás de um proxy reverso com TLS, DUNO_PROXY_REVERSO=1
        # faz o Flask confiar no cabeçalho X-Forwarded-Proto do proxy.
        EXIGIR_WSS=os.environ.get("DUNO_EXIGIR_WSS") == "1",
        PROXY_REVERSO=os.environ.get("DUNO_PROXY_REVERSO") == "1",
    )
    if config:
        app.config.update(config)
    if app.config["PROXY_REVERSO"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

    notificador = app.config.get("NOTIFICADOR") or (
        criar_notificador_tempo_real()
    )
    app.extensions["duno_canais"] = notificador
    app.extensions["duno_travas"] = TravasPorSala()

    app.extensions["duno"] = montar_casos_de_uso(
        app.config["DATABASE"],
        embaralhador=app.config.get("EMBARALHADOR"),
        gerador_codigo=app.config.get("GERADOR_CODIGO"),
        relogio=app.config.get("RELOGIO"),
        sorteador=app.config.get("SORTEADOR"),
        notificador=notificador,
    )
    registrar_rotas(app)
    _registrar_tratamento_de_erros(app)
    _registrar_contexto_dos_templates(app)
    return app


def _registrar_tratamento_de_erros(app: Flask) -> None:
    @app.errorhandler(ErroDominio)
    @app.errorhandler(NaoEncontrado)
    def _mostrar_erro(erro):
        flash(str(erro), "erro")
        if request.method == "GET" or not request.referrer:
            destino = (
                "lobby.index" if "jogador_id" in session else "auth.entrar"
            )
            return redirect(url_for(destino))
        return redirect(request.referrer)


def _registrar_contexto_dos_templates(app: Flask) -> None:
    @app.context_processor
    def _jogador_atual():
        if "jogador_id" not in session:
            return {"jogador_atual": None}
        return {
            "jogador_atual": {
                "id": session["jogador_id"],
                "apelido": session["apelido"],
                "avatar": avatar_vm(session.get("avatar", 0)),
            }
        }
