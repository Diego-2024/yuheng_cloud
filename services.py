from config import CATEGORY_MAP
import database as db

FILE_ICONS = {
    'pdf': '📄', 'txt': '📃', 'md': '📝', 'html': '🌐',
    'doc': '📝', 'docx': '📝', 'xls': '📊', 'xlsx': '📊',
    'ppt': '📽️', 'pptx': '📽️', 'csv': '📊',
    'zip': '🗃️', 'rar': '🗃️', '7z': '🗃️',
    'mp3': '🎵', 'mp4': '🎬', 'mov': '🎬', 'avi': '🎬',
    'png': '🖼️', 'jpg': '🖼️', 'jpeg': '🖼️', 'gif': '🖼️',
    'm': '🔬',
}


def get_file_icon(ext):
    return FILE_ICONS.get(ext, '📎')


def get_file_count():
    with db.get_db() as conn:
        row = conn.execute('SELECT COUNT(*) AS count FROM files').fetchone()
        return row['count']


def get_category_counts():
    counts = {key: 0 for key in CATEGORY_MAP}
    with db.get_db() as conn:
        rows = conn.execute(
            'SELECT category, COUNT(*) AS count FROM files GROUP BY category',
        ).fetchall()
        for row in rows:
            counts[row['category']] = row['count']

    known_exts = set()
    for cat, exts in CATEGORY_MAP.items():
        if cat != 'others':
            known_exts.update(exts)

    with db.get_db() as conn:
        if known_exts:
            placeholders = ','.join('?' for _ in known_exts)
            row = conn.execute(
                f'SELECT COUNT(*) AS count FROM files WHERE extension NOT IN ({placeholders})',
                list(known_exts),
            ).fetchone()
            counts['others'] = row['count']

    return counts


def search_files(query, limit=50):
    if not query:
        return []
    pattern = f'%{query}%'
    with db.get_db() as conn:
        rows = conn.execute(
            '''
            SELECT * FROM files
            WHERE filename LIKE ?
            ORDER BY uploaded_at DESC
            LIMIT ?
            ''',
            (pattern, limit),
        ).fetchall()
        return [dict(row) for row in rows]
