#!/usr/bin/env python3
"""Read-only GitHub transcript downloader; Python 3.9+, no dependencies."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request

CONFIG = Path(__file__).resolve().parents[1] / 'config.json'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def get(url, token=None):
    headers = {'User-Agent': 'huzi-transcript-sync/1', 'Accept': 'application/vnd.github+json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError('GitHub HTTP ' + str(exc.code) + '; check repository/ref, read permission or rate limit') from None

def safe_remote(path, root):
    p = PurePosixPath(path)
    if p.is_absolute() or '..' in p.parts or not str(p).startswith(root + '/'):
        raise ValueError('catalog_path_outside_configured_folder')
    return str(p)

def fetch(cfg, commit, path):
    safe_remote(path, cfg['root'])
    url = 'https://raw.githubusercontent.com/' + cfg['repository'] + '/' + commit + '/' + urllib.parse.quote(path, safe='/')
    return get(url, os.environ.get('GITHUB_TOKEN'))

def advertised_commit(data, branch):
    """Read the standard Git reference advertisement, without cloning the repo."""
    offset = 0
    wanted = ('refs/heads/' + branch).encode()
    while offset < len(data):
        length = int(data[offset:offset + 4], 16)
        offset += 4
        if length == 0:
            continue
        if length < 4 or offset + length - 4 > len(data):
            raise ValueError('invalid_Git_reference_advertisement')
        payload = data[offset:offset + length - 4].split(b'\0', 1)[0].strip()
        offset += length - 4
        fields = payload.split(b' ', 1)
        if len(fields) == 2 and fields[1] == wanted and re.fullmatch(rb'[a-f0-9]{40}', fields[0]):
            return fields[0].decode()
    raise ValueError('branch_not_found_in_Git_reference_advertisement')

def resolve_commit(cfg):
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        # Public Git transport is not subject to the REST anonymous API quota.
        refs = get('https://github.com/' + cfg['repository'] + '.git/info/refs?service=git-upload-pack')
        return advertised_commit(refs, cfg['branch'])
    endpoint = 'https://api.github.com/repos/' + cfg['repository'] + '/commits/' + urllib.parse.quote(cfg['branch'], safe='')
    return json.loads(get(endpoint, token))['sha']

def select(records, date=None, latest=False, kind=None, session=None):
    candidates = [x for x in records if (not kind or x['kind'] == kind) and (not session or x['session_id'] == session)]
    if date:
        candidates = [x for x in candidates if x['date'] == date]
    if latest and candidates:
        newest = max(x['date'] for x in candidates)
        candidates = [x for x in candidates if x['date'] == newest]
    if not candidates:
        raise ValueError('no_matching_transcript; do not substitute a different date')
    if len(candidates) != 1:
        raise ValueError('ambiguous_session: ' + json.dumps([{'session_id':x['session_id'], 'date':x['date'], 'kind':x['kind']} for x in candidates], ensure_ascii=False))
    return candidates[0]

def store_files(destination, record, bodies, receipt):
    session, version = record['session_id'], record['version']
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', session) or not re.fullmatch(r'[a-f0-9]{64}', version):
        raise ValueError('invalid_session_or_version')
    root = Path(destination).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    final = root / session / version
    final.parent.mkdir(exist_ok=True)
    if final.parent.resolve().parent != root or final.is_symlink():
        raise ValueError('unsafe_local_destination')
    if final.exists():
        for name, data in bodies.items():
            p = final / name
            if p.is_symlink() or not p.is_file() or p.read_bytes() != data:
                raise ValueError('existing_original_changed; preserved without overwrite: ' + str(p))
        return {'status': 'already_synced', 'directory': str(final), 'preferred_file': str(final / record['preferred_file'])}
    with tempfile.TemporaryDirectory(prefix='.download-', dir=final.parent) as temp:
        temp_path = Path(temp)
        for name, data in bodies.items():
            (temp_path / name).write_bytes(data)
        (temp_path / 'sync-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
        os.rename(temp_path, final)
    return {'status': 'downloaded_and_verified', 'directory': str(final), 'preferred_file': str(final / record['preferred_file'])}

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', type=Path, default=CONFIG)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--list', action='store_true')
    group.add_argument('--date', help='YYYY-MM-DD, Beijing recording date')
    group.add_argument('--latest', action='store_true')
    group.add_argument('--session')
    p.add_argument('--kind', choices=['douyin', 'internal-meeting'])
    p.add_argument('--dest', type=Path, help='Original-material Inbox path, required to download')
    a = p.parse_args()
    cfg = json.loads(a.config.read_text())
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', cfg['repository']):
        p.error('invalid repository')
    if a.date:
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', a.date):
            p.error('date must be YYYY-MM-DD')
        dt.date.fromisoformat(a.date)
    commit = resolve_commit(cfg)
    if not re.fullmatch(r'[a-f0-9]{40}', commit):
        raise ValueError('invalid_remote_commit')
    catalog = json.loads(fetch(cfg, commit, cfg['root'] + '/catalog.json'))
    if catalog.get('schema_version') != 1:
        raise ValueError('unsupported_catalog_schema')
    if a.list:
        print(json.dumps({'commit':commit, 'sessions':[{'session_id':x['session_id'], 'date':x['date'], 'title':x['title'], 'kind':x['kind'], 'coverage_notice':x['coverage_notice'], 'proofreading':x['proofreading']} for x in catalog['sessions'] if not a.kind or x['kind']==a.kind]}, ensure_ascii=False, indent=2))
        return
    if not a.dest:
        p.error('--dest is required; choose the customer original-material Inbox')
    record = select(catalog['sessions'], a.date, a.latest, a.kind, a.session)
    if record['preferred_file'] not in record['files'] or record['preferred_file'] not in ('original.txt','corrected.txt'):
        raise ValueError('invalid_preferred_file')
    metadata_bytes = fetch(cfg, commit, record['metadata_path'])
    metadata = json.loads(metadata_bytes)
    for field in ('session_id','version','files','preferred_file','date','kind'):
        if metadata[field] != record[field]:
            raise ValueError('catalog_metadata_mismatch:' + field)
    bodies = {'metadata.json': metadata_bytes}
    for name, spec in record['files'].items():
        if name not in ('original.txt','corrected.txt'):
            raise ValueError('unexpected_file_type')
        data = fetch(cfg, commit, spec['path'])
        if len(data) != spec['bytes'] or sha(data) != spec['sha256']:
            raise ValueError('download_integrity_failed:' + name)
        data.decode('utf-8')
        bodies[name] = data
    receipt = {'repository':cfg['repository'], 'commit':commit, 'source_date':record['date'],
               'version':record['version'], 'downloaded_at':dt.datetime.now(dt.timezone.utc).isoformat(),
               'verified_files':record['files'], 'scope':record['scope'], 'coverage_notice':record['coverage_notice']}
    result = store_files(a.dest, record, bodies, receipt)
    result.update(date=record['date'], kind=record['kind'], version=record['version'],
                  commit=commit, coverage_notice=record['coverage_notice'], proofreading=record['proofreading'])
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        raise SystemExit(str(exc))
