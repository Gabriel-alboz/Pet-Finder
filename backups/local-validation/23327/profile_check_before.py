import getpass
import logging
import re
import sys
import warnings

logging.disable(logging.CRITICAL)
warnings.filterwarnings('error', category=getpass.GetPassWarning)
BASE = 'https://x8ki-letl-twmt.n7.xano.io/api:yFqRLsBC:v1/'
rows = []

def row(label, http, ok=None, detail=''):
    result = 'BLOQUEADO' if ok is None else ('APROVADO' if ok else 'REPROVADO')
    rows.append((label, str(http), result + (': ' + detail if detail else '')))

def identity(value):
    if isinstance(value, str) and value.isascii() and value.isdecimal():
        value = int(value)
    return value if type(value) is int and value > 0 else None

def keys(value, expected):
    return isinstance(value, dict) and set(value) == set(expected.split())

def text(value, limit):
    return isinstance(value, str) and len(value) <= limit

def safe_fields(data, kind):
    if not keys(data, 'id name email account_type phone address city uf adopter_profile ngo_profile'):
        return False
    if identity(data['id']) is None or data['account_type'] != kind:
        return False
    if not isinstance(data['name'], str) or not (data['email'] is None or isinstance(data['email'], str)):
        return False
    if not all(isinstance(data[k], str) for k in ('phone', 'address', 'city', 'uf')):
        return False
    if kind == 'ONG':
        p = data['ngo_profile']
        return (data['adopter_profile'] is None and keys(p, 'cnpj_masked description')
                and (p['cnpj_masked'] is None or isinstance(p['cnpj_masked'], str) and re.fullmatch(r'\*\*\.\*\*\*\.\*\*\*/\*\*\*\*-[0-9]{2}', p['cnpj_masked']) is not None)
                and text(p['description'], 2000))
    p = data['adopter_profile']
    if data['ngo_profile'] is not None or not keys(p, 'cpf_masked about_me adoption_preferences consents'):
        return False
    if not (p['cpf_masked'] is None or isinstance(p['cpf_masked'], str) and re.fullmatch(r'\*\*\*\.\*\*\*\.\*\*\*-[0-9]{2}', p['cpf_masked']) is not None) or not text(p['about_me'], 1000):
        return False
    pref, cons = p['adoption_preferences'], p['consents']
    if not keys(pref, 'species sizes age_ranges preferred_sex preferred_city preferred_uf description') or not keys(cons, 'discoverable_by_ngos allow_ngo_contact'):
        return False
    for key in ('species', 'sizes', 'age_ranges'):
        items = pref[key]
        if not isinstance(items, list) or len(items) > 20 or not all(text(v, 50) and v.strip() == v and v for v in items):
            return False
        if len(set(items)) != len(items):
            return False
    return (all(type(v) is bool for v in cons.values())
            and (pref['preferred_sex'] is None or text(pref['preferred_sex'], 50))
            and text(pref['preferred_city'], 120) and text(pref['description'], 1000)
            and pref['preferred_uf'] in ('', 'AC','AL','AP','AM','BA','CE','DF','ES','GO','MA','MT','MS','MG','PA','PB','PR','PE','PI','RJ','RN','RS','RO','RR','SC','SP','SE','TO'))

def no_sensitive(value):
    forbidden = {'password','password_reset','authtoken','token','role','birth_date','cpf','cnpj','created_at','updated_at'}
    if isinstance(value, dict):
        return all(str(k).lower() not in forbidden and no_sensitive(v) for k, v in value.items())
    if isinstance(value, list):
        return all(no_sensitive(v) for v in value)
    if isinstance(value, str):
        return re.search(r'(?<![0-9])(?:[0-9]{11}|[0-9]{14}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|[0-9]{2}\.[0-9]{3}\.[0-9]{3}/[0-9]{4}-[0-9]{2})(?![0-9])', value) is None
    return True

def account(client, kind):
    email = password = token = body = response = data = None
    try:
        email = input('E-mail da conta de teste ' + kind + ': ').strip().lower()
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
        schema = keys(body, 'data') and safe_fields(data, kind)
        row('Campos permitidos e perfil oposto null ' + kind, status, schema)
        row('Campos sensiveis ' + kind, status, schema and no_sensitive(body), 'checagem conservadora por allowlist, mascaras e padroes documentais')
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