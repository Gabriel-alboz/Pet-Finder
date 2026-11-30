"""Manual two-account check; importing this file performs no HTTP or prompts."""

from profile_validation import CATEGORIES, identity, validate_profile
import getpass
import logging
import sys
import warnings

logging.disable(logging.CRITICAL)
warnings.filterwarnings('error', category=getpass.GetPassWarning)
BASE = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1/'
rows = []

def row(label, http, ok=None, detail=''):
    result = 'BLOQUEADO' if ok is None else ('APROVADO' if ok else 'REPROVADO')
    rows.append((label, str(http), result + (': ' + detail if detail else '')))

def account(client, kind):
    email = password = token = body = response = data = None
    try:
        email = getpass.getpass('E-mail da conta de teste ' + kind + ': ').strip().lower()
        password = getpass.getpass('Senha da conta de teste ' + kind + ': ')
        if not email or not password:
            row('Login ' + kind, '-', None, 'entrada ausente')
            row('Perfil ' + kind, '-', None)
            return None
        response = client.post('auth/login', json={'email': email, 'password': password})
        password = None
        status = response.status_code
        if status != 200:
            row('Login ' + kind, status, False)
            row('Perfil ' + kind, '-', None)
            return None
        try:
            body = response.json()
        except ValueError:
            body = None
        token = body.get('authToken') if isinstance(body, dict) else None
        uid = identity(body.get('user_id')) if isinstance(body, dict) else None
        valid = isinstance(token, str) and bool(token) and token == token.strip() and '\r' not in token and '\n' not in token and uid is not None
        row('Login ' + kind, status, valid, 'contrato authToken/user_id')
        body = response = None
        if not valid:
            row('Perfil ' + kind, '-', None)
            return None
        response = client.get('account/profile', headers={'Authorization': 'Bearer ' + token})
        token = None
        status = response.status_code
        row('Perfil ' + kind, status, status == 200)
        if status != 200:
            return None
        try:
            body = response.json()
        except ValueError:
            body = None
        data = body.get('data') if isinstance(body, dict) else None
        is_object = isinstance(data, dict)
        row('Tipo de data ' + kind, status, is_object, 'objeto JSON' if is_object else 'formato inesperado')
        findings = validate_profile(body, kind)
        for category in CATEGORIES:
            affected = [path for cat, path in findings if cat == category]
            row(category + ' ' + kind, status, not affected, ', '.join(affected))
        own = is_object and identity(data.get('id')) == uid and data.get('account_type') == kind and isinstance(data.get('email'), str) and data['email'].strip().lower() == email
        row('Identidade propria ' + kind, status, own)
        directives = {v.strip().lower() for v in response.headers.get('cache-control', '').split(',')}
        row('Cache-Control ' + kind, status, {'private','no-store'} <= directives and 'public' not in directives, 'private/no-store verificados')
        vary = {v.strip().lower() for v in response.headers.get('vary', '').split(',')}
        row('Vary: Authorization ' + kind, status, 'authorization' in vary)
        return (uid, identity(data.get('id')), own) if is_object else None
    except (EOFError, KeyboardInterrupt, getpass.GetPassWarning):
        row('Execucao ' + kind, '-', None, 'entrada interrompida ou terminal sem entrada segura')
        return None
    except Exception:
        row('Execucao ' + kind, '-', None, 'falha de rede, dependencia ou processamento; detalhes suprimidos')
        return None
    finally:
        email = password = token = body = response = data = None

def main():
    rows.clear()
    if not sys.stdin.isatty():
        row('Terminal interativo', '-', None, 'execute diretamente no PowerShell, sem redirecionar entrada')
    else:
        try:
            import httpx
            with httpx.Client(base_url=BASE, timeout=httpx.Timeout(15.0), follow_redirects=False, trust_env=False) as client:
                adopter = account(client, 'ADOTANTE')
                ngo = account(client, 'ONG')
                if adopter is None or ngo is None:
                    row('Isolamento entre contas', '-', None)
                else:
                    row('Isolamento entre contas', '200/200', adopter[2] and ngo[2] and adopter[0] != ngo[0] and adopter[1] != ngo[1], 'IDs comparados somente em memoria')
                adopter = ngo = None
        except Exception:
            row('Preparacao', '-', None, 'dependencia ou cliente indisponivel')
    print('\n| Cenario | HTTP | Resultado |\n|---|---|---|')
    for label, status, result in rows:
        print('| ' + label + ' | ' + status + ' | ' + result + ' |')
    passed = bool(rows) and all(r[2].startswith('APROVADO') for r in rows)
    print('\nEtapa 23.4: ' + ('matriz aprovada; integrar somente apos revisao e autorizacao da proposta.' if passed else 'aguardar resolucao dos bloqueios/reprovacoes e nova validacao.'))
    print('Escopo: somente duas contas e respostas observadas; nao comprova todas as fixtures legadas nem ausencia global de dados pessoais em texto livre.')

if __name__ == '__main__':
    main()
