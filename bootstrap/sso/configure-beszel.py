#!/usr/bin/env python3
"""Configure Beszel's PocketBase OIDC provider from the SOPS bootstrap secret."""
import base64
import json
import os
import secrets
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BESZEL = 'https://beszel.lab.giobadillo.dev'
ISSUER = 'https://zitadel.lab.giobadillo.dev'
EMAIL = 'giovanny@lab.giobadillo.dev'
ADMIN_EMAIL = 'admin@beszel.lab.giobadillo.dev'


def main():
    os.environ.setdefault('SOPS_AGE_KEY_FILE', str(Path.home() / '.config/sops/age/homelab-pq.txt'))
    data = json.loads(subprocess.check_output([
        'sops', 'decrypt', '--output-type', 'json', str(ROOT / 'beszel-oidc.sops.yaml')
    ]))['data']
    password = (Path.home() / '.config/homelab/beszel-admin-password').read_text().strip()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    token = None

    def api(path, payload=None, method=None):
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['Authorization'] = token
        request = urllib.request.Request(BESZEL + path, headers=headers, method=method,
                                         data=json.dumps(payload).encode() if payload is not None else None)
        try:
            with opener.open(request, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            result = json.load(exc)
            raise SystemExit(f'PocketBase {path.split("?")[0]}: HTTP {exc.code} ({result.get("message", "")})') from None

    token = api('/api/collections/_superusers/auth-with-password', {
        'identity': ADMIN_EMAIL, 'password': password
    })['token']
    users = '/api/collections/users'
    records = users + '/records'
    collection = api(users)
    providers = collection['oauth2'].get('providers') or []
    # Only replace the dedicated ZITADEL configuration, not other providers.
    provider = next((p for p in providers if p['name'] == 'oidc'), None)
    if provider and provider.get('authURL') != ISSUER + '/oauth/v2/authorize':
        raise SystemExit('The PocketBase oidc slot is already configured for a different provider.')

    login = api(records + '?' + urllib.parse.urlencode({'filter': f'email="{EMAIL}"'}))['items']
    if not login:
        # The account will be linked by verified email. Keep the local emergency
        # administrator separate; this account's local password is never used.
        unused_password = secrets.token_urlsafe(32)
        api(records, {'email': EMAIL, 'role': 'admin', 'verified': True,
                      'password': unused_password, 'passwordConfirm': unused_password})
    elif len(login) != 1 or login[0].get('role') != 'admin' or not login[0].get('verified'):
        raise SystemExit('Existing Beszel account is not the expected verified administrator.')

    new_provider = {
        'name': 'oidc', 'displayName': 'ZITADEL', 'pkce': True,
        **{key: base64.b64decode(data[key]).decode() for key in ('clientId', 'clientSecret')},
        'authURL': ISSUER + '/oauth/v2/authorize',
        'tokenURL': ISSUER + '/oauth/v2/token',
        'userInfoURL': ISSUER + '/oidc/v1/userinfo',
    }
    api(users, {'oauth2': {**collection['oauth2'], 'enabled': True,
                           'providers': [p for p in providers if p['name'] != 'oidc'] + [new_provider]}},
        method='PATCH')
    print('Beszel: ZITADEL configurado; administrador local conservado.')


if __name__ == '__main__':
    main()
