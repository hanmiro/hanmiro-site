#!/usr/bin/env bash
# hanmiro.cn 배포 — 腾讯云 轻量应用服务器에서 root 로 실행
# 사용: sudo bash deploy.sh /path/to/dist-cn.tar.gz [ssl]
#   ssl 을 붙이면 Let's Encrypt 인증서를 받아 https 를 켭니다 (DNS 가 이 서버를 가리킨 뒤에).
set -euo pipefail
TGZ="${1:?dist-cn.tar.gz 경로를 넣어주세요}"
WEB=/var/www/hanmiro.cn
CONF=/etc/nginx/conf.d/hanmiro.cn.conf

if ! command -v nginx >/dev/null 2>&1; then
  if command -v apt-get >/dev/null; then apt-get update -y && apt-get install -y nginx
  else (dnf install -y nginx || yum install -y nginx); fi
  systemctl enable nginx
fi

TMP=$(mktemp -d)
tar xzf "$TGZ" -C "$TMP"
mkdir -p "$WEB"
if [ -d "$WEB/assets" ]; then cp -a "$WEB" "${WEB}.bak-$(date +%Y%m%d%H%M)"; fi
rsync -a --delete "$TMP/hanmiro.cn/" "$WEB/" 2>/dev/null || { rm -rf "$WEB"/*; cp -a "$TMP/hanmiro.cn/." "$WEB/"; }
chmod -R a+rX "$WEB"
rm -rf "$TMP"

if [ ! -f "$CONF" ]; then
cat > "$CONF" <<'NGX'
server {
    listen 80;
    listen [::]:80;
    server_name hanmiro.cn www.hanmiro.cn;
    root /var/www/hanmiro.cn;
    index index.html;
    charset utf-8;

    if ($host = www.hanmiro.cn) { return 301 $scheme://hanmiro.cn$request_uri; }

    location / { try_files $uri $uri.html $uri/ =404; }
    location ~ \.html$ { add_header Cache-Control "no-cache"; }
    location /assets/ { expires 30d; add_header Cache-Control "public"; }
    error_page 404 /404.html;

    gzip on;
    gzip_types text/css application/javascript image/svg+xml application/xml;
}
NGX
fi
# 기본 사이트가 hanmiro.cn 요청을 가로채지 않도록
[ -L /etc/nginx/sites-enabled/default ] && rm -f /etc/nginx/sites-enabled/default || true

nginx -t && systemctl reload nginx
echo "OK: 파일 $(find "$WEB" -type f | wc -l)개 배포됨 → http://hanmiro.cn"

if [ "${2:-}" = "ssl" ]; then
  if ! command -v certbot >/dev/null 2>&1; then
    if command -v apt-get >/dev/null; then apt-get install -y certbot python3-certbot-nginx
    else (dnf install -y certbot python3-certbot-nginx || yum install -y certbot python3-certbot-nginx); fi
  fi
  certbot --nginx -d hanmiro.cn -d www.hanmiro.cn --redirect --agree-tos -m info@hanmiro.kr -n
  echo "OK: https://hanmiro.cn"
fi
