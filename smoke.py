import json, os, subprocess, tempfile
from pathlib import Path
from evidence import EXCERPTS

def search(config):
    with subprocess.Popen(['knolo-mcp', '--config', str(config)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as server:
        def rpc(method, params, number=None):
            data = dict(jsonrpc='2.0', method=method, params=params)
            if number is not None:
                data['id'] = number
            print(json.dumps(data), file=server.stdin, flush=True)
            if number is not None:
                reply = json.loads(server.stdout.readline())
                assert 'result' in reply, reply
                return reply['result']

        rpc('initialize', dict(protocolVersion='2025-11-25', capabilities={},
                               clientInfo=dict(name='csv-rescue', version='1.0')), 1)
        rpc('notifications/initialized', {})
        for n, (query, expected) in enumerate([
            ('one column', 'separator.md'), ('decimal comma', 'decimal.md'),
            ('phantom record', 'multiline.md')], 2):
            result = rpc('tools/call', dict(name='knolo_search',
                         arguments=dict(mountId='files', query=query)), n)
            hits = json.loads(result["content"][0]["text"])["hits"]
            assert hits and "notes/" + expected in hits[0]["excerpt"], query
            rule = json.loads(Path("rules.json").read_text())["rules"][Path(expected).stem]
            assert rule["query"] == query and hits[0]["objectId"] == rule["objectId"]
            assert EXCERPTS[Path(expected).stem] in hits[0]["excerpt"]
            print(query, "->", expected)
        server.stdin.close()


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def verify(bundle, image):
    for action in ['verify', 'cite']:
        run('knolo', 'receipt', action, bundle, '--pack', image)


if __name__ == '__main__':
    verify('proof/query.json', 'proof/files.v5')
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp).resolve()
        os.environ['HOME'] = str(home)
        os.environ['USERPROFILE'] = str(home)
        empty = home / 'empty'
        empty.mkdir()
        config = home / 'files.json'
        box = home / '.knolo/box'
        run('knolo-box', 'init', '--config', config, '--skills', empty,
            '--managed-skills', empty, '--files', Path('notes').resolve(),
            '--agent', 'reader', stdout=subprocess.DEVNULL)
        run('knolo-box', 'build', '--config', config)
        search(box / 'knolo-mcp-shared.json')
        receipts = sorted((box / 'audit').glob('qr_*.json'))
        assert len(receipts) == 3
        for record in receipts:
            bundle = home / record.name
            run('knolo', 'receipt', 'export', record.stem, '--audit-dir', record.parent,
                '--policy', box / 'policy.json', '--out', bundle)
            verify(bundle, box / 'files.v5')
