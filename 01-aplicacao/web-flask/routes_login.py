from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error
from werkzeug.security import check_password_hash

from db import get_db_connection
from validators import clean_text

login_bp = Blueprint('login', __name__)


@login_bp.route('/')
def home():
    return render_template('login.html')


@login_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        try:
            username = clean_text(request.form.get('usuario'), 'Usuário', max_length=80)
            password = str(request.form.get('senha') or '')
            with get_db_connection() as connection:
                with connection.cursor(dictionary=True) as cursor:
                    cursor.execute(
                        'SELECT idAtleta AS id, Usuario, Senha FROM cadatleta WHERE Usuario = %s',
                        (username,),
                    )
                    account = cursor.fetchone()
                    account_type = 'atleta'
                    if not account:
                        cursor.execute(
                            'SELECT idClube AS id, Usuario, Senha FROM cadclube WHERE Usuario = %s',
                            (username,),
                        )
                        account = cursor.fetchone()
                        account_type = 'clube'
            if account and check_password_hash(account['Senha'], password):
                session.clear()
                session['usuario'] = account['Usuario']
                session['usuario_id'] = account['id']
                session['tipo_usuario'] = account_type
                session.permanent = True
                endpoint = 'atleta.home_atleta' if account_type == 'atleta' else 'clube.home_clube'
                flash('Login realizado com sucesso.', 'success')
                return redirect(url_for(endpoint))
            flash('Usuário ou senha incorretos.', 'danger')
        except ValueError as exc:
            flash(str(exc), 'warning')
        except Error:
            flash('Não foi possível acessar o banco agora. Tente novamente em instantes.', 'danger')
    return render_template('login.html')


@login_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('Você saiu da sua conta.', 'info')
    return redirect(url_for('login.login'))
