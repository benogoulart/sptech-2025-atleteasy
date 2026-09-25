from functools import wraps

from flask import abort, flash, redirect, session, url_for


def login_required(role=None):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get('usuario_id'):
                flash('Faça login para continuar.', 'warning')
                return redirect(url_for('login.login'))
            if role and session.get('tipo_usuario') != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
