# 使用说明（USEAGE）

本仓库是一个面向游戏开发的 **云原生开发空间模板**，基于 [CNB（cnb.cool）](https://cnb.cool) 的云原生开发能力。Fork 之后无需在本地安装任何环境，直接在浏览器中打开云原生开发空间即可开始开发。

---

## 一、快速开始

1. **Fork 本仓库** 到你自己的账号 / 组织下。
2. 在你 Fork 后的仓库页面，点击 **「云原生开发」**，打开云原生开发空间（Cloud Native Dev Workspace）。
3. 平台会根据仓库根目录的 [`.cnb.yml`](./.cnb.yml) 自动拉起一个预装好全部工具链的 VSCode 在线环境，**开箱即用，无需任何额外配置**。
4. 环境启动完成后，直接在内置终端 / 编辑器里编码、运行、调试即可。

> 提示：环境配置由 `.cnb.yml` 描述，使用带 **GPU（NVIDIA L40）** 的运行器和定制镜像
> `docker.cnb.cool/hackathon/vibegame-dev-env:latest`，并默认启用 `vscode` 与 `docker` 服务。

---

## 二、开发环境内置的工具

云原生开发空间镜像中已经预装并配置好以下工具链，打开即用：

| 能力 | 组件 | 版本 | 说明 |
| --- | --- | --- | --- |
| 后端 / 工具语言 | **Golang** | go1.24.5 (linux/amd64) | 命令 `go`，`GOPATH` 已配置 |
| 脚本 / AI 语言 | **Python** | 3.13.5 | 命令 `python` / `python3`、`pip` 可用 |
| 前端 / 全栈 | **Node.js** | v20.19.2（npm 9.2.0） | 命令 `node` / `npm` |
| 游戏引擎 | **Godot** | 4.6.3.stable.official | 命令 `godot`（位于 `/usr/local/bin/godot`），支持无头模式导出 |
| GPU 算力 | **NVIDIA L40** | 显存约 46 GB，驱动 580.95.05 | 可用于模型推理 / 训练 / 渲染加速，`nvidia-smi` 可查看 |
| 大模型能力 | **LLM API** | —— | 平台提供的大语言模型 API，用于 AI 游戏内容 / 智能体等场景 |

### 常用自检命令

进入终端后，可用以下命令确认各工具是否就绪：

```bash
go version          # Golang
python --version    # Python
node --version      # Node.js
godot --version     # Godot 引擎
nvidia-smi          # GPU 状态与显存
```

---

## 三、各能力简介

### Golang
适合编写游戏服务端、工具脚本、命令行程序等。

### Python
适合编写 AI 推理脚本、数据处理、与 LLM API 交互的胶水代码等。

### Node.js
适合前端页面、Web 服务、构建工具链等。

### Godot
开源跨平台游戏引擎，支持 2D / 3D 游戏开发。
环境内为命令行版本，可在云端进行编辑、构建与无头（headless）导出，例如：

```bash
godot --headless --export-release "<预设名>" <输出路径>
```

### GPU（NVIDIA L40）
提供约 46 GB 显存的图形 / 计算加速能力，可用于本地模型推理、训练或图形渲染加速。

### LLM API
环境对接了大语言模型 API，可用于游戏内 AI 对话、内容生成、智能体（Agent）等玩法。
具体的接入地址、密钥与调用方式以平台 / 活动方下发的配置为准（通常通过环境变量注入，请勿将密钥写入代码仓库）。

---

## 四、注意事项

- 所有密钥、Token 等敏感信息请通过 **环境变量** 注入，**切勿硬编码或提交到仓库**。
- 云原生开发空间为临时环境，重要产物请及时提交到 Git 仓库或导出保存。
- 如需调整环境（镜像、GPU 规格、服务等），修改根目录的 [`.cnb.yml`](./.cnb.yml) 后重新打开开发空间即可生效。
