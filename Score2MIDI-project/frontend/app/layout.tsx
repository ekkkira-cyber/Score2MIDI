import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Score2MIDI - PDF 乐谱转 MIDI",
  description: "在线将 PDF 乐谱识别并转换为 MIDI 与 MusicXML",
  viewport: "width=device-width, initial-scale=1, maximum-scale=1",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="zh-CN"><body>{children}</body></html>;
}
