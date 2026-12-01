"""Compressed, chunked, transactional cloud snapshot transport."""
import gzip
import hashlib
import json
from collections.abc import Mapping

TABLE = 'public.ecdw_web_snapshot_v2'
BATCH = 2000

def encode(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')
    return gzip.compress(raw, compresslevel=5, mtime=0)

def decode(blob):
    return json.loads(gzip.decompress(bytes(blob)))

class CompactRow(Mapping):
    """Read-only mapping, sharing the column index across all rows in a view."""
    __slots__ = ('_index', '_values')
    def __init__(self, index, values):
        self._index = index
        self._values = tuple(values)
    def __getitem__(self, key):
        return self._values[self._index[key]]
    def __iter__(self):
        return iter(self._index)
    def __len__(self):
        return len(self._index)
    def get(self, key, default=None):
        i = self._index.get(key)
        return default if i is None else self._values[i]

def chunks(payload):
    manifest = {k: v for k, v in payload.items() if k != 'views'}
    manifest['views'] = {}
    digest = hashlib.sha256()
    for name, view in sorted(payload['views'].items()):
        columns = view['columns']
        rows = view['rows']
        spec = {k: v for k, v in view.items() if k != 'rows'}
        spec.update(row_count=len(rows), parts=[])
        for i in range(0, len(rows), BATCH):
            part = f'{name}:{i // BATCH:06d}'
            blob = encode([[row[k] for k in columns] for row in rows[i:i+BATCH]])
            spec['parts'].append(part)
            digest.update(part.encode('utf-8'))
            digest.update(blob)
            yield part, blob
        manifest['views'][name] = spec
    digest.update(encode(manifest['views']))
    digest.update(encode([manifest.get('binding'), manifest.get('cutoff_summary'), manifest.get('data_as_of')]))
    manifest['_snapshot_digest'] = digest.hexdigest()
    yield '@manifest', encode(manifest)

def publish_v2(payload, pg_connect):
    count = size = 0
    with pg_connect() as c:
        c.execute(f'CREATE TABLE IF NOT EXISTS {TABLE} (part text PRIMARY KEY, payload bytea NOT NULL)')
        # A transaction-scoped writer lock prevents two overlapping syncs.
        c.execute('SELECT pg_advisory_xact_lock(746321901)')
        c.execute(f'DELETE FROM {TABLE}')
        for part, blob in chunks(payload):
            c.execute(f'INSERT INTO {TABLE}(part,payload) VALUES(%s,%s)', (part, blob))
            count += 1
            size += len(blob)
            if count % 20 == 0:
                print(f'UPLOAD: {count} parts; {size/1024**2:.2f} MiB compressed', flush=True)
    print(f'UPLOAD COMMITTED: {count} parts; {size/1024**2:.2f} MiB compressed', flush=True)

def read_v2(c, previous=None):
    # Caller has opened a repeatable-read transaction, so every part is from one commit.
    if not c.execute(f"SELECT to_regclass('{TABLE}')").fetchone()[0]:
        return None
    record = c.execute(f'SELECT payload FROM {TABLE} WHERE part=%s', ('@manifest',)).fetchone()
    if record is None:
        return None
    manifest = decode(record[0])
    if previous and previous.get('_snapshot_digest') == manifest['_snapshot_digest']:
        return {**manifest, 'views': previous['views'], 'mode': 'Render PostgreSQL'}
    # Fetch compressed parts in one round trip, not one SQL query per chunk.
    # The manifest and all parts still belong to the same repeatable-read commit.
    expected_parts = [part for spec in manifest['views'].values() for part in spec['parts']]
    if len(set(expected_parts)) != len(expected_parts):
        raise RuntimeError('Duplicate cloud snapshot part')
    records = c.execute(
        f'SELECT part,payload FROM {TABLE} WHERE part = ANY(%s)',
        (expected_parts,),
    ).fetchall() if expected_parts else []
    blobs = dict(records)
    if set(blobs) != set(expected_parts):
        raise RuntimeError('Incomplete cloud snapshot')
    views = {}
    from engine import REGISTRY, DateIndexedRows
    # Share repeated immutable strings/integers; keep no large uncompressed JSON buffer.
    pool = {}
    def share(value):
        if type(value) in (str, int):
            return pool.setdefault(value, value)
        return value
    for name, spec in manifest['views'].items():
        index = {key: i for i, key in enumerate(spec['columns'])}
        rows = []
        for part in spec['parts']:
            for values in decode(blobs.pop(part)):
                if len(values) != len(index):
                    raise RuntimeError('Cloud snapshot column mismatch')
                rows.append(CompactRow(index, [share(v) for v in values]))
        if len(rows) != spec['row_count']:
            raise RuntimeError('Cloud snapshot row count mismatch')
        if name in REGISTRY and REGISTRY[name]['date_key'] in index:
            rows = DateIndexedRows(rows, REGISTRY[name]['date_key'])
        views[name] = {**{k: v for k, v in spec.items() if k not in ('parts', 'row_count')}, 'rows': rows}
    return {**manifest, 'views': views, 'mode': 'Render PostgreSQL'}
