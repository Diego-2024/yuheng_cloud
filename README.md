# My Cloud

轻量级个人网盘，基于 Flask + SQLite，适合自建私有文件存储与在线预览。

支持图片、视频、文档等多类型文件管理，内置 Office / PDF 在线预览、多文件批量上传、分类浏览与全文搜索，部署简单，资源占用低。

## 功能特性

- **文件管理**：上传、下载、删除、同名自动重命名
- **多文件上传**：支持一次选择或拖拽多个文件，可分批追加，带上传进度
- **分类浏览**：图片 / 视频 / 文档 / 其他，分页展示
- **全文搜索**：按文件名快速检索
- **在线预览**
  - PDF：PDF.js 分块加载，大文件逐页渲染
  - Office（doc/docx/xls/xlsx/ppt/pptx）：LibreOffice 转 PDF 后预览
  - 文本（txt/md/csv）、HTML 直接预览
  - 左侧页面缩略图、缩放、适应宽度、页码跳转
- **首页仪表盘**：容量统计、分类数量、最近上传
- **安全机制**：登录鉴权、CSRF 防护、登录限流、Session 安全选项、禁止直接访问 uploads 目录

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.7+、Flask、SQLite |
| 前端 | 原生 HTML / CSS / JavaScript |
| 文档预览 | LibreOffice、PDF.js |
| 安全 | Flask-WTF、Flask-Limiter |
| 部署 | Gunicorn + Nginx（推荐） |

## 环境要求

- Python 3.7 及以上
- **LibreOffice**（文档在线预览必需）

  ```bash
  # Debian / Ubuntu
  sudo apt install libreoffice

  # CentOS
  sudo yum install libreoffice
  ```

- 生产环境建议配合 Nginx 反向代理

## 快速开始

### 1. 克隆项目

```bash
git clone https://gitee.com/shenghao-gzhu/yuheng_cloud.git
cd yuheng_cloud
```

### 2. 创建虚拟环境并安装依赖

```bash
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. 配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，至少配置以下三项：

```env
CLOUD_USERNAME=你的用户名
CLOUD_PASSWORD_HASH=密码哈希
SECRET_KEY=随机密钥
```

生成密码哈希：

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('你的密码'))"
```

生成随机密钥：

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 4. 启动服务

开发环境：

```bash
python run.py
```

默认监听 `http://0.0.0.0:5004`，浏览器访问后使用 `.env` 中配置的用户名和密码登录。

## 配置说明

`.env` 支持的环境变量：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `CLOUD_USERNAME` | 登录用户名 | `diego` |
| `CLOUD_PASSWORD_HASH` | 登录密码哈希（必填） | — |
| `SECRET_KEY` | Flask Session 密钥（必填） | — |
| `HOST` | 监听地址 | `0.0.0.0` |
| `PORT` | 监听端口 | `5004` |
| `FLASK_DEBUG` | 调试模式 | `0` |
| `MAX_TOTAL_SIZE` | 网盘总容量（字节） | `5368709120`（5 GB） |
| `MAX_FILE_SIZE` | 单文件大小上限（字节） | `1073741824`（1 GB） |
| `PER_PAGE` | 分类页每页条数 | `24` |
| `SESSION_DAYS` | 登录保持天数 | `1` |

## 生产部署

### 使用 Gunicorn

```bash
source venv/bin/activate
gunicorn -w 2 -b 127.0.0.1:5004 --timeout 600 wsgi:app
```

### Nginx 反向代理

参考 `deploy/nginx-cloud.yuheng.uno.conf`，将 `server_name`、证书路径改为你的域名后使用。

关键配置：

```nginx
client_max_body_size 2000M;   # 允许大文件上传

location / {
    proxy_pass http://127.0.0.1:5004;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 600s;
    proxy_send_timeout 600s;
}
```

> 文档预览涉及 LibreOffice 转换，建议将 `proxy_read_timeout` 设置为 600 秒或更长。

## 项目结构

```
my_cloud/
├── run.py              # 应用入口
├── wsgi.py             # WSGI 入口（Gunicorn）
├── config.py           # 配置项
├── database.py         # SQLite 数据库
├── doc_preview.py      # 文档预览与 PDF 缓存
├── services.py         # 业务逻辑
├── utils.py            # 工具函数
├── requirements.txt
├── .env.example
├── fonts/              # 中文字体（Office 转 PDF 中文显示）
├── templates/          # 页面模板
├── static/             # 静态资源（CSS / JS / PDF.js）
├── uploads/            # 用户上传目录（运行时生成）
├── preview_cache/      # 文档预览缓存（运行时生成）
└── deploy/             # Nginx 部署示例
```

## 支持的文件类型

| 分类 | 格式 |
|------|------|
| 图片 | png, jpg, jpeg, gif, webp, bmp, svg |
| 视频 | mp4, mov, avi, mkv, flv, wmv |
| 文档 | pdf, txt, doc, docx, xls, xlsx, ppt, pptx, csv, md, html |
| 其他 | zip, rar, 7z, mp3, m 等 |

## 截图

> 待补充：可将截图放在 `docs/images/` 目录下。

| 首页 | 文件分类 | 文档预览 |
|------|----------|----------|
| ![首页](docs/images/home.png) | ![分类](docs/images/category.png) | ![预览](docs/images/preview.png) |

## 常见问题

**Q：Office 文档预览中文显示为方框？**

项目内置 Noto Sans CJK 中文字体（`fonts/` 目录），LibreOffice 转换时会自动使用。若仍异常，请确认 `fonts/NotoSansCJKsc-Regular.otf` 存在且 LibreOffice 已正确安装。

**Q：上传大文件失败？**

检查 Nginx 的 `client_max_body_size` 和 `.env` 中的 `MAX_FILE_SIZE`、`MAX_TOTAL_SIZE` 配置。

**Q：预览速度慢？**

首次预览 Office 文档需 LibreOffice 转换，结果会缓存到 `preview_cache/`。PDF 使用 PDF.js 分块加载，会先显示第一页，其余页面后台渲染。

**Q：如何重置密码？**

修改 `.env` 中的 `CLOUD_PASSWORD_HASH`，重新生成哈希后重启服务即可。

## 开源注意事项

上传代码前请确认：

- [ ] `.env` 未纳入版本控制
- [ ] `uploads/`、`files.db`、`preview_cache/` 未纳入版本控制
- [ ] 部署配置中的域名、证书路径已替换为示例值

## 第三方依赖

- [PDF.js](https://github.com/mozilla/pdf.js) — Apache License 2.0
- [Noto Sans CJK](https://github.com/googlefonts/noto-cjk) — SIL Open Font License 1.1
- [Flask](https://flask.palletsprojects.com/) 及相关 Python 库

## License

待补充（建议使用 MIT 协议）。

## 致谢

如果这个项目对你有帮助，欢迎 Star 或提交 Issue / PR。
