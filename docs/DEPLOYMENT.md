# ContractIQ Deployment Guide 🚀

This guide explains how to deploy **ContractIQ** using its **native Python runtime** on cloud platforms like **Render**, as well as on dedicated Linux VPS servers.

> [!NOTE]
> ContractIQ uses a native Python and FastAPI architecture. Docker containers and Streamlit are **not** used.

---

## 1. Deployment Architecture Overview

- **Framework**: FastAPI (Python ASGI)
- **Web Server**: Uvicorn (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
- **Runtime**: Native Python 3.10+ (Python 3.11 recommended on Render)
- **Health Check Path**: `/` (returns HTTP 200 on landing page)
- **Storage**: Temporary local folder (`temp_storage/`) with automated 60-minute TTL cleanup and manual purge
- **External Dependencies**: Zero external API dependencies (operates with local heuristic parsing and BM25 search)

---

## 2. Deploying to Render (Native Python Web Service)

Render provides native Python hosting that builds directly from `requirements.txt` without Docker.

### Method A: Manual Setup via Render Dashboard

1. **Push your code to GitHub or GitLab**:
   Ensure your repository is pushed with the `.gitignore` excluding `.venv`, `.env`, and `temp_storage/*`.

2. **Create a new Web Service**:
   - Log in to your [Render Dashboard](https://dashboard.render.com).
   - Click **New +** and select **Web Service**.
   - Connect your ContractIQ repository.

3. **Configure Service Settings**:
   - **Name**: `contractiq` (or your preferred name)
   - **Region**: Choose the region closest to you (e.g., Oregon, Frankfurt, Singapore)
   - **Branch**: `main`
   - **Root Directory**: Leave blank (repository root)
   - **Runtime**: **`Python`** (select native Python runtime, **not** Docker)
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type / Plan**: `Free` or `Starter`

4. **Configure Health Check**:
   - Under **Advanced Settings**, set **Health Check Path** to `/`.

5. **Set Environment Variables**:
   Under the **Environment Variables** section, add:
   | Key | Value | Note |
   | :--- | :--- | :--- |
   | `APP_ENV` | `production` | Enables production mode |
   | `SESSION_TTL_SECONDS` | `3600` | Purges uploaded documents after 1 hour |
   | `CONTRACTIQ_JURISDICTION` | `US-GENERAL` | Default jurisdiction baseline |
   | `PYTHON_VERSION` | `3.11.9` | Pins Python version in Render environment |

   > [!IMPORTANT]
   > Do **not** hardcode a port in the start command. Render dynamically allocates a port for your service and exposes it through the `$PORT` environment variable. The start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT` binds Uvicorn to this port correctly.

6. **Deploy**:
   - Click **Create Web Service**.
   - Render will run `pip install -r requirements.txt`, start Uvicorn, verify the `/` health check, and publish your service at `https://<your-service-name>.onrender.com`.

---

### Method B: Blueprint Deployment using `render.yaml`

ContractIQ includes a preconfigured `render.yaml` Blueprint file in the repository root:

```yaml
services:
  - type: web
    name: contractiq
    runtime: python
    buildCommand: pip install -r requirements.txt
    startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT
    healthCheckPath: /
    plan: free
    envVars:
      - key: APP_ENV
        value: production
      - key: SESSION_TTL_SECONDS
        value: 3600
      - key: CONTRACTIQ_JURISDICTION
        value: US-GENERAL
      - key: PYTHON_VERSION
        value: 3.11.9
```

To deploy via Blueprint:
1. In Render Dashboard, click **New +** -> **Blueprint**.
2. Connect your repository. Render will automatically detect `render.yaml` and populate all build, start, health check, and environment variable configurations.
3. Click **Apply** to deploy.

---

## 3. Storage, Data Retention, & Cloud Privacy Notice

ContractIQ handles sensitive residential lease agreements and is designed with strict data isolation. Please understand how data handling differs between local and cloud execution:

### Hosted Cloud Storage (Render) vs. Local Execution
- **When running locally (`http://127.0.0.1:8000`)**: All uploaded files and extracted text remain 100% on the user's personal machine. No data is transmitted externally.
- **When hosted on Render**: Uploaded contracts, parsed text, and comparison results are stored in temporary subdirectories inside `temp_storage/` **on Render's hosted servers**, not on the visitor's device.
- **Ephemeral Storage**: Render's native web services use ephemeral disk storage. If the Render service restarts, redeploys, or spins down due to inactivity (on Render's free tier), any unpurged files in `temp_storage/` are discarded.
- **Data Cleanup Lifecycle**:
  1. **Immediate User Purge**: Users can click the **"🗑️ Delete Document & Data"** or **"🗑️ Delete Comparison & Data"** button at any time to immediately remove all uploaded files and session metadata from disk.
  2. **Automated Expiry**: During application startup and ongoing requests, the server sweeps `temp_storage/` and deletes any session folders whose age exceeds `SESSION_TTL_SECONDS` (default: 3600 seconds / 1 hour).
  3. **Git Exclusion**: The `temp_storage/*` directory is strictly excluded from version control via `.gitignore`.
- **Sanitized Logging**: Application logs intentionally redact contract contents, personally identifiable information (PII), and raw extracted text.

---

## 4. Optional OCR Status in Cloud Environments

- **Text-based Documents**: ContractIQ natively parses text-based PDF, DOCX, and TXT documents using pure Python libraries (`pypdf`, `python-docx`) without external system binaries.
- **Scanned / Raster PDFs**: OCR support for scanned image-only PDFs requires system-level binaries (`tesseract-ocr`) and the `pytesseract` bridge.
- **Native Render Environment**: System-level packages like Tesseract are **not** installed by default in Render's native Python runtime. If a user uploads a scanned image-only PDF, ContractIQ detects that no text could be extracted and returns an informative diagnostic message:
  > *"Could not extract text from this PDF because it appears to be a scanned image or raster document. To review this contract, please upload a text-based PDF, DOCX, or TXT file."*
- This design ensures transparent reporting rather than producing corrupt or silent failures.

---

## 5. Alternative Deployment: Linux VPS (Ubuntu 22.04 / 24.04 LTS)

If you wish to host ContractIQ on a dedicated Linux VPS (e.g. DigitalOcean, AWS EC2, Linode, or Hetzner) with optional system Tesseract OCR:

### 1. System Packages & Python Setup
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv git nginx curl
# Optional: install Tesseract OCR if scanned PDF support is needed on VPS
sudo apt install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa
```

### 2. Application Setup
```bash
sudo useradd -m -s /bin/bash contractiq
sudo su - contractiq

git clone https://github.com/your-username/ContractIQ.git /home/contractiq/app
cd /home/contractiq/app

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
exit
```

### 3. Systemd Service Configuration
Create `/etc/systemd/system/contractiq.service`:
```ini
[Unit]
Description=ContractIQ FastAPI Native Service
After=network.target

[Service]
User=contractiq
Group=contractiq
WorkingDirectory=/home/contractiq/app
Environment="PATH=/home/contractiq/app/.venv/bin"
Environment="APP_ENV=production"
Environment="HOST=127.0.0.1"
Environment="PORT=8000"
Environment="SESSION_TTL_SECONDS=3600"
ExecStart=/home/contractiq/app/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2 --proxy-headers
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable contractiq
sudo systemctl start contractiq
sudo systemctl status contractiq
```

### 4. Nginx Reverse Proxy & TLS Configuration
Create `/etc/nginx/sites-available/contractiq`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    client_max_body_size 12M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /home/contractiq/app/app/static/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }
}
```

Enable site and restart Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/contractiq /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

Add HTTPS with Let's Encrypt:
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

## 6. Pre-Flight Verification & Health Checks

Before directing user traffic to the deployment:
1. **Health Check**: Confirm that GET request to `/` returns HTTP status `200`.
2. **Demo Contract Review**: Click **"Try Demo Residential Lease"** to verify text rendering, clause segmentation, attention labels, and Q&A engine.
3. **Demo Version Comparison**: Click **"Compare Leases"** -> **"Try Demo Lease Comparison"** to test side-by-side diff generation and remapping.
4. **Data Purge**: Verify that clicking **"Delete Document & Data"** purges the session directory from `temp_storage/`.
