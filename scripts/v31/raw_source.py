"""Read only the 16 raw CSV members. Never read clean data or error oracles."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import zipfile

from environment import ROOT

CONTRACT = json.loads((ROOT / 'config/v3_1/raw_contract.json').read_text(encoding='utf-8'))
DATASET = CONTRACT['dataset_key']
TABLES = CONTRACT['tables']
DEFAULT_ARCHIVE = Path(r'C:\Users\Admin\Downloads\ExpressCourierDW_v3_1_data.zip')

# Reuse only the old loader's lossless hashing helpers, never its LaDe contract,
# uniqueness validator, connection function, main(), or load implementation.
_spec = importlib.util.spec_from_file_location('legacy_raw_hash_helpers', ROOT / 'scripts/03_Load_Raw_Idempotent_v2.py')
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)
row_fingerprint = _legacy.row_fingerprint
sha256_file = _legacy.sha256_file


class SourceError(ValueError):
    def __init__(self, code, filename, **details):
        self.code, self.filename, self.details = code, filename, details
        super().__init__(json.dumps({'code': code, 'file': filename, **details}, ensure_ascii=False))


@dataclass
class FileInfo:
    table: str
    filename: str
    expected_sha: str
    rows: int
    file_id: int = 0
    actual_sha: str = ''
    content_sha: str = ''
    source_bytes: int = 0
    max_units: dict | None = None


class RawSource:
    def __init__(self, path=DEFAULT_ARCHIVE):
        self.path = Path(path).resolve()

    @property
    def label(self):
        return str(self.path) + ('!' + CONTRACT['zip_prefix'] if self.path.is_file() else '')

    @contextmanager
    def binary(self, name):
        if name not in {s['filename'] for s in TABLES.values()} | {'manifest.json'}:
            raise SourceError('UNEXPECTED_FILE', name)
        if self.path.is_dir():
            if tuple(self.path.parts[-2:]) != ('data', 'raw'):
                raise SourceError('RAW_DIRECTORY_REQUIRED', str(self.path))
            with (self.path / name).open('rb') as stream:
                yield stream
        else:
            with zipfile.ZipFile(self.path) as archive:
                member = CONTRACT['zip_prefix'] + name
                if archive.namelist().count(member) != 1:
                    raise SourceError('MISSING_OR_DUPLICATE_ZIP_MEMBER', member)
                with archive.open(member) as stream:
                    yield stream

    def file_hash(self, name):
        if self.path.is_dir():
            return sha256_file(self.path / name)
        h = hashlib.sha256()
        with self.binary(name) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
        return h.hexdigest()

    def iter_rows(self, table):
        spec = TABLES[table]
        with self.binary(spec['filename']) as binary:
            if binary.read(3) != b'\xef\xbb\xbf':
                raise SourceError('UTF8_BOM_REQUIRED', spec['filename'])
            # Decode strictly; keep embedded CR/LF, whitespace, empty strings.
            text = io.TextIOWrapper(binary, encoding='utf-8', errors='strict', newline='')
            reader = csv.reader(text, strict=True)
            header = next(reader, None)
            if header != list(spec['columns']):
                raise SourceError('HEADER_MISMATCH', spec['filename'], actual=header, expected=list(spec['columns']))
            for number, row in enumerate(reader, 1):
                if len(row) != len(header):
                    raise SourceError('COLUMN_COUNT', spec['filename'], record=number)
                yield number, tuple(row)

    def inspect(self, *, fixture=False, on_file=None):
        with self.binary('manifest.json') as stream:
            manifest_bytes = stream.read()
        manifest = json.loads(manifest_bytes.decode('utf-8-sig'))
        if manifest.get('dataset') != DATASET:
            raise SourceError('DIRTY_RAW_DATASET_REQUIRED', 'manifest.json')
        expected_names = {v['filename'] for v in TABLES.values()}
        if set(manifest.get('files', {})) != expected_names:
            raise SourceError('EXACTLY_16_FILES_REQUIRED', 'manifest.json')
        files = []
        for table, spec in TABLES.items():
            name = spec['filename']; meta = manifest['files'][name]
            if not isinstance(meta['rows'], int) or meta['rows'] < 0:
                raise SourceError('INVALID_ROW_COUNT', name)
            if not fixture and meta['rows'] != spec['official_rows']:
                raise SourceError('OFFICIAL_ROW_COUNT_CHANGED', name, actual=meta['rows'])
            info = FileInfo(table, name, meta['sha256'], meta['rows'])
            if on_file:
                on_file('START', info)
            try:
                info.actual_sha = self.file_hash(name)
                if info.actual_sha != info.expected_sha:
                    raise SourceError('CHECKSUM_MISMATCH', name, expected=info.expected_sha, actual=info.actual_sha)
                digest = hashlib.sha256(); count = 0
                maximum = {col: 0 for col in spec['columns']}
                for count, row in self.iter_rows(table):
                    for (col, capacity), value in zip(spec['columns'].items(), row):
                        units = len(value.encode('utf-16-le')) // 2
                        maximum[col] = max(maximum[col], units)
                        if units > capacity:
                            raise SourceError('VALUE_TOO_LONG_NO_TRUNCATION', name, column=col, record=count, units=units, capacity=capacity)
                    digest.update(row_fingerprint(row))
                if count != info.rows:
                    raise SourceError('ROW_COUNT_MISMATCH', name, actual=count, expected=info.rows)
                with self.binary(name) as stream:
                    info.source_bytes = sum(len(block) for block in iter(lambda: stream.read(1024 * 1024), b''))
                info.content_sha, info.max_units = digest.hexdigest(), maximum
                if self.file_hash(name) != info.expected_sha:
                    raise SourceError('SOURCE_CHANGED_DURING_PREFLIGHT', name)
                if on_file:
                    on_file('VALIDATED', info)
                files.append(info)
            except Exception as exc:
                if on_file:
                    on_file('FAILED', info, exc)
                raise
        version = hashlib.sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')).hexdigest()
        return manifest, hashlib.sha256(manifest_bytes).hexdigest(), version, files
