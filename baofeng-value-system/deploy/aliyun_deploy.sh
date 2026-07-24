#!/usr/bin/env bash
# 将宝丰能源价值体系部署到阿里云 ECS（需本机已能 SSH 登录目标机）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${BAOFENG_HOST:?请设置 BAOFENG_HOST=公网IP}"
USER="${BAOFENG_USER:-root}"
PORT="${BAOFENG_PORT:-8765}"
REMOTE_DIR="${BAOFENG_REMOTE_DIR:-/opt/baofeng-value-system}"
SSH_KEY="${BAOFENG_SSH_KEY:-}"

SSH_OPTS=(-o StrictHostKeyChecking=accept-new)
if [[ -n "$SSH_KEY" ]]; then
  SSH_OPTS+=(-i "$SSH_KEY")
fi

echo "==> 目标: ${USER}@${HOST}  目录: ${REMOTE_DIR}  端口: ${PORT}"

ssh "${SSH_OPTS[@]}" "${USER}@${HOST}" "mkdir -p '${REMOTE_DIR}'"
rsync -az --delete \
  --exclude '.venv' \
  --exclude '__pycache__' \
  --exclude '.pytest_cache' \
  --exclude 'data/journal/latest_snapshot.json' \
  -e "ssh ${SSH_OPTS[*]}" \
  "${ROOT}/" "${USER}@${HOST}:${REMOTE_DIR}/"

ssh "${SSH_OPTS[@]}" "${USER}@${HOST}" bash -s <<EOF
set -euo pipefail
cd '${REMOTE_DIR}'
python3 -m venv .venv
. .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
sed "s/8765/${PORT}/g" deploy/baofeng-value.service > /tmp/baofeng-value.service
sudo cp /tmp/baofeng-value.service /etc/systemd/system/baofeng-value.service
sudo systemctl daemon-reload
sudo systemctl enable baofeng-value
sudo systemctl restart baofeng-value
sleep 1
systemctl --no-pager --full status baofeng-value | head -20
curl -fsS "http://127.0.0.1:${PORT}/api/health"
echo
EOF

echo "==> 部署完成，请访问: http://${HOST}:${PORT}/"
echo "==> 健康检查: curl http://${HOST}:${PORT}/api/health"
