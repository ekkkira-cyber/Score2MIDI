# Score2MIDI

一个面向手机浏览器的 PDF 乐谱转 MIDI / MusicXML 项目原型。

## 架构
- `frontend/`：Next.js 前端，可部署到 Vercel。
- `backend/`：FastAPI + Audiveris 容器，负责 PDF -> MusicXML。
- MIDI：后端使用 music21 读取 MusicXML 并写出 MIDI。

## 重要说明
这是可部署的项目起点，不是已经验证准确率的生产成品。OMR 对扫描质量、谱面复杂度、连线、装饰音、多声部等敏感，正式公开前必须用真实乐谱测试。
当前后端按 Audiveris 官方 Linux 安装包路径调用 `/opt/audiveris/bin/Audiveris`，使用官方文档中的 `-batch -export -output` 参数；仍需在真实容器构建和样本文件上验证。
公开网站必须加上身份验证、文件大小/页数限制、速率限制和任务队列，避免被滥用。本原型设置了基础限制，但不适合直接无保护地开放给所有人。
不要把任何密钥提交到 GitHub。

## 本地运行（推荐先在电脑上验证）
### 后端
```bash
cd backend
docker build -t score2midi-backend .
docker run --rm -p 8000:8000 score2midi-backend
```
健康检查：`http://localhost:8000/health`

### 前端
```bash
cd frontend
npm install
cp .env.example .env.local
# 将 NEXT_PUBLIC_API_URL 设置为后端地址，例如 http://localhost:8000
npm run dev
```

## 部署
1. 将整个项目上传到 GitHub。
2. 前端在 Vercel 导入仓库，Root Directory 选择 `frontend`。
3. 后端在支持 Docker 的容器平台部署 `backend/Dockerfile`，Root Directory 选择 `backend`。
4. 在 Vercel 设置 `NEXT_PUBLIC_API_URL` 为后端 HTTPS 地址。
5. 重新部署前端。

免费托管平台通常有休眠、CPU、内存、运行时长或出站流量限制；OMR 是 CPU/内存密集任务，免费额度不保证稳定。建议先部署测试，不要承诺永久免费。

## API
- `GET /health`
- `POST /convert`：multipart/form-data，字段 `file`，返回 MIDI 和 MusicXML 下载地址。
- `GET /download/{job_id}/{filename}`

## 后续必须完成
- 通过真实 Audiveris 版本确认 CLI 命令和导出文件位置。
- 配置 MuseScore CLI 并确认 MusicXML -> MIDI 转换。
- 加入用户认证、任务队列、对象存储、自动清理和配额。
- 处理 PDF 密码、异常页面、旋转/裁切、复杂谱面。
