# Yuheng Cloud

轻量级个人网盘，基于 Flask + SQLite，适合自建私有文件存储与在线预览。

## 功能特性

- **登录鉴权**：用户名密码登录，Session 保持，登录限流防暴力破解
- **文件管理**：上传、下载、删除、同名自动重命名
- **多文件上传**：支持选择或拖拽多个文件，可分批追加，带上传进度
- **分类浏览**：图片 / 视频 / 文档 / 其他，分页展示，支持页内文件名筛选
- **图片预览**：图片分类页缩略图展示，点击可在线查看
- **视频播放**：视频分类页内置播放器，支持在线播放
- **全文搜索**：顶部搜索栏按文件名快速检索
- **在线预览**：PDF（PDF.js）、Office（LibreOffice 转 PDF）、文本 / HTML，支持缩略图导航与缩放
- **首页仪表盘**：容量统计、分类数量、最近上传
- **安全机制**：CSRF 防护、禁止直接访问 uploads 目录

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.7+、Flask、SQLite |
| 前端 | 原生 HTML / CSS / JavaScript |
| 文档预览 | LibreOffice、PDF.js |
| 部署 | Gunicorn + Nginx（推荐） |

## 环境要求

- Python 3.7+
- **LibreOffice**（Office 文档预览必需）

```bash
# Debian / Ubuntu
sudo apt install libreoffice

# CentOS
sudo yum install libreoffice
```

## 快速开始

```bash
git clone https://gitee.com/shenghao-gzhu/yuheng_cloud.git
cd yuheng_cloud

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# 编辑 .env，配置 CLOUD_USERNAME、CLOUD_PASSWORD_HASH、SECRET_KEY

python run.py
```

默认监听 `http://0.0.0.0:5004`。

**生成密码哈希：**

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('你的密码'))"
```

**生成随机密钥：**

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `CLOUD_USERNAME` | 登录用户名 | `admin` |
| `CLOUD_PASSWORD_HASH` | 登录密码哈希（必填） | — |
| `SECRET_KEY` | Flask Session 密钥（必填） | — |
| `HOST` | 监听地址 | `0.0.0.0` |
| `PORT` | 监听端口 | `5004` |
| `MAX_TOTAL_SIZE` | 网盘总容量（字节） | `5368709120`（5 GB） |
| `MAX_FILE_SIZE` | 单文件大小上限（字节） | `1073741824`（1 GB） |
| `PER_PAGE` | 分类页每页条数 | `24` |
| `SESSION_DAYS` | 登录保持天数 | `1` |

## 生产部署

```bash
source venv/bin/activate
gunicorn -w 2 -b 127.0.0.1:5004 --timeout 600 wsgi:app
```

Nginx 反向代理示例见 [`deploy/nginx.example.conf`](deploy/nginx.example.conf)。大文件上传需设置 `client_max_body_size`，文档预览建议 `proxy_read_timeout` ≥ 600 秒。

## 项目结构

```
yuheng_cloud/
├── run.py / wsgi.py    # 应用入口
├── config.py           # 配置
├── database.py         # SQLite
├── doc_preview.py      # 文档预览
├── services.py         # 业务逻辑
├── templates/          # 页面模板
├── static/             # 静态资源
├── docs/images/        # README 截图
├── fonts/              # 中文字体（Office 转 PDF）
├── uploads/            # 用户上传（运行时）
└── deploy/             # Nginx 示例
```

## 支持的文件类型

| 分类 | 格式 |
|------|------|
| 图片 | png, jpg, jpeg, gif, webp, bmp, svg |
| 视频 | mp4, mov, avi, mkv, flv, wmv |
| 文档 | pdf, txt, doc, docx, xls, xlsx, ppt, pptx, csv, md, html |
| 其他 | zip, rar, 7z, mp3, m 等 |

## 界面预览

### 登录

用户名密码登录，支持登录限流与 Session 保持。

![登录页面](docs/images/login.png)

### 首页仪表盘

展示已用容量、文件总数、四大分类入口，以及最近上传的文件列表。

![首页仪表盘](docs/images/home.png)

### 多文件上传

支持一次选择或拖拽多个文件，可分批追加，单文件最大 1 GB。

![多文件上传](docs/images/upload.png)

### 分类浏览

按图片、视频、文档、其他分类分页展示，支持页内文件名筛选、下载与删除。

#### 图片

![图片分类](docs/images/category-images.png)

#### 视频

内置视频播放器，支持在线播放、下载与删除。

![视频分类](docs/images/category-videos.png)

#### 其他文件

压缩包、脚本等非预览类文件的统一管理。

![其他文件分类](docs/images/category-others.png)

### 在线预览

PDF 使用 PDF.js 渲染，Office 文档通过 LibreOffice 转 PDF 后预览，均支持缩略图导航与缩放。

#### PDF 预览

![PDF 在线预览](docs/images/preview-pdf.png)

#### PPT 预览

![PPT 在线预览](docs/images/preview-ppt.png)

## 常见问题

**Office 预览中文乱码/方框？**  
确认 `fonts/NotoSansCJKsc-Regular.otf` 存在，且 LibreOffice 已安装。

**上传大文件失败？**  
检查 Nginx 的 `client_max_body_size` 及 `.env` 中的 `MAX_FILE_SIZE`、`MAX_TOTAL_SIZE`。

**预览速度慢？**  
Office 首次预览需 LibreOffice 转换，结果缓存于 `preview_cache/`；PDF 使用 PDF.js 分块加载。

**重置密码？**  
修改 `.env` 中的 `CLOUD_PASSWORD_HASH` 后重启服务。

## License

[MIT](LICENSE)

## 第三方依赖

- [PDF.js](https://github.com/mozilla/pdf.js) — Apache License 2.0
- [Noto Sans CJK](https://github.com/googlefonts/noto-cjk) — SIL Open Font License 1.1
