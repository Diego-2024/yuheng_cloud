import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
DATABASE_PATH = os.path.join(BASE_DIR, 'files.db')

USERNAME = os.environ.get('CLOUD_USERNAME', 'admin')
PASSWORD_HASH = os.environ.get('CLOUD_PASSWORD_HASH', '')
SECRET_KEY = os.environ.get('SECRET_KEY', 'change-me-in-production')

MAX_TOTAL_SIZE = int(os.environ.get('MAX_TOTAL_SIZE', 5 * 1024 ** 3))
MAX_FILE_SIZE = int(os.environ.get('MAX_FILE_SIZE', 1 * 1024 ** 3))
PER_PAGE = int(os.environ.get('PER_PAGE', 24))
SESSION_DAYS = int(os.environ.get('SESSION_DAYS', 1))

DEBUG = os.environ.get('FLASK_DEBUG', '0') == '1'
HOST = os.environ.get('HOST', '0.0.0.0')
PORT = int(os.environ.get('PORT', 5004))

ALLOWED_EXTENSIONS = {
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg',
    'mp4', 'mov', 'avi', 'mkv', 'flv', 'wmv',
    'pdf', 'txt', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx',
    'csv', 'md', 'html',
    'zip', 'rar', '7z', 'm', 'mp3',
}

CATEGORY_MAP = {
    'images': {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'},
    'videos': {'mp4', 'mov', 'avi', 'mkv', 'flv', 'wmv'},
    'documents': {'pdf', 'txt', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'csv', 'md', 'html'},
    'others': set(),
}

CATEGORY_NAMES = {
    'images': '图片',
    'videos': '视频',
    'documents': '文档',
    'others': '其他',
}

IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'}
IMAGE_MIME = {
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
    'bmp': 'image/bmp',
    'svg': 'image/svg+xml',
}

VIDEO_MIME = {
    'mp4': 'video/mp4',
    'mov': 'video/quicktime',
    'avi': 'video/x-msvideo',
    'mkv': 'video/x-matroska',
    'flv': 'video/x-flv',
    'wmv': 'video/x-ms-wmv',
}

SESSION_LIFETIME = timedelta(days=SESSION_DAYS)
