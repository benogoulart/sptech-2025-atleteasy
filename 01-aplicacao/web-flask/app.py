import hmac
import os
import secrets
from datetime import date, datetime, time, timedelta

from flask import Flask, abort, jsonify, render_template, request, session
from werkzeug.exceptions import HTTPException

from config import Config
from routes_atleta import atleta_bp
from routes_clube import clube_bp
from routes_login import login_bp


def _csrf_token():
    token = session.get('_csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['_csrf_token'] = token
    return token


def _format_date(value):
    if isinstance(value, (date, datetime)):
        return value.strftime('%d/%m/%Y')
    return str(value or '')


def _format_time(value):
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        return f'{total_seconds // 3600:02d}:{(total_seconds % 3600) // 60:02d}'
    if isinstance(value, time):
        return value.strftime('%H:%M')
    return str(value or '')


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if app.config.get('APP_ENV') == 'production' and (
        not app.config.get('SECRET_KEY') or app.config.get('SECRET_KEY') == 'atleteasy-local-development'
    ):
        raise RuntimeError('SECRET_KEY deve ser definido em produção.')
    if app.config.get('APP_ENV') == 'production':
        app.config['SESSION_COOKIE_SECURE'] = True
    app.register_blueprint(login_bp)
    app.register_blueprint(atleta_bp)
    app.register_blueprint(clube_bp)

    @app.before_request
    def validate_csrf():
        if request.method not in {'POST', 'PUT', 'PATCH', 'DELETE'}:
            return None
        expected = session.get('_csrf_token')
        received = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
        if not expected or not received or not hmac.compare_digest(expected.encode(), received.encode()):
            abort(400, description='Token de segurança inválido. Atualize a página e tente novamente.')

    @app.context_processor
    def inject_globals():
        return {
            'csrf_token': _csrf_token,
            'current_user': {
                'nome': session.get('usuario', ''),
                'tipo': session.get('tipo_usuario', ''),
            },
        }

    @app.template_filter('date_br')
    def date_br(value):
        return _format_date(value)

    @app.template_filter('time_br')
    def time_br(value):
        return _format_time(value)

    @app.template_filter('stars')
    def stars(value):
        try:
            rating = int(round(float(value or 0)))
        except (TypeError, ValueError, OverflowError):
            rating = 0
        rating = max(0, min(5, rating))
        return '★' * rating + '☆' * (5 - rating)

    @app.route('/quem-voce')
    def quem_voce():
        return render_template('QuemVoce.html', titulo='Quem é você?', mensagem='Escolha como você vai usar o AtletEasy.')

    @app.route('/health')
    def health():
        return jsonify(status='ok')

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(413)
    def handle_http_error(error):
        return render_template('erro.html', codigo=error.code, mensagem=error.description), error.code

    @app.errorhandler(500)
    def handle_internal_error(error):
        app.logger.exception('Erro interno na aplicação')
        return render_template('erro.html', codigo=500, mensagem='Ocorreu um erro inesperado. Tente novamente.'), 500

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        if isinstance(error, HTTPException):
            return handle_http_error(error)
        app.logger.exception('Erro não tratado na aplicação')
        return render_template('erro.html', codigo=500, mensagem='Ocorreu um erro inesperado. Tente novamente.'), 500

    return app


app = create_app()


if __name__ == '__main__':
    app.run(
        host=os.getenv('FLASK_HOST', '127.0.0.1'),
        port=int(os.getenv('FLASK_PORT', '8080')),
        debug=app.config['DEBUG'],
    )
