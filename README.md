# 电子衣柜 (Virtual Closet)

基于大模型视觉能力驱动的个人智能衣柜系统。

该项目包含微信小程序前端与基于 Python FastAPI 构建的后端服务，通过集成开源多模态大模型 (Llava) 实现衣物属性的自动提取与结构化入库，并提供了基础的虚拟试衣间 (VTON) 的 Mock 数据流转。

## 🎯 核心功能

1. **AI 智能识别入库**：上传衣服图片，系统自动调用本地 Llava 大模型，提取衣服的颜色、款式、材质等标签（中文），并自动分类。
2. **可视衣柜总览**：通过瀑布流界面展示衣柜中的所有衣物，并支持按分类（上衣、下装、裙装、外套）快速筛选。
3. **底图库管理**：集中管理用户的全身照，支持长按删除与便捷设置默认试穿底图。
4. **便捷跨页点选测试**：打通了微信小程序的全局状态闭环。在衣柜和底图库选定目标后，一键自动飞回试衣间合成。
5. **虚拟试衣 (规划中)**：前后端数据交互流已跑通，当前为 Mock API（延时后返回原图），未来可直接替换对接通义千问等生图 API。

## 🛠 技术栈介绍

### 服务端 (Backend)
- **语言**：Python 3.10+
- **框架**：FastAPI (原生支持异步，适合对接 AI 且性能优越)
- **数据库**：SQLite (通过 SQLAlchemy ORM 映射)
- **AI 引擎**：Ollama + `llava` 多模态开源大模型
- **目录结构**：位于 `backend/` 目录下，按路由分离。包含 `users`, `photos`, `clothes`, `tryon` 等 RESTful 接口。

### 客户端 (Frontend)
- **平台**：微信小程序原生开发 (无繁重的编译框架，KISS 原则)
- **UI 设计**：简洁的现代化布局，定制的 TabBar 与交互动效。
- **目录结构**：位于 `frontend/` 目录下。核心页面包含衣柜(`index`)、入库(`upload`)、试衣间(`tryon`)、我的(`profile`)。

## 🚀 快速启动指南

### 1. 运行 AI 底层环境
该项目重度依赖本地大模型的视觉解析能力：
1. 下载并安装 [Ollama](https://ollama.com/)
2. 在终端运行以下命令拉取并启动模型：
```bash
ollama run llava
```
*注意：保持该终端窗口开启，模型挂载在默认的 11434 端口。*

### 2. 启动 FastAPI 后端服务
1. 进入后端目录：`cd backend`
2. 激活虚拟环境 (推荐)：`.\venv\Scripts\activate` (Windows)
3. 安装依赖（如果您还没安装）：`pip install fastapi uvicorn sqlalchemy python-multipart pydantic-settings httpx`
4. 启动服务 (带热更新)：
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
成功启动后，服务将在 `http://127.0.0.1:8000` 监听。上传的图片将自动存放在 `backend/uploads/` 中。

### 3. 运行微信小程序
1. 打开 **微信开发者工具**。
2. 导入本项目下的 `frontend` 文件夹。
3. 如果未开通 AppID，可使用“测试号”运行。
4. 编译后即可在模拟器中体验。

> **提示**：目前小程序的请求地址 `baseUrl` 写死在 `app.js` 的 `globalData` 为本机地址 (`http://127.0.0.1:8000`)，如需真机局域网调试，请在开发者工具中设置不校验合法域名，并将 `baseUrl` 改为您的电脑内网 IP。

## 📝 开发与贡献
本项目秉持 KISS（Keep It Simple, Stupid）的开发原则。
欢迎基于现有骨架接入具有 Diffusion 扩散能力的真实 VTON 服务。
