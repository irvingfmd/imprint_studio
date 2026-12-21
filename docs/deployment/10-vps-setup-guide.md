# Guía de configuración del VPS

## Tonko

Versión: 1.0

Estado: Lista para ejecución

---

# Requisitos previos

Antes de empezar necesitas:

* Un VPS con Ubuntu 22.04+ (Hetzner recomendado: 2 vCPU, 4 GB RAM, 40 GB SSD)
* Un dominio apuntando a Cloudflare
* Cuenta de Brevo (emails)
* Repositorio en GitHub con el código de Tonko
* Opcional: cuenta de Cloudinary — los archivos ya funcionan en disco local
  del VPS con respaldo (Paso 13), Cloudinary solo aplica si más adelante
  decides usarlo en vez de eso

---

# Paso 1 — Acceso inicial y seguridad

## Conectar al VPS

```bash
ssh root@TU_IP_DEL_VPS
```

## Crear usuario de deploy

```bash
adduser deploy
usermod -aG sudo deploy
```

## Configurar SSH keys

Desde tu máquina local:

```bash
ssh-copy-id deploy@TU_IP_DEL_VPS
```

## Deshabilitar acceso root por SSH

```bash
sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config
sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
systemctl restart sshd
```

## Firewall

```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw enable
```

---

# Paso 2 — Instalar dependencias del sistema

```bash
sudo apt update && sudo apt upgrade -y

sudo apt install -y \
  python3.12 python3.12-venv python3.12-dev \
  postgresql postgresql-contrib \
  nginx \
  certbot python3-certbot-nginx \
  git curl
```

Si Python 3.12 no está disponible en los repos por defecto:

```bash
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install -y python3.12 python3.12-venv python3.12-dev
```

---

# Paso 3 — PostgreSQL

## Crear base de datos y usuario

```bash
sudo -u postgres psql
```

```sql
CREATE DATABASE tonko;
CREATE USER tonko_user WITH PASSWORD 'TU_PASSWORD_SEGURO';

ALTER ROLE tonko_user SET client_encoding TO 'utf8';
ALTER ROLE tonko_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE tonko_user SET timezone TO 'America/Mexico_City';

GRANT ALL PRIVILEGES ON DATABASE tonko TO tonko_user;

\q
```

---

# Paso 4 — Clonar el proyecto

```bash
sudo mkdir -p /opt/tonko
sudo chown deploy:deploy /opt/tonko

git clone https://github.com/TU_USUARIO/tonko.git /opt/tonko
cd /opt/tonko
```

---

# Paso 5 — Backend

## Entorno virtual

```bash
cd /opt/tonko/backend
python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Variables de entorno

```bash
cp /opt/tonko/.env.example /opt/tonko/backend/.env
```

Editar `/opt/tonko/backend/.env` con valores reales:

```env
# Django
DJANGO_SECRET_KEY=<genera con: python3 -c "import secrets; print(secrets.token_hex(50))">
DEBUG=False
ALLOWED_HOSTS=tudominio.com,www.tudominio.com

# Base de datos
USE_SQLITE=false
DB_NAME=tonko
DB_USER=tonko_user
DB_PASSWORD=TU_PASSWORD_SEGURO
DB_HOST=localhost
DB_PORT=5432

# JWT
JWT_ACCESS_MINUTES=60
JWT_REFRESH_DAYS=7

# CORS — solo el dominio del frontend
CORS_ALLOWED_ORIGINS=https://tudominio.com
CSRF_TRUSTED_ORIGINS=https://tudominio.com

# Cloudinary
CLOUDINARY_CLOUD_NAME=tu_cloud_name
CLOUDINARY_API_KEY=tu_api_key
CLOUDINARY_API_SECRET=tu_api_secret

# Brevo (SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=tu_usuario_brevo
EMAIL_HOST_PASSWORD=tu_api_key_brevo
DEFAULT_FROM_EMAIL=Tonko <noreply@tudominio.com>

# WhatsApp (dejar vacío si aún no se configura)
WHATSAPP_ACCESS_TOKEN=
WHATSAPP_PHONE_ID=

# Scheduler — activar en producción
SCHEDULER_AUTOSTART=true

# Logging
DJANGO_LOG_LEVEL=WARNING
```

## Migraciones y datos iniciales

```bash
cd /opt/tonko/backend
source venv/bin/activate

python manage.py migrate --noinput
python manage.py createcachetable
python manage.py collectstatic --noinput
python manage.py seed_initial_data
python manage.py createsuperuser
```

`createcachetable` crea la tabla del cache (respaldado por PostgreSQL, no Redis)
que usan los throttles de OTP/registro/cotizador público — con `--workers 3`
en Gunicorn, cada worker tiene su propia memoria, así que sin esta tabla
compartida el límite de intentos se podría saltar rotando entre workers. Solo
hace falta correrlo una vez (no es una migración normal, no se repite en
despliegues futuros salvo que se borre la tabla).

## Verificar

```bash
python manage.py check --deploy
```

---

# Paso 6 — Gunicorn (systemd)

## Crear archivo de servicio

```bash
sudo nano /etc/systemd/system/tonko.service
```

Contenido:

```ini
[Unit]
Description=Tonko — Gunicorn
After=network.target postgresql.service

[Service]
User=deploy
Group=deploy
WorkingDirectory=/opt/tonko/backend
EnvironmentFile=/opt/tonko/backend/.env
ExecStart=/opt/tonko/backend/venv/bin/gunicorn config.wsgi:application \
  --workers 3 \
  --threads 2 \
  --worker-class gthread \
  --bind unix:/run/tonko.sock \
  --timeout 120 \
  --access-logfile /var/log/tonko/access.log \
  --error-logfile /var/log/tonko/error.log
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

## Crear directorio de logs y socket

```bash
sudo mkdir -p /var/log/tonko
sudo chown deploy:deploy /var/log/tonko

sudo mkdir -p /run
```

## Habilitar e iniciar

```bash
sudo systemctl daemon-reload
sudo systemctl enable tonko
sudo systemctl start tonko
sudo systemctl status tonko
```

---

# Paso 7 — Frontend (build)

En tu máquina local o en el VPS:

```bash
cd /opt/tonko/frontend
# Si Node no está instalado en el VPS:
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs

npm ci
npm run build
```

Copiar el build a la ruta que sirve Nginx:

```bash
sudo mkdir -p /var/www/tonko
sudo cp -r /opt/tonko/frontend/dist/* /var/www/tonko/
sudo chown -R www-data:www-data /var/www/tonko
```

---

# Paso 8 — Nginx

## Crear configuración

```bash
sudo nano /etc/nginx/sites-available/tonko
```

Contenido:

```nginx
# Redirigir HTTP a HTTPS
server {
    listen 80;
    server_name tudominio.com www.tudominio.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name tudominio.com www.tudominio.com;

    # SSL — Let's Encrypt (certbot los configura automáticamente)
    ssl_certificate /etc/letsencrypt/live/tudominio.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tudominio.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

    # ── Frontend (SPA) ──
    root /var/www/tonko;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # ── API (backend) ──
    location /api/ {
        proxy_pass http://unix:/run/tonko.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 20M;
    }

    # ── Django admin ──
    location /admin/ {
        proxy_pass http://unix:/run/tonko.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # ── Archivos estáticos de Django (admin CSS/JS) ──
    location /static/ {
        alias /opt/tonko/backend/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # ── Archivos subidos (comprobantes de pago, STL, imágenes) ──
    # NUNCA agregar un location público para /media/ — expondría comprobantes
    # de pago de cualquier cliente a quien tenga la URL. El backend valida
    # dueño/admin y emite un enlace firmado de corta duración que redirige
    # aquí vía X-Accel-Redirect (ver backend/core/media_access.py).
    location /protected-media/ {
        internal;
        alias /opt/tonko/backend/media/;
    }

    # Seguridad
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;

    # Gzip
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml;
    gzip_min_length 256;
}
```

## Habilitar el sitio

```bash
sudo ln -s /etc/nginx/sites-available/tonko /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

---

# Paso 9 — SSL con Let's Encrypt

Antes de este paso, el DNS ya debe apuntar al VPS.

```bash
sudo certbot --nginx -d tudominio.com -d www.tudominio.com
```

Certbot modifica la configuración de Nginx automáticamente y configura renovación automática.

Verificar renovación:

```bash
sudo certbot renew --dry-run
```

---

# Paso 10 — Cloudflare DNS

En el panel de Cloudflare:

| Tipo | Nombre | Contenido | Proxy |
|------|--------|-----------|-------|
| A | @ | IP_DEL_VPS | Proxied (naranja) |
| A | www | IP_DEL_VPS | Proxied (naranja) |

Configuración SSL de Cloudflare:

* SSL/TLS → modo **Full (strict)**
* Edge Certificates → Always Use HTTPS: **On**
* Edge Certificates → Minimum TLS Version: **1.2**

---

# Paso 11 — GitHub Secrets (CI/CD)

En GitHub → Settings → Secrets and variables → Actions, crear:

| Secret | Valor |
|--------|-------|
| `VPS_HOST` | IP o dominio del VPS |
| `VPS_USER` | `deploy` |
| `VPS_SSH_KEY` | Clave privada SSH del usuario deploy |

En GitHub → Settings → Environments, crear el environment `production`.

El pipeline `deploy.yml` se activa automáticamente cuando CI pasa en `main`.

---

# Paso 12 — Permisos para deploy automático

El usuario `deploy` necesita reiniciar servicios sin password:

```bash
sudo visudo -f /etc/sudoers.d/deploy
```

Contenido:

```
deploy ALL=(ALL) NOPASSWD: /bin/systemctl restart tonko
deploy ALL=(ALL) NOPASSWD: /bin/systemctl reload nginx
```

---

# Paso 13 — Backups automáticos

## Script de backup

```bash
sudo nano /opt/tonko/backup.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/opt/tonko/backups"
MEDIA_DIR="/opt/tonko/backend/media"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

mkdir -p "$BACKUP_DIR"

pg_dump -U tonko_user -h localhost tonko \
  | gzip > "$BACKUP_DIR/db_${TIMESTAMP}.sql.gz"

# Comprobantes de pago y archivos STL/imágenes subidos por clientes — se
# guardan localmente en este VPS (ver nota sobre almacenamiento más abajo),
# así que también necesitan respaldo. Sin esto, un disco perdido borra para
# siempre los comprobantes de pago y los modelos 3D de los clientes.
tar -czf "$BACKUP_DIR/media_${TIMESTAMP}.tar.gz" -C "$(dirname "$MEDIA_DIR")" "$(basename "$MEDIA_DIR")"

# Retener solo 30 días
find "$BACKUP_DIR" -name "db_*.sql.gz" -mtime +30 -delete
find "$BACKUP_DIR" -name "media_*.tar.gz" -mtime +30 -delete
```

> **Importante:** este script deja los respaldos en el mismo disco del VPS —
> protege contra "borré algo por error", pero no contra "el VPS entero se
> perdió". Para eso hace falta copiar `$BACKUP_DIR` a otro lugar (otro
> servidor, un bucket S3/B2, o incluso descargarlo periódicamente a tu
> computadora) — no incluido aquí porque depende de qué servicio de
> almacenamiento externo prefieras.

```bash
sudo chmod +x /opt/tonko/backup.sh
```

## Cron (diario a las 3am)

```bash
crontab -e
```

```
0 3 * * * /opt/tonko/backup.sh >> /var/log/tonko/backup.log 2>&1
```

---

# Paso 14 — Rotación de logs

```bash
sudo nano /etc/logrotate.d/tonko
```

```
/var/log/tonko/*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    copytruncate
}
```

---

# Paso 15 — Monitoreo

Configurar [UptimeRobot](https://uptimerobot.com) (plan gratuito):

* Monitor tipo HTTP(s)
* URL: `https://tudominio.com/api/v1/admin/dashboard/` (o cualquier endpoint de health)
* Intervalo: 5 minutos
* Alerta: email

---

# Checklist post-deploy

```
[ ] HTTPS funciona (candado verde)
[ ] https://tudominio.com carga el frontend
[ ] https://tudominio.com/api/v1/auth/otp/send/ responde 400 (sin datos)
[ ] https://tudominio.com/admin/ carga Django admin
[ ] OTP funciona (login de un cliente ya dado de alta desde el panel admin)
[ ] Crear pedido funciona
[ ] Subir archivo funciona
[ ] Dashboard admin carga métricas
[ ] Backup manual ejecuta sin error
[ ] UptimeRobot reporta UP
[ ] GitHub Actions deploy ejecuta correctamente
```

---

# Comandos útiles de operación

```bash
# Ver logs de la app
sudo journalctl -u tonko -f

# Ver logs de Nginx
sudo tail -f /var/log/nginx/error.log

# Reiniciar backend
sudo systemctl restart tonko

# Recargar Nginx (sin downtime)
sudo systemctl reload nginx

# Entrar al shell de Django
cd /opt/tonko/backend
source venv/bin/activate
python manage.py shell

# Backup manual
/opt/tonko/backup.sh

# Renovar SSL manualmente
sudo certbot renew
```

---

# Diagrama de flujo final

```
Internet
   ↓
Cloudflare (DNS + CDN + SSL edge)
   ↓
VPS :443
   ↓
Nginx
   ├── /              → /var/www/tonko/ (Vue SPA)
   ├── /api/           → unix:/run/tonko.sock (Gunicorn → Django)
   ├── /admin/         → unix:/run/tonko.sock (Gunicorn → Django)
   └── /static/        → /opt/tonko/backend/staticfiles/
```

---

# Estado del documento

Versión: 1.0

Fuente oficial para la configuración inicial del VPS de producción.
