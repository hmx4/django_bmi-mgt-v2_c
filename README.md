# BMI 管理網站（多容器版）

本專案使用 Docker Compose 建立三層容器架構：

- nginx：對外入口與反向代理
- Django + gunicorn：應用程式服務
- MySQL 8：資料庫服務

## 系統架構

```text
Browser
   |
   v
nginx (port 80)
   |
   v
web: Django + gunicorn (port 8000)
   |
   v
db: MySQL 8 (port 3306, host mapped 3307)
```

## 專案重點檔案

- [docker-compose.yml](docker-compose.yml)：定義 db、web、nginx 三個服務與 volumes
- [Dockerfile](Dockerfile)：建置 Django 映像，安裝 Python 套件與 MySQL 依賴
- [nginx/default.conf](nginx/default.conf)：代理到 web 容器，並提供 static 檔
- [config/settings.py](config/settings.py)：支援環境變數，預設使用 MySQL
- [requirements.txt](requirements.txt)：包含 Django、DRF、gunicorn、PyMySQL

## 先決條件

- 已安裝 Docker Desktop（或 Docker Engine + Compose Plugin）
- 可執行 `docker compose` 指令

## 一鍵啟動（多容器）

在專案根目錄執行：

```bash
docker compose up --build
```

啟動後：

- 網站入口：http://localhost/
- MySQL 對主機連接埠：3307

## 常用操作指令

1. 背景啟動

```bash
docker compose up -d --build
```

2. 停止服務

```bash
docker compose down
```

3. 停止並刪除資料庫資料（會清空 MySQL）

```bash
docker compose down -v
```

4. 查看服務狀態

```bash
docker compose ps
```

5. 查看日誌

```bash
docker compose logs -f
```

6. 進入 Django 容器

```bash
docker compose exec web sh
```

7. 建立 Django 管理員

```bash
docker compose exec web python manage.py createsuperuser
```

## 服務與環境變數

目前 [docker-compose.yml](docker-compose.yml) 內預設值如下：

- DB_ENGINE=mysql
- MYSQL_HOST=db
- MYSQL_PORT=3306
- MYSQL_DATABASE=bmi_mgt
- MYSQL_USER=bmi_user
- MYSQL_PASSWORD=bmi_password
- DJANGO_DEBUG=False
- DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,web,nginx
- DJANGO_CSRF_TRUSTED_ORIGINS=http://localhost

建議正式環境改為使用 `.env` 與更安全密碼，不要直接使用示範值。

## 啟動流程（web 容器）

web 服務啟動時會依序執行：

1. `python manage.py migrate`
2. `python manage.py collectstatic --noinput`
3. `gunicorn config.wsgi:application --bind 0.0.0.0:8000`

## 資料持久化

- `mysql_data` volume：保存 MySQL 資料
- `static_volume` volume：保存 collectstatic 產出的靜態檔，供 nginx 讀取

## Nginx 行為

[nginx/default.conf](nginx/default.conf) 目前設定：

- `location /static/`：由 nginx 直接提供靜態檔案
- `location /`：反向代理到 `web:8000`

## 本機非容器開發（可選）

如果你要在本機直接跑 Django（不透過 compose），可切回 SQLite：

```bash
set DB_ENGINE=sqlite3
python manage.py migrate
python manage.py runserver
```

## 故障排查

1. 網站無法開啟

- 檢查 `docker compose ps` 是否三個服務都在 `running`
- 檢查 `docker compose logs -f nginx web db`

2. Django 無法連線 MySQL

- 確認 db 健康檢查通過
- 確認 `MYSQL_*` 與 `DB_ENGINE` 設定一致

3. 靜態檔樣式沒載入

- 確認 web 啟動時 `collectstatic` 成功
- 確認 nginx 有掛載 `static_volume:/static:ro`

## 備註

- [Docker-Compose.xml](Docker-Compose.xml) 為命名需求對照檔。
- Docker Compose 官方實際執行格式仍是 YAML，請使用 [docker-compose.yml](docker-compose.yml)。

---

## 如何將專案上傳到 GitHub

1. [註冊 GitHub 帳號](https://github.com/)（如尚未註冊）。
2. 在 GitHub 建立新 repository（例如：`django_bmi-mgt-v2_c`）。
3. 在本機專案根目錄初始化 Git 並推送：

   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/<你的帳號>/<你的 repository>.git
   git branch -M main
   git push -u origin main
   ```

---

## 在另一台 Docker Host (Windows + WSL) 從 GitHub 下載並執行

1. 安裝 [Git](https://git-scm.com/) 與 [Docker Desktop](https://www.docker.com/products/docker-desktop/)（含 WSL2 支援）。
2. 開啟 WSL 終端機，切換到欲存放專案的目錄。
3. 下載專案原始碼：

   ```bash
   git clone https://github.com/<你的帳號>/<你的 repository>.git
   cd <你的 repository>
   ```

4. 啟動專案（於專案根目錄）：

   ```bash
   docker compose up --build
   ```

5. 等待三個服務（nginx/web/db）皆啟動完成。

---

## 在原主機開啟瀏覽器執行 Web 專案

1. 啟動 Docker Compose 後，於原主機（或同一區網內其他主機）開啟瀏覽器。
2. 輸入網址：

   - 本機端： [http://localhost/](http://localhost/)
   - 其他主機： [http://<Docker Host IP>/](http://<Docker Host IP>/)

3. 若需登入 Django 管理後台，請先建立管理員帳號：

   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

4. 登入網址：[http://localhost/admin/](http://localhost/admin/)

---