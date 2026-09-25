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
    parse_int,
    parse_time,
    valid_cnpj,
    validate_password,
)

clube_bp = Blueprint('clube', __name__)


def _peneira_form_values():
    return {
        'esporte': clean_text(request.form.get('esportePeneira'), 'Esporte', max_length=80),
        'local': clean_text(request.form.get('localPeneira'), 'Local', max_length=255),
        'data_inicio': parse_date(request.form.get('dataInicio'), 'Data de início'),
        'horario': parse_time(request.form.get('horario'), 'Horário'),
        'quantidade': parse_int(request.form.get('quantidadeMaxima'), 'Quantidade máxima', 1, 500),
        'status': parse_int(request.form.get('status'), 'Status', 0, 1),
        'cep': only_digits(clean_text(request.form.get('cep'), 'CEP', max_length=9)),
    }


def _find_club_peneira(connection, peneira_id):
    with connection.cursor(dictionary=True) as cursor:
        cursor.execute(
            'SELECT * FROM peneira WHERE idPeneira = %s AND idClube = %s',
            (peneira_id, session['usuario_id']),
        )
        return cursor.fetchone()


@clube_bp.route('/cadastro-clube', methods=['GET', 'POST'])
def cadastro_clube():
    if request.method == 'POST':
        try:
            cnpj = only_digits(clean_text(request.form.get('CNPJ'), 'CNPJ', max_length=18))
            if not valid_cnpj(cnpj):
                raise ValueError('CNPJ inválido.')
            nome_clube = clean_text(request.form.get('nomeClube'), 'Nome do clube', max_length=100)
            inscricao_estadual = clean_text(request.form.get('inscricaoEstadual'), 'Inscrição estadual', max_length=30)
            cep = only_digits(clean_text(request.form.get('cep'), 'CEP', max_length=9))
            if len(cep) != 8:
                raise ValueError('CEP deve ter 8 dígitos.')
            endereco = clean_text(request.form.get('endereco'), 'Endereço', max_length=255)
            usuario = clean_text(request.form.get('usuario'), 'Usuário', max_length=80)
            nome_fantasia = clean_text(request.form.get('nomeFantasia'), 'Nome fantasia', max_length=100)
            numero = clean_text(request.form.get('numeroEndereco'), 'Número', max_length=20)
            complemento = clean_text(request.form.get('complemento'), 'Complemento', required=False, max_length=100)
            senha = validate_password(request.form.get('senha'))
            with get_db_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        '''
                        INSERT INTO cadclube (
                            Usuario, Senha, NomeClube, Endereco, CNPJ, CEP,
                            NumeroEndereco, Complemento, nome_fantasia, inscricao_estadual, tipo_usuario
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'clube')
                        ''',
                        (usuario, generate_password_hash(senha), nome_clube, endereco, cnpj, cep, numero, complemento, nome_fantasia, inscricao_estadual),
                    )
                connection.commit()
            flash('Clube cadastrado com sucesso. Faça login para continuar.', 'success')
            return redirect(url_for('login.login'))
        except (ValueError, IntegrityError) as exc:
            if isinstance(exc, IntegrityError):
                current_app.logger.info('Cadastro de clube recusado por dados duplicados')
                message = 'Já existe uma conta com este CNPJ ou usuário.'
            else:
                message = str(exc)
            flash(message, 'warning')
        except Error:
            current_app.logger.exception('Falha ao cadastrar clube')
            flash('Não foi possível concluir o cadastro agora.', 'danger')
    return render_template('CadClube.html')


@clube_bp.route('/paga-clube')
@login_required('clube')
def paga_clube():
    return render_template('pgclube.html')


@clube_bp.route('/home-clube')
@login_required('clube')
def home_clube():
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT COUNT(*) AS total
                    FROM peneira
                    WHERE idClube = %s AND status = 1 AND DataInicio >= CURDATE()
                    ''',
                    (session['usuario_id'],),
                )
                total_peneiras = cursor.fetchone()['total']
                cursor.execute(
                    '''
                    SELECT p.*, c.NomeClube
                    FROM peneira p
                    JOIN cadclube c ON c.idClube = p.idClube
                    WHERE p.idClube = %s
                    ORDER BY p.DataInicio DESC, p.Horario DESC
                    ''',
                    (session['usuario_id'],),
                )
                peneiras = cursor.fetchall()
        return render_template('HomeClube.html', peneiras=peneiras, total_peneiras=total_peneiras)
    except Error:
        current_app.logger.exception('Falha ao carregar painel do clube')
        flash('Não foi possível carregar seu painel agora.', 'danger')
        return render_template('HomeClube.html', peneiras=[], total_peneiras=0)


@clube_bp.route('/ficha-jogo/<int:idPeneira>')
@login_required('clube')
def ficha_jogo(idPeneira):
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT p.idPeneira, p.DataInicio, p.esportePeneira, p.Local, p.CEP, c.NomeClube
                    FROM peneira p
                    JOIN cadclube c ON c.idClube = p.idClube
                    WHERE p.idPeneira = %s AND p.idClube = %s
                    ''',
                    (idPeneira, session['usuario_id']),
                )
                peneira = cursor.fetchone()
                if not peneira:
                    flash('Peneira não encontrada.', 'warning')
                    return redirect(url_for('clube.home_clube'))
                cursor.execute(
                    '''
                    SELECT a.Nome, a.Sobrenome, i.NumeroCamisa, i.Posicao, i.atletaAvaliacao
                    FROM inscricoes ins
                    JOIN cadatleta a ON a.idAtleta = ins.idAtleta
                    LEFT JOIN infoatleta i ON i.idAtleta = a.idAtleta
                    WHERE ins.idPeneira = %s
                    ORDER BY a.Nome, a.Sobrenome
                    ''',
                    (idPeneira,),
                )
                atletas = cursor.fetchall()
        return render_template('fichajogo.html', peneira=peneira, atletas=atletas)
    except Error:
        current_app.logger.exception('Falha ao carregar ficha da peneira')
        flash('Não foi possível carregar a ficha da peneira.', 'danger')
        return redirect(url_for('clube.home_clube'))


@clube_bp.route('/gerenciar-peneira', methods=['GET'])
@login_required('clube')
def gerenciar_peneira():
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    '''
                    SELECT p.*, c.NomeClube,
                           (SELECT COUNT(*) FROM inscricoes WHERE idPeneira = p.idPeneira) AS TotalInscritos
                    FROM peneira p
                    JOIN cadclube c ON c.idClube = p.idClube
                    WHERE p.idClube = %s
                    ORDER BY p.DataInicio DESC, p.Horario DESC
                    ''',
                    (session['usuario_id'],),
                )
                peneiras = cursor.fetchall()
        return render_template('gerenciarPeneira.html', peneiras=peneiras)
    except Error:
        current_app.logger.exception('Falha ao gerenciar peneiras')
        flash('Não foi possível carregar suas peneiras.', 'danger')
        return render_template('gerenciarPeneira.html', peneiras=[])


@clube_bp.route('/criar-peneira', methods=['GET', 'POST'])
@login_required('clube')
def criar_peneira():
    if request.method == 'POST':
        try:
            values = _peneira_form_values()
            if len(values['cep']) != 8:
                raise ValueError('CEP deve ter 8 dígitos.')
            if values['data_inicio'] < date.today():
                raise ValueError('A data de início deve ser hoje ou uma data futura.')
            with get_db_connection() as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        '''
                        INSERT INTO peneira (
                            idClube, esportePeneira, Local, DataInicio, Horario,
                            QuantidadeMaxima, status, CEP
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ''',
                        (
                            session['usuario_id'], values['esporte'], values['local'], values['data_inicio'],
                            values['horario'], values['quantidade'], values['status'], values['cep'],
                        ),
                    )
                connection.commit()
            flash('Peneira cadastrada com sucesso.', 'success')
            return redirect(url_for('clube.gerenciar_peneira'))
        except (ValueError, IntegrityError) as exc:
            if isinstance(exc, IntegrityError):
                message = 'Não foi possível cadastrar a peneira por dados duplicados.'
            else:
                message = str(exc)
            flash(message, 'warning')
        except Error:
            current_app.logger.exception('Falha ao cadastrar peneira')
            flash('Não foi possível cadastrar a peneira agora.', 'danger')
    return render_template('criarPeneira.html')


@clube_bp.route('/editar-peneira/<int:idPeneira>', methods=['GET', 'POST'])
@login_required('clube')
def editar_peneira(idPeneira):
    try:
        with get_db_connection() as connection:
            if request.method == 'POST':
                values = _peneira_form_values()
                if len(values['cep']) != 8:
                    raise ValueError('CEP deve ter 8 dígitos.')
                if values['data_inicio'] < date.today():
                    raise ValueError('A data de início deve ser hoje ou uma data futura.')
                with connection.cursor(dictionary=True) as cursor:
                    cursor.execute(
                        'SELECT idPeneira FROM peneira WHERE idPeneira = %s AND idClube = %s FOR UPDATE',
                        (idPeneira, session['usuario_id']),
                    )
                    if not cursor.fetchone():
                        raise ValueError('Peneira não encontrada.')
                    cursor.execute('SELECT COUNT(*) AS total FROM inscricoes WHERE idPeneira = %s', (idPeneira,))
                    total_inscricoes = cursor.fetchone()['total']
                    if values['quantidade'] < total_inscricoes:
                        raise ValueError('A quantidade máxima não pode ser menor que as inscrições existentes.')
                    cursor.execute(
                        '''
                        UPDATE peneira
                        SET esportePeneira = %s, Local = %s, DataInicio = %s, Horario = %s,
                            QuantidadeMaxima = %s, status = %s, CEP = %s
                        WHERE idPeneira = %s AND idClube = %s
                        ''',
                        (
                            values['esporte'], values['local'], values['data_inicio'], values['horario'],
                            values['quantidade'], values['status'], values['cep'], idPeneira, session['usuario_id'],
                        ),
                    )
                connection.commit()
                flash('Peneira atualizada com sucesso.', 'success')
                return redirect(url_for('clube.gerenciar_peneira'))
            peneira = _find_club_peneira(connection, idPeneira)
        if not peneira:
            flash('Peneira não encontrada.', 'warning')
            return redirect(url_for('clube.gerenciar_peneira'))
        return render_template('criarPeneira.html', peneira=peneira, editando=True)
    except (ValueError, IntegrityError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else 'Não foi possível atualizar a peneira.'
        flash(message, 'warning')
    except Error:
        current_app.logger.exception('Falha ao editar peneira')
        flash('Não foi possível atualizar a peneira agora.', 'danger')
    return redirect(url_for('clube.gerenciar_peneira'))


@clube_bp.route('/excluir-peneira/<int:idPeneira>', methods=['POST'])
@login_required('clube')
def excluir_peneira(idPeneira):
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    'SELECT idPeneira FROM peneira WHERE idPeneira = %s AND idClube = %s FOR UPDATE',
                    (idPeneira, session['usuario_id']),
                )
                if not cursor.fetchone():
                    raise ValueError('Peneira não encontrada.')
                cursor.execute('SELECT COUNT(*) AS total FROM inscricoes WHERE idPeneira = %s', (idPeneira,))
                if cursor.fetchone()['total']:
                    raise ValueError('Não é possível excluir uma peneira com atletas inscritos.')
                cursor.execute(
                    'DELETE FROM peneira WHERE idPeneira = %s AND idClube = %s',
                    (idPeneira, session['usuario_id']),
                )
            connection.commit()
        flash('Peneira excluída com sucesso.', 'success')
    except ValueError as exc:
        flash(str(exc), 'warning')
    except Error:
        current_app.logger.exception('Falha ao excluir peneira')
        flash('Não foi possível excluir a peneira agora.', 'danger')
    return redirect(url_for('clube.gerenciar_peneira'))


@clube_bp.route('/atletas-inscritos/<int:idPeneira>')
@login_required('clube')
def atletas_inscritos(idPeneira):
    try:
        with get_db_connection() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    'SELECT idPeneira FROM peneira WHERE idPeneira = %s AND idClube = %s',
                    (idPeneira, session['usuario_id']),
                )
                if not cursor.fetchone():
                    flash('Peneira não encontrada.', 'warning')
                    return redirect(url_for('clube.home_clube'))
                cursor.execute(
                    '''
                    SELECT a.Nome, a.Sobrenome, a.DataDeNascimento,
                           CONCAT(LEFT(REPLACE(a.CPF, '-', ''), 3), '***', RIGHT(REPLACE(a.CPF, '-', ''), 2)) AS CPF,
                           i.Posicao, i.Altura, i.Peso, i.Experiencia,
                           i.Velocidade, i.Tecnica, i.VisaoDeJogo, i.Gols, i.Assistencias, i.Cartoes
                    FROM inscricoes ins
                    JOIN cadatleta a ON a.idAtleta = ins.idAtleta
                    LEFT JOIN infoatleta i ON i.idAtleta = a.idAtleta
                    WHERE ins.idPeneira = %s
                    ORDER BY a.Nome, a.Sobrenome
                    ''',
                    (idPeneira,),
                )
                atletas = cursor.fetchall()
        if not atletas:
            flash('Nenhum atleta inscrito nesta peneira.', 'info')
            return redirect(url_for('clube.home_clube'))
        return render_template('atletasInscritos.html', atletas=atletas, idPeneira=idPeneira)
    except Error:
        current_app.logger.exception('Falha ao carregar atletas inscritos')
        flash('Não foi possível carregar os atletas inscritos.', 'danger')
        return redirect(url_for('clube.home_clube'))
