import math
import os
import subprocess
from functools import wraps

from flask import (
    Flask, flash, jsonify, redirect, render_template, request,
    send_file, send_from_directory, session, url_for,
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import check_password_hash

import database as db
from config import (
    CATEGORY_MAP, CATEGORY_NAMES, DEBUG, HOST, IMAGE_EXTENSIONS,
    IMAGE_MIME, MAX_FILE_SIZE, MAX_TOTAL_SIZE, PASSWORD_HASH,
    PER_PAGE, PORT, SECRET_KEY, SESSION_LIFETIME, UPLOAD_FOLDER,
    USERNAME, VIDEO_MIME,
)
import doc_preview as pv
from services import get_category_counts, get_file_count, get_file_icon, search_files
from utils import (
    allowed_file, format_size, get_extension,
    resolve_unique_filename, safe_filename,
)


def save_upload_file(file, upload_folder):
    """保存单个上传文件，返回 (成功与否, 结果信息)。"""
    if not file or not file.filename:
        return False, {'error': '文件名为空'}

    original_name = file.filename
    if not allowed_file(original_name):
        return False, {'error': '不支持的文件类型', 'name': original_name}

    filename = safe_filename(original_name)
    filename = resolve_unique_filename(upload_folder, filename)

    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)

    if db.get_total_size() + file_size > MAX_TOTAL_SIZE:
        return False, {'error': '网盘容量已达上限（最多 5GB）', 'name': original_name}

    save_path = os.path.join(upload_folder, filename)
    file.save(save_path)
    db.add_file(filename, file_size)
    return True, {'filename': filename, 'name': original_name}


def create_app():
    app = Flask(__name__)
    app.config.update(
        UPLOAD_FOLDER=UPLOAD_FOLDER,
        SECRET_KEY=SECRET_KEY,
        MAX_CONTENT_LENGTH=MAX_FILE_SIZE,
        WTF_CSRF_TIME_LIMIT=None,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
    )
    app.permanent_session_lifetime = SESSION_LIFETIME

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    db.init_db()
    db.sync_uploads_folder()

    csrf = CSRFProtect(app)
    limiter = Limiter(get_remote_address, app=app, default_limits=[])

    def login_required(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not session.get('logged_in'):
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function

    @app.context_processor
    def inject_globals():
        return {
            'format_size': format_size,
            'category_names': CATEGORY_NAMES,
            'get_file_icon': get_file_icon,
            'is_previewable': pv.is_previewable,
        }

    @app.route('/')
    @login_required
    def index():
        uploaded_count = request.args.get('uploaded_count', type=int)
        uploaded = request.args.get('uploaded')
        if uploaded_count and uploaded_count > 0:
            flash(f'✅ 成功上传 {uploaded_count} 个文件')
        elif uploaded:
            flash(f'✅ 上传成功: {safe_filename(uploaded)}')

        used = db.get_total_size()
        recent_files = db.get_recent_files(limit=8)
        category_counts = get_category_counts()
        used_pct = min(100, round(used / MAX_TOTAL_SIZE * 100, 1)) if MAX_TOTAL_SIZE else 0
        return render_template(
            'index.html',
            recent_files=recent_files,
            used_gb=round(used / (1024 ** 3), 2),
            max_gb=MAX_TOTAL_SIZE / (1024 ** 3),
            used_pct=used_pct,
            total_files=get_file_count(),
            category_counts=category_counts,
        )

    @app.route('/upload', methods=['GET', 'POST'])
    @login_required
    def upload_file():
        if request.method == 'POST':
            files = [f for f in request.files.getlist('file') if f.filename]
            if not files:
                flash('没有选择文件')
                return redirect(request.url)

            is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
            upload_folder = app.config['UPLOAD_FOLDER']

            if is_ajax:
                ok, result = save_upload_file(files[0], upload_folder)
                if ok:
                    return jsonify({'success': True, 'filename': result['filename']})
                return jsonify({
                    'success': False,
                    'error': result.get('error', '上传失败'),
                    'name': result.get('name', files[0].filename),
                }), 400

            succeeded = []
            failed = []
            for file in files:
                ok, result = save_upload_file(file, upload_folder)
                if ok:
                    succeeded.append(result['filename'])
                else:
                    failed.append(result)

            if succeeded and not failed:
                if len(succeeded) == 1:
                    flash(f'✅ 上传成功: {succeeded[0]}')
                else:
                    flash(f'✅ 成功上传 {len(succeeded)} 个文件')
                return redirect(url_for('index'))

            if succeeded:
                flash(f'✅ 成功 {len(succeeded)} 个，失败 {len(failed)} 个')
                return redirect(url_for('index'))

            first_error = failed[0].get('error', '上传失败') if failed else '上传失败'
            flash(f'❌ {first_error}')
            return redirect(request.url)

        return render_template('upload.html')

    @app.route('/download/<filename>')
    @login_required
    def download_file(filename):
        safe_name = safe_filename(filename)
        if not db.file_exists(safe_name):
            return 'File not found', 404
        return send_from_directory(
            app.config['UPLOAD_FOLDER'], safe_name, as_attachment=True,
        )

    @app.route('/view/<filename>')
    @login_required
    def view_file(filename):
        safe_name = safe_filename(filename)
        if not db.file_exists(safe_name):
            return 'File not found', 404

        ext = get_extension(safe_name)
        if ext not in IMAGE_EXTENSIONS:
            return redirect(url_for('download_file', filename=safe_name))

        response = send_from_directory(app.config['UPLOAD_FOLDER'], safe_name)
        response.headers['Cache-Control'] = 'private, max-age=3600'
        if ext in IMAGE_MIME:
            response.mimetype = IMAGE_MIME[ext]
        return response

    @app.route('/preview/<filename>')
    @login_required
    def preview_page(filename):
        safe_name = safe_filename(filename)
        if not db.file_exists(safe_name):
            return 'File not found', 404

        ext = get_extension(safe_name)
        if not pv.is_previewable(ext):
            flash('该文件类型不支持在线预览')
            return redirect(request.referrer or url_for('index'))

        source_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
        mode = pv.get_preview_mode(ext)
        content = None
        converting = False

        if mode == 'pdf' and ext in pv.OFFICE_EXTENSIONS:
            converting = True
            try:
                pv.get_preview_file(safe_name, source_path, ext)
            except (RuntimeError, subprocess.TimeoutExpired) as e:
                flash(f'文档转换失败: {e}')
                return redirect(request.referrer or url_for('index'))

        if mode == 'text':
            content = pv.read_text_preview(source_path, ext)

        return render_template(
            'preview.html',
            filename=safe_name,
            mode=mode,
            content=content,
            back_url=request.referrer or url_for('index'),
            converting=converting,
        )

    @app.route('/preview-content/<filename>')
    @login_required
    def preview_content(filename):
        safe_name = safe_filename(filename)
        if not db.file_exists(safe_name):
            return 'File not found', 404

        ext = get_extension(safe_name)
        if not pv.is_previewable(ext):
            return 'Not previewable', 400

        source_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)

        try:
            preview_path, mode = pv.get_preview_file(safe_name, source_path, ext)
        except (RuntimeError, subprocess.TimeoutExpired):
            return '预览转换失败，请尝试下载后查看', 500

        if mode == 'pdf':
            response = send_file(
                preview_path,
                mimetype='application/pdf',
                conditional=True,
                download_name=os.path.basename(preview_path),
            )
            response.headers['Content-Disposition'] = 'inline'
            response.headers['Accept-Ranges'] = 'bytes'
            response.headers['Cache-Control'] = 'private, max-age=3600'
            return response

        if mode == 'html':
            response = send_from_directory(app.config['UPLOAD_FOLDER'], safe_name)
            response.mimetype = 'text/html'
            return response

        return 'Unsupported', 400

    @app.route('/files/<category>')
    @login_required
    def files_by_category(category):
        if category not in CATEGORY_MAP:
            return 'Invalid category', 400

        page = request.args.get('page', 1, type=int)
        if page < 1:
            page = 1

        files, total = db.list_files_by_category(category, page=page, per_page=PER_PAGE)
        total_pages = max(1, math.ceil(total / PER_PAGE))

        return render_template(
            'category.html',
            files=files,
            category=category,
            category_name=CATEGORY_NAMES[category],
            page=page,
            total_pages=total_pages,
            total=total,
            video_mime=VIDEO_MIME,
        )

    @app.route('/login', methods=['GET', 'POST'])
    @limiter.limit('5 per minute')
    def login():
        if session.get('logged_in'):
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username', '')
            password = request.form.get('password', '')

            if username == USERNAME and PASSWORD_HASH and check_password_hash(PASSWORD_HASH, password):
                session.permanent = True
                session['logged_in'] = True
                flash('✅ 登录成功！')
                return redirect(url_for('index'))
            flash('❌ 用户名或密码错误')

        return render_template('login.html')

    @app.route('/logout')
    def logout():
        session.pop('logged_in', None)
        flash('👋 已退出登录')
        return redirect(url_for('login'))

    @app.route('/search')
    @login_required
    def search():
        query = request.args.get('q', '').strip()
        results = search_files(query) if query else []
        return render_template('search.html', query=query, results=results)

    @app.route('/delete/<filename>', methods=['POST'])
    @login_required
    def delete_file(filename):
        safe_name = safe_filename(filename)
        if not safe_name:
            flash('❌ 文件名无效')
            return redirect(request.referrer or url_for('index'))

        file_path = os.path.join(app.config['UPLOAD_FOLDER'], safe_name)
        if not os.path.exists(file_path):
            db.remove_file(safe_name)
            flash('❌ 文件不存在或已被删除')
            return redirect(request.referrer or url_for('index'))

        try:
            os.remove(file_path)
            pv.remove_preview_cache(safe_name)
            db.remove_file(safe_name)
            flash(f'🗑️ 已删除: {safe_name}')
        except OSError as e:
            flash(f'❌ 删除失败: {e}')

        return redirect(request.referrer or url_for('index'))

    return app


app = create_app()


if __name__ == '__main__':
    app.run(debug=DEBUG, host=HOST, port=PORT)
