import os
import re

from config import ALLOWED_EXTENSIONS, CATEGORY_MAP


def safe_filename(filename):
    if not filename:
        return 'unnamed_file'
    filename = re.sub(r'[/\\]', '_', filename)
    if filename.startswith('.'):
        filename = '_' + filename[1:]
    filename = re.sub(r'[\x00-\x1f\x7f]', '', filename)
    filename = filename.strip()
    return filename or 'unnamed_file'


def get_extension(filename):
    if '.' not in filename:
        return ''
    return filename.rsplit('.', 1)[1].lower()


def allowed_file(filename):
    ext = get_extension(filename)
    return bool(ext) and ext in ALLOWED_EXTENSIONS


def get_category(ext):
    for category, extensions in CATEGORY_MAP.items():
        if category != 'others' and ext in extensions:
            return category
    return 'others'


def format_size(size_bytes):
    if size_bytes < 1024:
        return f'{size_bytes} B'
    if size_bytes < 1024 ** 2:
        return f'{size_bytes / 1024:.1f} KB'
    if size_bytes < 1024 ** 3:
        return f'{size_bytes / (1024 ** 2):.1f} MB'
    return f'{size_bytes / (1024 ** 3):.2f} GB'


def resolve_unique_filename(upload_folder, filename):
    base, ext = os.path.splitext(filename)
    candidate = filename
    counter = 1
    while os.path.exists(os.path.join(upload_folder, candidate)):
        candidate = f'{base} ({counter}){ext}'
        counter += 1
    return candidate
