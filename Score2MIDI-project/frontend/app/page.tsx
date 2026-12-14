"use client";

import { useState } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Result = { job_id: string; midi_url?: string; musicxml_url?: string; warnings?: string[] };

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [progress, setProgress] = useState("");

  async function convert() {
    if (!file) return;
    setBusy(true); setError(""); setResult(null);
    setProgress("正在上传 PDF…");
    try {
      const body = new FormData();
      body.append("file", file);
      setProgress("正在识别乐谱。复杂谱面可能需要几分钟，请不要关闭页面…");
      const response = await fetch(`${API}/convert`, { method: "POST", body });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "转换失败，请检查 PDF 或稍后重试。");
      setResult(data);
      setProgress("识别完成。请下载并检查结果，复杂谱面可能需要人工校对。");
    } catch (e) {
      setError(e instanceof Error ? e.message : "发生未知错误");
      setProgress("");
    } finally { setBusy(false); }
  }

  return (
    <main className="shell">
      <header className="hero">
        <div className="brand"><span className="brandIcon">♫</span> Score2MIDI <span className="tag">测试版</span></div>
        <h1>让乐谱变成<br/><em>可编辑的音乐文件</em></h1>
        <p>上传 PDF 乐谱，识别后导出 MIDI 和 MusicXML。</p>
      </header>

      <section className="panel">
        <label className="upload" htmlFor="pdf">
          <span className="uploadIcon">⇧</span>
          <strong>{file ? file.name : "选择 PDF 乐谱"}</strong>
          <small>{file ? `${(file.size / 1024 / 1024).toFixed(1)} MB · 点击可更换` : "支持电子版 PDF 与清晰扫描件"}</small>
          <input id="pdf" type="file" accept="application/pdf,.pdf" onChange={e => { setFile(e.target.files?.[0] || null); setResult(null); setError(""); }} />
        </label>

        <div className="notes">
          <div><span>识别引擎</span><b>Audiveris OMR</b></div>
          <div><span>输出格式</span><b>MIDI / MusicXML</b></div>
          <div><span>文件限制</span><b>20 MB / 30 页</b></div>
        </div>

        <button className="primary" disabled={!file || busy} onClick={convert}>
          {busy ? "正在识别…" : "开始转换"}
        </button>
        {progress && <p className="status">{progress}</p>}
        {error && <p className="error">{error}</p>}
        {result && (
          <div className="result">
            <h2>转换任务完成</h2>
            <p>请下载后检查音符、节奏、声部和小节线。自动识别不保证完全准确。</p>
            <a href={`${API}${result.midi_url}`} className="download">下载 MIDI 文件</a>
            <a href={`${API}${result.musicxml_url}`} className="secondary">下载 MusicXML</a>
            {result.warnings?.map((w, i) => <small key={i}>{w}</small>)}
          </div>
        )}
      </section>

      <section className="tips">
        <h2>提高识别准确率</h2>
        <ul>
          <li>优先使用清晰、正向、无阴影的 PDF。</li>
          <li>扫描件建议 300 DPI 左右，避免页面倾斜和裁切。</li>
          <li>多声部、钢琴大谱表和复杂装饰音可能需要人工校对。</li>
        </ul>
      </section>
      <footer>Score2MIDI · 识别结果仅供辅助，重要演出/出版请核对原谱。</footer>
    </main>
  );
}
