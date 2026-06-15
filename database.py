import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from config import CATEGORY_MAP, DATABASE_PATH, UPLOAD_FOLDER
from utils import get_category, get_extension


def init_db():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL UNIQUE,
                size INTEGER NOT NULL,
                extension TEXT NOT NULL,
                category TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        ''')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_files_category ON files(category)')
        conn.execute('CREATE INDEX IF NOT EXISTS idx_files_uploaded_at ON files(uploaded_at DESC)')


@contextmanager
def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def sync_uploads_folder():
    """将 uploads 目录中已有文件同步到数据库。"""
    if not os.path.isdir(UPLOAD_FOLDER):
        return

    with get_db() as conn:
        existing = {
            row['filename']
            for row in conn.execute('SELECT filename FROM files').fetchall()
        }
        disk_files = set(os.listdir(UPLOAD_FOLDER))

        for filename in disk_files - existing:
            path = os.path.join(UPLOAD_FOLDER, filename)
            if not os.path.isfile(path):
                continue
            ext = get_extension(filename)
            conn.execute(
                'INSERT INTO files (filename, size, extension, category, uploaded_at) VALUES (?, ?, ?, ?, ?)',
                (
                    filename,
                    os.path.getsize(path),
                    ext,
                    get_category(ext),
                    datetime.fromtimestamp(os.path.getmtime(path)).isoformat(),
                ),
            )

        for filename in existing - disk_files:
            conn.execute('DELETE FROM files WHERE filename = ?', (filename,))


def add_file(filename, size, uploaded_at=None):
    ext = get_extension(filename)
    uploaded_at = uploaded_at or datetime.now().isoformat()
    with get_db() as conn:
        conn.execute(
            'INSERT INTO files (filename, size, extension, category, uploaded_at) VALUES (?, ?, ?, ?, ?)',
            (filename, size, ext, get_category(ext), uploaded_at),
        )


def remove_file(filename):
    with get_db() as conn:
        conn.execute('DELETE FROM files WHERE filename = ?', (filename,))


def get_total_size():
    with get_db() as conn:
        row = conn.execute('SELECT COALESCE(SUM(size), 0) AS total FROM files').fetchone()
        return row['total']


def get_recent_files(limit=10):
    with get_db() as conn:
        rows = conn.execute(
            'SELECT * FROM files ORDER BY uploaded_at DESC LIMIT ?',
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]


def list_files_by_category(category, page=1, per_page=24):
    if category not in CATEGORY_MAP:
        return [], 0

    offset = (page - 1) * per_page

    with get_db() as conn:
        if category == 'others':
            known_exts = set()
            for cat, exts in CATEGORY_MAP.items():
                if cat != 'others':
                    known_exts.update(exts)
            placeholders = ','.join('?' for _ in known_exts)
            where = f'extension NOT IN ({placeholders})' if known_exts else '1=1'
            params = list(known_exts)

            total = conn.execute(
                f'SELECT COUNT(*) AS count FROM files WHERE {where}',
                params,
            ).fetchone()['count']
            rows = conn.execute(
                f'''
                SELECT * FROM files
                WHERE {where}
                ORDER BY uploaded_at DESC
                LIMIT ? OFFSET ?
                ''',
                params + [per_page, offset],
            ).fetchall()
        else:
            total = conn.execute(
                'SELECT COUNT(*) AS count FROM files WHERE category = ?',
                (category,),
            ).fetchone()['count']
            rows = conn.execute(
                '''
                SELECT * FROM files
                WHERE category = ?
                ORDER BY uploaded_at DESC
                LIMIT ? OFFSET ?
                ''',
                (category, per_page, offset),
            ).fetchall()

    return [dict(row) for row in rows], total


def file_exists(filename):
    with get_db() as conn:
        row = conn.execute(
            'SELECT 1 FROM files WHERE filename = ?',
            (filename,),
        ).fetchone()
        return row is not None
