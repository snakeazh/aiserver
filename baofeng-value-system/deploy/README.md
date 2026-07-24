# 宝丰能源价值体系 — 阿里云 ECS 部署

本目录用于把看板部署到阿里云轻量/ECS。当前 Cursor 云环境**没有**你的服务器 IP / SSH 密钥，因此不会自动连机；配好凭证后按下面执行即可。

## 你需要提供

1. ECS 公网 IP（或域名）
2. SSH 用户（常见 `root` 或 `ubuntu`）
3. 登录方式：私钥，或已配置免密的跳板

安全组放行：**8765**（或你改成的端口；若前面挂 Nginx 则放行 80/443）。

## 方式 A：一键脚本（推荐）

在**能 SSH 到 ECS 的机器**上：

```bash
export BAOFENG_HOST=你的公网IP
export BAOFENG_USER=root          # 按实际修改
export BAOFENG_SSH_KEY=~/.ssh/id_rsa
export BAOFENG_PORT=8765

cd baofeng-value-system
bash deploy/aliyun_deploy.sh
```

脚本会：同步代码 → 安装依赖 → 配置 systemd → 启动服务。

## 方式 B：Docker

```bash
# 本机构建并推到服务器后：
docker compose -f deploy/docker-compose.yml up -d
# 访问 http://公网IP:8765
```

## 方式 C：手工

```bash
scp -r baofeng-value-system root@IP:/opt/
ssh root@IP
cd /opt/baofeng-value-system
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp deploy/baofeng-value.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now baofeng-value
```

## 验证

```bash
curl http://公网IP:8765/api/health
curl 'http://公网IP:8765/api/valuation?offline=true' | head
```

浏览器打开：`http://公网IP:8765/`

## 注意

- 服务默认监听 `0.0.0.0:8765`，勿把未加固的实例裸奔在公网过久；生产建议 Nginx + HTTPS + 基本鉴权。
- 价差录入会写本地 `data/spread_latest.json`，注意磁盘与备份。
- 本服务仅研究用途，不构成投资建议。
