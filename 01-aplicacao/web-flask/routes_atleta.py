from datetime import date

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error, IntegrityError
from werkzeug.security import generate_password_hash

from auth import login_required
from db import get_db_connection
from validators import (
    clean_text,
    only_digits,
    parse_date,
    parse_decimal,
    parse_int,
    valid_cpf,
    validate_password,
)

atleta_bp = Blueprint('atleta', __name__)


def _parse_profile_form():
    return {
        'posicao': clean_text(request.form.get('Posicao'), 'Posição', max_length=80),
        'altura': parse_decimal(request.form.get('Altura'), 'Altura', 0.5, 2.5),
        'peso': parse_decimal(request.form.get('Peso'), 'Peso', 20, 250),
        'experiencia': parse_decimal(request.form.get('Experiencia'), 'Experiência', 0, 60),
        'sobre_mim': clean_text(request.form.get('SobreMim'), 'Sobre mim', max_length=1000),
        'velocidade': parse_int(request.form.get('Velocidade'), 'Velocidade', 0, 5),
        'tecnica': parse_int(request.form.get('Tecnica'), 'Técnica', 0, 5),
        'visao_de_jogo': parse_int(request.form.get('VisaoDeJogo'), 'Visão de jogo', 0, 5),
        'gols': parse_int(request.form.get('Gols'), 'Gols', 0),
        'assistencias': parse_int(request.form.get('Assistencias'), 'Assistências', 0),
        'cartoes': parse_int(request.form.get('Cartoes'), 'Cartões', 0),
    }


@atleta_bp.route('/cadastro-atleta', methods=['GET', 'POST'])
def cadastro_atleta():
    if request.method == 'POST':
        try:
            nome = clean_text(request.form.get('nomeAtleta'), 'Nome', max_length=100)
            sobrenome = clean_text(request.form.get('sobrenome'), 'Sobrenome', max_length=100)
            cpf = only_digits(clean_text(request.form.get('cpf'), 'CPF', max_length=14))
            if not valid_cpf(cpf):
                raise ValueError('CPF inválido.')
            data_nascimento = parse_date(request.form.get('dataNascimento'), 'Data de nascimento')
            if data_nascimento > date.today():
                raise ValueError('Data de nascimento inválida.')
            cep = only_digits(clean_text(request.form.get('cep'), 'CEP', max_length=9))
            if len(cep) != 8:
                raise ValueError('CEP deve ter 8 dígitos.')
            endereco = clean_text(request.form.get('endereco'), 'Endereço', max_length=255)
            numero = clean_text(request.form.get('numeroEndereco'), 'Número', max_length=20)
            complemento = clean_text(request.form.get('complemento'), 'Complemento', required=False, max_length=100)
            usuario = clean_text(request.form.get('usuario'), 'Usuário', max_length=80)
            senha = validate_password(request.form.get('senha'))
            password_hash = generate_password_hash(senha)
            with get_db_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        '''
                        INSERT INTO cadatleta (
                            Nome, Sobrenome, CPF, DataDeNascimento, CEP,
                            Endereco, NumeroEndereco, Complemento, Usuario, Senha
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        ''',
                        (nome, sobrenome, cpf, data_nascimento, cep, endereco, numero, complemento, usuario, password_hash),
                    )
                    atleta_id = cursor.lastrowid
                    cursor.execute('INSERT INTO infoatleta (idAtleta) VALUES (%s)', (atleta_id,))
                connection.commit()
            flash('Atleta cadastrado com sucesso. Faça login para continuar.', 'success')
            return redirect(url_for('login.login'))
        except (ValueError, IntegrityError) as exc:
            if isinstance(exc, IntegrityError):
                current_app.logger.info('Cadastro de atleta recusado por dados duplicados')
                message = 'Já existe uma conta com este CPF ou usuário.'
            else:
                message = str(exc)
            flash(message, 'warning')
        except Error:
            current_app.logger.exception('Falha ao cadastrar atleta')
            flash('Não foi possível concluir o cadastro agora.', 'danger')
    return render_template('cadatleta.html')


@atleta_bp.route('/paga-atleta')
@login_required('atleta')
def paga_atleta():
    return render_template('pgatleta.html')


@atleta_bp.route('/home-atleta')
@login_required('atleta')
def home_atleta():
    total_peneiras = 0
    total_inscricoes = 0
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    'SELECT COUNT(*) AS total FROM peneira WHERE status = 1 AND DataInicio >= CURDATE()'
                )
                total_peneiras = cursor.fetchone()['total']
                cursor.execute(
                    'SELECT COUNT(*) AS total FROM inscricoes WHERE idAtleta = %s',
                    (session['usuario_id'],),
                )
                total_inscricoes = cursor.fetchone()['total']
    except Error:
        current_app.logger.exception('Falha ao carregar resumo do atleta')
    return render_template(
        'HomeAtleta.html',
        total_peneiras=total_peneiras,
        total_inscricoes=total_inscricoes,
    )


@atleta_bp.route('/perfil-atleta')
@login_required('atleta')
def perfil_atleta():
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT c.Nome, c.Sobrenome, c.DataDeNascimento, c.Endereco, c.CPF, c.CEP,
                           c.NumeroEndereco, c.Complemento,
                           i.Posicao, i.Altura, i.Peso, i.Experiencia, i.SobreMim,
                           i.Velocidade, i.Tecnica, i.VisaoDeJogo, i.Gols, i.Assistencias, i.Cartoes,
                           TIMESTAMPDIFF(YEAR, c.DataDeNascimento, CURDATE()) AS Idade,
                           CONCAT_WS(', ', c.Endereco, c.NumeroEndereco, c.Complemento) AS Localizacao
                    FROM cadatleta c
                    LEFT JOIN infoatleta i ON i.idAtleta = c.idAtleta
                    WHERE c.idAtleta = %s
                    ''',
                    (session['usuario_id'],),
                )
                atleta = cursor.fetchone()
        if not atleta:
            flash('Perfil de atleta não encontrado.', 'danger')
            return redirect(url_for('atleta.home_atleta'))
        return render_template('perfilAtleta.html', atleta=atleta)
    except Error:
        current_app.logger.exception('Falha ao carregar perfil do atleta')
        flash('Não foi possível carregar seu perfil agora.', 'danger')
        return redirect(url_for('atleta.home_atleta'))


@atleta_bp.route('/editar-perfil', methods=['GET', 'POST'])
@login_required('atleta')
def editar_perfil():
    try:
        with get_db_connection() as connection:
            if request.method == 'POST':
                profile = _parse_profile_form()
                with connection.cursor() as cursor:
                    cursor.execute(
                        '''
                        UPDATE infoatleta
                        SET Posicao = %s, Altura = %s, Peso = %s, Experiencia = %s,
                            SobreMim = %s, Velocidade = %s, Tecnica = %s, VisaoDeJogo = %s,
                            Gols = %s, Assistencias = %s, Cartoes = %s
                        WHERE idAtleta = %s
                        ''',
                        (
                            profile['posicao'], profile['altura'], profile['peso'], profile['experiencia'],
                            profile['sobre_mim'], profile['velocidade'], profile['tecnica'], profile['visao_de_jogo'],
                            profile['gols'], profile['assistencias'], profile['cartoes'], session['usuario_id'],
                        ),
                    )
                connection.commit()
                flash('Perfil atualizado com sucesso.', 'success')
                return redirect(url_for('atleta.perfil_atleta'))
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT Posicao, Altura, Peso, Experiencia, SobreMim,
                           Velocidade, Tecnica, VisaoDeJogo, Gols, Assistencias, Cartoes
                    FROM infoatleta WHERE idAtleta = %s
                    ''',
                    (session['usuario_id'],),
                )
                atleta = cursor.fetchone()
        return render_template('editarperfil.html', atleta=atleta or {})
    except ValueError as exc:
        flash(str(exc), 'warning')
        return render_template('editarperfil.html', atleta={})
    except Error:
        current_app.logger.exception('Falha ao editar perfil do atleta')
        flash('Não foi possível salvar seu perfil agora.', 'danger')
        return redirect(url_for('atleta.perfil_atleta'))


@atleta_bp.route('/inscrever-peneira', methods=['POST'])
@login_required('atleta')
def inscrever_peneira():
    try:
        peneira_id = parse_int(request.form.get('idPeneira'), 'Peneira', 1)
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT p.idPeneira, p.status, p.QuantidadeMaxima, p.DataInicio,
                           (SELECT COUNT(*) FROM inscricoes WHERE idPeneira = p.idPeneira) AS TotalInscritos
                    FROM peneira p
                    WHERE p.idPeneira = %s
                    FOR UPDATE
                    ''',
                    (peneira_id,),
                )
                peneira = cursor.fetchone()
                if not peneira:
                    raise ValueError('Peneira não encontrada.')
                if peneira['status'] != 1 or peneira['DataInicio'] < date.today():
                    raise ValueError('Esta peneira não está mais disponível.')
                if peneira['TotalInscritos'] >= peneira['QuantidadeMaxima']:
                    raise ValueError('Esta peneira atingiu o limite de vagas.')
                cursor.execute(
                    'INSERT INTO inscricoes (idAtleta, idPeneira) VALUES (%s, %s)',
                    (session['usuario_id'], peneira_id),
                )
            connection.commit()
        flash('Inscrição realizada com sucesso.', 'success')
    except (ValueError, IntegrityError) as exc:
        if isinstance(exc, IntegrityError):
            message = 'Você já está inscrito nesta peneira.'
        else:
            message = str(exc)
        flash(message, 'warning')
    except Error:
        current_app.logger.exception('Falha ao inscrever atleta em peneira')
        flash('Não foi possível realizar sua inscrição agora.', 'danger')
    return redirect(url_for('atleta.visualizar_peneiras'))


@atleta_bp.route('/visualizar-peneiras')
@login_required('atleta')
def visualizar_peneiras():
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT p.idPeneira, c.NomeClube, p.esportePeneira, p.Local, p.DataInicio,
                           p.Horario, p.QuantidadeMaxima, p.status, p.CEP,
                           COUNT(i.idInscricao) AS TotalInscritos
                    FROM peneira p
                    JOIN cadclube c ON c.idClube = p.idClube
                    LEFT JOIN inscricoes i ON i.idPeneira = p.idPeneira
                    WHERE p.status = 1 AND p.DataInicio >= CURDATE()
                    GROUP BY p.idPeneira, c.NomeClube, p.esportePeneira, p.Local, p.DataInicio,
                             p.Horario, p.QuantidadeMaxima, p.status, p.CEP
                    ORDER BY p.DataInicio, p.Horario
                    '''
                )
                peneiras = cursor.fetchall()
        return render_template('visualizarPeneiras.html', peneiras=peneiras)
    except Error:
        current_app.logger.exception('Falha ao carregar peneiras')
        flash('Não foi possível carregar as peneiras agora.', 'danger')
        return render_template('visualizarPeneiras.html', peneiras=[])
