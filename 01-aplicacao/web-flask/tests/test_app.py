import unittest
from contextlib import contextmanager
from datetime import date, time
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from app import create_app
from validators import (
    clean_text,
    only_digits,
    parse_date,
    parse_decimal,
    parse_int,
    parse_time,
    valid_cnpj,
    valid_cpf,
    validate_password,
)


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection
        self.lastrowid = 1
        self._result = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, statement, parameters=()):
        query = ' '.join(str(statement).lower().split())
        if 'insert into cadatleta' in query or 'insert into cadclube' in query or 'insert into peneira' in query:
            self._result = None
            return
        if 'insert into infoatleta' in query or 'insert into inscricoes' in query or query.startswith('update '):
            self._result = None
            return
        if 'from cadatleta' in query and 'where c.idatleta' in query:
            self._result = self.connection.profile
            return
        if 'from infoatleta' in query and 'where idatleta' in query:
            self._result = self.connection.profile
            return
        if 'from cadatleta' in query and 'where usuario' in query:
            self._result = self.connection.account
            return
        if 'from cadclube' in query and 'where usuario' in query:
            self._result = self.connection.account
            return
        if query.startswith('select count(*)'):
            self._result = {'total': 0}
            return
        if 'from peneira' in query and (
            query.startswith('select * from peneira where')
            or query.startswith('select idpeneira from peneira where')
            or (query.startswith('select p.idpeneira') and 'group by' not in query)
        ):
            self._result = self.connection.peneira
            return
        if 'from peneira' in query:
            self._result = [self.connection.peneira]
            return
        if 'from inscricoes' in query:
            self._result = self.connection.atletas
            return
        self._result = None

    def fetchone(self):
        if isinstance(self._result, list):
            return self._result[0] if self._result else None
        return self._result

    def fetchall(self):
        if isinstance(self._result, list):
            return self._result
        return [] if self._result is None else [self._result]


class FakeConnection:
    def __init__(self, account=None):
        self.account = account
        self.profile = {
            'Nome': 'Ana',
            'Sobrenome': 'Souza',
            'DataDeNascimento': date(2000, 1, 1),
            'Endereco': 'Rua Central',
            'CPF': '12345678909',
            'CEP': '01001000',
            'NumeroEndereco': '10',
            'Complemento': '',
            'Posicao': 'Atacante',
            'Altura': Decimal('1.70'),
            'Peso': Decimal('65.00'),
            'Experiencia': Decimal('3.0'),
            'SobreMim': 'Jogo com estratégia.',
            'Velocidade': 4,
            'Tecnica': 5,
            'VisaoDeJogo': 4,
            'Gols': 7,
            'Assistencias': 3,
            'Cartoes': 1,
            'atletaAvaliacao': Decimal('4.5'),
            'Idade': 25,
            'Localizacao': 'Rua Central, 10',
        }
        self.peneira = {
            'idPeneira': 1,
            'idClube': 2,
            'NomeClube': 'Clube Teste',
            'esportePeneira': 'Futebol',
            'Local': 'Estádio Central',
            'DataInicio': date.today(),
            'Horario': time(10, 0),
            'QuantidadeMaxima': 30,
            'status': 1,
            'CEP': '01001000',
            'TotalInscritos': 1,
        }
        self.atletas = [{
            'Nome': 'Ana',
            'Sobrenome': 'Souza',
            'DataDeNascimento': date(2000, 1, 1),
            'CPF': '123***09',
            'Posicao': 'Atacante',
            'Altura': Decimal('1.70'),
            'Peso': Decimal('65.00'),
            'Experiencia': Decimal('3.0'),
            'Velocidade': 4,
            'Tecnica': 5,
            'VisaoDeJogo': 4,
            'Gols': 7,
            'Assistencias': 3,
            'Cartoes': 1,
            'NumeroCamisa': 10,
            'atletaAvaliacao': Decimal('4.5'),
        }]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def cursor(self, dictionary=False):
        return FakeCursor(self)

    def commit(self):
        return None

    def rollback(self):
        return None

    def is_connected(self):
        return True

    def close(self):
        return None


@contextmanager
def fake_connection(account=None):
    connection = FakeConnection(account)
    yield connection


class ValidatorTests(unittest.TestCase):
    def test_document_validators_accept_valid_values(self):
        self.assertTrue(valid_cpf('529.982.247-25'))
        self.assertTrue(valid_cnpj('11.222.333/0001-81'))
        self.assertEqual(only_digits('529.982.247-25'), '52998224725')
        self.assertEqual(clean_text('  Ana  ', 'Nome'), 'Ana')
        self.assertEqual(parse_date('2000-01-01', 'Data'), date(2000, 1, 1))
        self.assertEqual(parse_time('10:30', 'Horário'), time(10, 30))
        self.assertEqual(parse_int('3', 'Gols', 0, 10), 3)
        self.assertEqual(parse_decimal('1.70', 'Altura'), Decimal('1.70'))
        self.assertEqual(validate_password('Senha123'), 'Senha123')

    def test_document_validators_reject_invalid_values(self):
        self.assertFalse(valid_cpf('111.111.111-11'))
        self.assertFalse(valid_cnpj('11.111.111/1111-11'))
        with self.assertRaises(ValueError):
            validate_password('curta')
        with self.assertRaises(ValueError):
            parse_int('11', 'Gols', 0, 10)
        with self.assertRaises(ValueError):
            parse_decimal('NaN', 'Altura')


class ApplicationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({'TESTING': True})
        self.client = self.app.test_client()

    def test_public_pages_and_health_endpoint(self):
        for path in ('/', '/login', '/quem-voce', '/cadastro-atleta', '/cadastro-clube', '/health'):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get('/nao-existe').status_code, 404)
        self.assertEqual(self.client.get('/logout').status_code, 405)

    def test_club_registration_form_uses_expected_password_field(self):
        template_path = Path(__file__).resolve().parents[1] / 'templates' / 'CadClube.html'
        template = template_path.read_text(encoding='utf-8')
        self.assertIn('name="senha"', template)
        self.assertNotIn('name="Senha"', template)

    def test_production_requires_explicit_secret_key(self):
        with self.assertRaises(RuntimeError):
            create_app({'APP_ENV': 'production', 'SECRET_KEY': 'atleteasy-local-development'})

    def test_production_enables_secure_session_cookie(self):
        production_app = create_app({'APP_ENV': 'production', 'SECRET_KEY': 'test-secret'})
        self.assertTrue(production_app.config['SESSION_COOKIE_SECURE'])

    def test_post_requires_csrf_token(self):
        response = self.client.post('/login', data={'usuario': 'ana', 'senha': 'Senha123'})
        self.assertEqual(response.status_code, 400)
        self.assertIn('Token de segurança inválido', response.get_data(as_text=True))

    def test_non_ascii_csrf_token_is_rejected(self):
        with self.client.session_transaction() as session:
            session['_csrf_token'] = 'test-token'
        response = self.client.post(
            '/login',
            data={'usuario': 'ana', 'senha': 'Senha123', 'csrf_token': 'token-ç'},
        )
        self.assertEqual(response.status_code, 400)

    def test_login_validation_error_is_rendered(self):
        with self.client.session_transaction() as session:
            session['_csrf_token'] = 'test-token'
        response = self.client.post(
            '/login',
            data={'senha': 'Senha123'},
            headers={'X-CSRF-Token': 'test-token'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('Usuário é obrigatório.', response.get_data(as_text=True))

    def test_star_filter_handles_non_finite_values(self):
        stars = self.app.jinja_env.filters['stars']
        self.assertEqual(stars(Decimal('Infinity')), '☆☆☆☆☆')

    def test_athlete_registration_post_persists_with_mocked_database(self):
        with self.client.session_transaction() as session:
            session['_csrf_token'] = 'test-token'
        with patch('routes_atleta.get_db_connection', side_effect=lambda: fake_connection()):
            response = self.client.post(
                '/cadastro-atleta',
                data={
                    'csrf_token': 'test-token',
                    'nomeAtleta': 'Ana',
                    'sobrenome': 'Souza',
                    'cpf': '529.982.247-25',
                    'dataNascimento': '2000-01-01',
                    'cep': '01001-000',
                    'endereco': 'Rua Central',
                    'numeroEndereco': '10',
                    'usuario': 'ana',
                    'senha': 'Senha123',
                },
            )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])

    def test_club_registration_post_persists_with_mocked_database(self):
        with self.client.session_transaction() as session:
            session['_csrf_token'] = 'test-token'
        with patch('routes_clube.get_db_connection', side_effect=lambda: fake_connection()):
            response = self.client.post(
                '/cadastro-clube',
                data={
                    'csrf_token': 'test-token',
                    'nomeClube': 'Clube Teste',
                    'nomeFantasia': 'Teste',
                    'CNPJ': '11.222.333/0001-81',
                    'inscricaoEstadual': '123',
                    'usuario': 'clube',
                    'senha': 'Senha123',
                    'cep': '01001-000',
                    'numeroEndereco': '10',
                    'endereco': 'Rua Central',
                },
            )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])

    def test_club_mutation_routes_use_mocked_transaction(self):
        with self.client.session_transaction() as session:
            session.update({'usuario_id': 2, 'usuario': 'clube', 'tipo_usuario': 'clube', '_csrf_token': 'test-token'})
        with patch('routes_clube.get_db_connection', side_effect=lambda: fake_connection()):
            response = self.client.post(
                '/editar-peneira/1',
                data={
                    'csrf_token': 'test-token',
                    'esportePeneira': 'Futebol',
                    'localPeneira': 'Estádio Central',
                    'dataInicio': date.today().isoformat(),
                    'horario': '10:00',
                    'quantidadeMaxima': '30',
                    'status': '1',
                    'cep': '01001-000',
                },
            )
        self.assertEqual(response.status_code, 302)
        with patch('routes_clube.get_db_connection', side_effect=lambda: fake_connection()):
            response = self.client.post('/excluir-peneira/1', data={'csrf_token': 'test-token'})
        self.assertEqual(response.status_code, 302)

    def test_athlete_subscription_uses_mocked_transaction(self):
        with self.client.session_transaction() as session:
            session.update({'usuario_id': 1, 'usuario': 'ana', 'tipo_usuario': 'atleta', '_csrf_token': 'test-token'})
        with patch('routes_atleta.get_db_connection', side_effect=lambda: fake_connection()):
            response = self.client.post(
                '/inscrever-peneira',
                data={'csrf_token': 'test-token', 'idPeneira': '1'},
            )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/visualizar-peneiras', response.headers['Location'])

    def test_protected_routes_require_login_and_enforce_role(self):
        response = self.client.get('/home-atleta')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.headers['Location'])
        with self.client.session_transaction() as session:
            session['usuario_id'] = 1
            session['usuario'] = 'ana'
            session['tipo_usuario'] = 'clube'
        self.assertEqual(self.client.get('/paga-atleta').status_code, 403)
        self.assertEqual(self.client.get('/paga-clube').status_code, 200)

    def test_login_hashes_password_and_redirects_by_role(self):
        account = {'id': 7, 'Usuario': 'ana', 'Senha': generate_password_hash('Senha123')}
        with self.client.session_transaction() as session:
            session['_csrf_token'] = 'test-token'
        with patch('routes_login.get_db_connection', side_effect=lambda: fake_connection(account)):
            response = self.client.post(
                '/login',
                data={'usuario': 'ana', 'senha': 'Senha123'},
                headers={'X-CSRF-Token': 'test-token'},
            )
        self.assertEqual(response.status_code, 302)
        self.assertIn('/home-atleta', response.headers['Location'])
        with self.client.session_transaction() as session:
            self.assertEqual(session['usuario_id'], 7)
            self.assertEqual(session['tipo_usuario'], 'atleta')

    def test_protected_templates_render_with_database_mocks(self):
        with self.client.session_transaction() as session:
            session.update({'usuario_id': 1, 'usuario': 'ana', 'tipo_usuario': 'atleta'})
        with patch('routes_atleta.get_db_connection', side_effect=lambda: fake_connection()):
            for path in (
                '/home-atleta',
                '/perfil-atleta',
                '/editar-perfil',
                '/visualizar-peneiras',
                '/paga-atleta',
            ):
                with self.subTest(path=path):
                    self.assertEqual(self.client.get(path).status_code, 200)

    def test_club_templates_render_with_database_mocks(self):
        with self.client.session_transaction() as session:
            session.update({'usuario_id': 2, 'usuario': 'clube', 'tipo_usuario': 'clube'})
        with patch('routes_clube.get_db_connection', side_effect=lambda: fake_connection()):
            for path in (
                '/home-clube',
                '/ficha-jogo/1',
                '/gerenciar-peneira',
                '/criar-peneira',
                '/editar-peneira/1',
                '/atletas-inscritos/1',
                '/paga-clube',
            ):
                with self.subTest(path=path):
                    self.assertEqual(self.client.get(path).status_code, 200)


class SchemaTests(unittest.TestCase):
    def test_schema_contains_tables_used_by_flask(self):
        schema_path = Path(__file__).resolve().parents[3] / '02-banco-de-dados' / 'esquema-referencia' / 'atleteasy.sql'
        schema = schema_path.read_text(encoding='utf-8')
        for table in ('cadatleta', 'infoatleta', 'cadclube', 'peneira', 'inscricoes'):
            self.assertIn(f'CREATE TABLE IF NOT EXISTS {table}', schema)
        self.assertNotIn('PRIMARY KperfisEY', schema)
        self.assertNotIn('CREATE TABLE Usuarios', schema)


if __name__ == '__main__':
    unittest.main()
