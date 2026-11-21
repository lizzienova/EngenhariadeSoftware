from flask import Flask

from app.routes import (
    auth_routes,
    historico_routes,
    lobby_routes,
    partida_routes,
    tempo_real_routes,
)


def registrar_rotas(app: Flask) -> None:
    app.register_blueprint(auth_routes.bp)
    app.register_blueprint(lobby_routes.bp)
    app.register_blueprint(partida_routes.bp)
    app.register_blueprint(historico_routes.bp)
    app.register_blueprint(tempo_real_routes.bp)
