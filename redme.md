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