import hashlib
import os
import subprocess
import tempfile

from config import BASE_DIR

PREVIEW_CACHE_DIR = os.path.join(BASE_DIR, 'preview_cache')
FONTS_CONF = os.path.join(BASE_DIR, 'fonts', 'fonts.conf')
LIBREOFFICE_HOME = os.path.join(BASE_DIR, '.libreoffice_home')
CACHE_VERSION = 'v2-fonts'

PREVIEWABLE_EXTENSIONS = {
    'pdf', 'txt', 'md', 'csv', 'html',
    'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
}

OFFICE_EXTENSIONS = {'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx'}
TEXT_EXTENSIONS = {'txt', 'md', 'csv'}


def is_previewable(ext):
    return ext in PREVIEWABLE_EXTENSIONS


def get_preview_mode(ext):
    if ext == 'pdf' or ext in OFFICE_EXTENSIONS:
        return 'pdf'
    if ext in TEXT_EXTENSIONS:
        return 'text'
    if ext == 'html':
        return 'html'
    return None


def _ensure_fonts_conf():
    fonts_dir = os.path.join(BASE_DIR, 'fonts')
    cache_dir = os.path.join(BASE_DIR, '.font_cache')
    os.makedirs(cache_dir, exist_ok=True)
    content = f"""<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>{fonts_dir}</dir>
  <cachedir>{cache_dir}</cachedir>
  <match target="pattern">
    <test qual="any" name="family"><string>sans-serif</string></test>
    <edit name="family" mode="prepend" binding="strong">
      <string>Noto Sans CJK SC</string>
    </edit>
  </match>
  <match target="pattern">
    <test qual="any" name="family"><string>serif</string></test>
    <edit name="family" mode="prepend" binding="strong">
      <string>Noto Sans CJK SC</string>
    </edit>
  </match>
  <alias>
    <family>Noto Sans CJK SC</family>
    <prefer><family>Noto Sans CJK SC</family></prefer>
  </alias>
</fontconfig>
"""
    with open(FONTS_CONF, 'w', encoding='utf-8') as f:
        f.write(content)


def _libreoffice_env():
    env = os.environ.copy()
    env['HOME'] = LIBREOFFICE_HOME
    os.makedirs(LIBREOFFICE_HOME, exist_ok=True)
    _ensure_fonts_conf()
    env['FONTCONFIG_FILE'] = FONTS_CONF
    env['FONTCONFIG_PATH'] = os.path.dirname(FONTS_CONF)
    return env


def _cache_path(filename):
    key = f'{CACHE_VERSION}:{filename}'
    digest = hashlib.md5(key.encode('utf-8')).hexdigest()
    return os.path.join(PREVIEW_CACHE_DIR, f'{digest}.pdf')


def _convert_office_to_pdf(source_path, filename):
    os.makedirs(PREVIEW_CACHE_DIR, exist_ok=True)
    cache_file = _cache_path(filename)
    source_mtime = os.path.getmtime(source_path)

    if os.path.exists(cache_file) and os.path.getmtime(cache_file) >= source_mtime:
        return cache_file

    with tempfile.TemporaryDirectory() as tmpdir:
        result = subprocess.run(
            [
                'libreoffice', '--headless', '--norestore',
                '--convert-to', 'pdf', '--outdir', tmpdir, source_path,
            ],
            capture_output=True,
            text=True,
            timeout=180,
            env=_libreoffice_env(),
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr or 'LibreOffice 转换失败')

        base = os.path.splitext(os.path.basename(source_path))[0]
        converted = os.path.join(tmpdir, f'{base}.pdf')
        if not os.path.exists(converted):
            pdfs = [f for f in os.listdir(tmpdir) if f.endswith('.pdf')]
            if not pdfs:
                raise RuntimeError('未找到转换后的 PDF 文件')
            converted = os.path.join(tmpdir, pdfs[0])

        os.replace(converted, cache_file)

    return cache_file


def get_preview_file(filename, source_path, ext):
    mode = get_preview_mode(ext)
    if not mode:
        return None, None

    if ext == 'pdf':
        return source_path, 'pdf'

    if ext in OFFICE_EXTENSIONS:
        return _convert_office_to_pdf(source_path, filename), 'pdf'

    return source_path, mode


def read_text_preview(source_path, ext, max_chars=500000):
    for encoding in ('utf-8', 'gbk', 'latin-1'):
        try:
            with open(source_path, 'r', encoding=encoding) as f:
                return f.read(max_chars)
        except UnicodeDecodeError:
            continue
    with open(source_path, 'rb') as f:
        return f.read(max_chars).decode('utf-8', errors='replace')


def remove_preview_cache(filename):
    cache_file = _cache_path(filename)
    if os.path.exists(cache_file):
        os.remove(cache_file)
