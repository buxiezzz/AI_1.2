Edited update_to_server.sh
Ran command: `chmod +x update_to_server.sh`

为了让您之后修改代码后能**一键更新**，我已经为您在项目的**本地根目录**创建了 **[update_to_server.sh](cci:7://file:///Users/long/Desktop/1230/AI_1.3/update_to_server.sh:0:0-0:0)** 脚本。

当您在本地修改了代码，或是更换了电脑/路径后，只需要按照以下步骤操作：

---

### 🟢 方式一：使用一键更新脚本（推荐）

1. **进入您的项目根目录**。
2. **运行更新脚本**：
   ```bash
   ./update_to_server.sh
   ```

该脚本会自动执行以下步骤：
- **本地端**：运行 `npm run build` 打包前端静态文件（跳过 TypeScript 检查加速）。
- **同步端**：使用 `scp` 自动将本地 `dist` 及 `backend` 源码覆盖同步到服务器 `/var/www/ai_price` 对应目录（会自动忽略本地 `.venv` 及缓存，绝对安全）。
- **服务端**：自动运行 `systemctl restart ai_price_backend` 重启后端，使修改生效。

---

### ⚠️ 换电脑或修改路径后的注意事项

如果您换了电脑，该脚本依然可用，但需要注意**两点本地配置**：

#### 1. 配置本地环境（新电脑）
- 新电脑必须安装有 **`Node.js`**。
- 如果是第一次在新电脑运行更新，脚本会自动发现没有 `node_modules` 并帮您运行 `npm install`。

#### 2. 配置 SSH 免密登录
由于更新脚本是免交互运行的（不提示输入密码），如果您换了新电脑，新电脑没有与服务器配对。
您需要先在**新电脑**的终端里运行一次以下命令：
```bash
# 生成本地密钥（如果本地已有则跳过）
[ ! -f ~/.ssh/id_rsa.pub ] && ssh-keygen -t rsa -N "" -f ~/.ssh/id_rsa

# 复制密钥到服务器（根据提示输入密码：Zmkhjjg@123）
ssh-copy-id root@10.20.108.182
```
配置好免密后，以后在新电脑上只需运行 [./update_to_server.sh](cci:7://file:///Users/long/Desktop/1230/AI_1.3/update_to_server.sh:0:0-0:0) 即可。

> [!NOTE]
> 脚本中使用的全部为 **相对路径**（即 `cd frontend`, `backend/*`），因此您无论将项目移动到 Mac 的哪个文件夹，只要在项目根目录下执行脚本，均可正常同步。





server {
    listen 8080;
    server_name _;

    root /var/www/ai_price/frontend;
    index index.html;

    # ==========================================
    # 🚀 1. 【新增】核心限制优化（解决上传大文件报错）
    # ==========================================
    client_max_body_size 100M;      # 允许单次上传最多 100M 的图纸（可按需调整）
    client_body_buffer_size 128k;   # 缓冲区大小（防止大文件读写临时文件速度过慢）

    # ==========================================
    # 🚀 2. 【新增】开启 Gzip 压缩（加快前端首屏加载）
    # ==========================================
    gzip on;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml image/svg+xml;
    gzip_min_length 1024;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # ==========================================
    # 🔄 3. 【优化】后端 API 转发
    # ==========================================
    # 建议加上末尾的斜杠 /api/，防止匹配到类似 /apis 的其他路径
    location /api/ {
        proxy_pass http://127.0.0.1:8000; # 保持不变，后端 FastAPI 地址
        proxy_set_header Host $http_host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;

        # 调高超时时间，防止 AI 算价耗时过长导致 Nginx 报 504 Timeout
        proxy_connect_timeout 60s;    # 【新增】连接后端的超时时间
        proxy_read_timeout 180s;      # 保持 3 分钟，数量多时甚至可以调整到 300s
        proxy_send_timeout 180s;
        
        # 缓冲优化（防止后端返回大 JSON 时 Nginx 卡顿）
        proxy_buffering on;
    }

    # ==========================================
    # 🎨 4. 【新增】静态资源强缓存（提升多次访问速度）
    # ==========================================
    location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
        expires 7d;
        add_header Cache-Control "public, no-transform";
    }
}


sudo nginx -t                # 检查语法是否通过
sudo systemctl reload nginx   # 平滑重载配置






支持本套 “AI智能核价平台” 稳健运行的，主要有以下【4 驾马车】（核心进程）：

为了让您能够更直观地理解它们各自的分工，我将它们分为 通信层、指令层、算力层和中转层：

🌐 1. 前端静态网关 (Nginx)
分工：“迎宾台” 🛎️
作用：负责在服务器最外层（如 80 或 8080 端口）监听来自您浏览器发起的访问。它主要将本地已经由 Vite 构建好的 HTML/JS/CSS 静态网页，极速安全地吐给用户浏览器。
🧠 2. 主 API 业务逻辑 (FastAPI / Uvicorn)
服务单元：

ai_price_backend.service
分工：“总指挥大脑” 🧠
作用：负责接收前端点击的算价、调阅历史、更改费率等一切操作。
亮点：由于引入了异步架构，它现在不参与耗时的算价大宗粗活，遇到图纸核账后，会打包单据一秒丢到缓存列队，从而保证系统在成百数千张图纸连发时，页面也绝对不卡死、不超时。
🏋️ 3. 后台异步算价师 (Celery Worker)
服务单元：

ai_price_celery.service
分工：“车间苦力算力师” 🏋️
作用：默默常驻在后台，盯着中转站里的核价单据。一旦接到单据，便会依照 系统开关（演示/线上），进行图面解析、外部 API 通讯或调用本地模型完成最终的费用二级分解，并将成品结果写进本地 SQLite。
⚡ 4. 内存高速通信站 (Redis)
服务单元：redis-server
分工：“高速快递分拣站” ⚡
作用：它存在于内存中，是 FastAPI 大脑 与 Celery 算力师 之间无声沟通的桥梁。FastAPI 塞任务进来，Celery 拔任务出去，给整条异步流水线提供毫秒级的并发支撑。
🏁 总结：
在服务器上，一旦以上 4 个单元（Nginx、Uvicorn、Celery、Redis） 全部打上绿色 Active 标签，整套平台就会像紧密的齿轮组一样，提供前后台极佳的核账与回推体验！