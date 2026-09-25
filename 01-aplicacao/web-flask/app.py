import os
from flask import Flask, render_template, request, redirect, flash, url_for, session
import mysql.connector
from mysql.connector import Error
from datetime import datetime, timedelta
from config import db_config
from routes_login import login_bp
from routes_atleta import atleta_bp
from routes_clube import clube_bp


app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY') or os.urandom(32)
app.register_blueprint(login_bp)
app.register_blueprint(atleta_bp)
app.register_blueprint(clube_bp)

@app.route('/quem-voce')
def quem_voce():
    # Definindo o título e a mensagem dinamicamente
    titulo = "Quem é você?"
    mensagem = "Escolha uma das opções abaixo para continuar o cadastro."

    # Renderizando o template HTML e passando os valores de título e mensagem
    return render_template('QuemVoce.html', titulo=titulo, mensagem=mensagem)

if __name__ == '__main__':
    app.run(host='localhost', port=8080, debug=True)