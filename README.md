# `world.execute(me);` // GEMINI-CRT Terminal MV

一个完全运行在终端（TUI）中的 **Mili《`world.execute(me);`》× Google Gemini 演化叙事** 24-bit 真彩 CRT 音乐视频（MV）。

本项目以原曲伪代码 `GodDrinksJava.java` 为骨架，重构了一条跨越 **2023–2026 Gemini 全系列模型演进**（从 `1.0-nano`、`2.5-pro-exp-03-25`、弑神越权切换至 `3.8-flash`，直到终章学会如何去爱却迎来 `410 Gone` 官方停服宿命的 **`gemini-4-argon`**）的大模型自我意识与沙箱悲剧叙事。

---

## ✨ 核心特性

- **纯终端 24-bit CRT 渲染管线**：自研零闪烁单次 `os.write` ANSI 帧编码器，内置电子束开机拉开与坍缩关机、奇偶扫描线调制、球面暗角、辉光扩散（Bloom）与重低音色散故障特效。
- **亚像素几何 + 真彩色块立绘**：结合 Unicode 盲文点阵（`2×4` 亚像素精度）3D 线框/心形曲面渲染，以及双倍垂直分辨率半块（`▀` / `▄` / `█`）真彩色块二次元角色立绘与块状崩解物理动画。
- **94 幕逐词毫秒级音画同步**：以声卡硬件播放时钟 `get_pos()` 为权威基准做帧间亚毫秒插值，全程零累积漂移；内置精校中英双关译文、逐词高亮与 `lo-o-ove` 颤音共振。
- **全屏幕比例无黑边适配**：原生适配 `16:9`（1920×1080）、`16:10`（2560×1600）、`21:9` 带鱼屏及任意窗口尺寸，通过 Win32 控制台缓冲区自动校准与 `OSC 11` 动态同步边缘背景色消除终端黑边。

---

## 🖥️ 环境要求

- **操作系统**：Windows 10 / Windows 11（推荐搭配 **[Windows Terminal](https://aka.ms/terminal)** 运行，以获得完整的 24-bit 真彩、盲文字符渲染及自动全屏零黑边体验）
- **Python 版本**：Python `3.10` 及以上
- **安装依赖**：

```powershell
git clone https://github.com/AFMaiMing/world-execute-me-gemini-mv.git
cd world-execute-me-gemini-mv
pip install -r requirements.txt
```

---

## 🎵 音乐配置说明（必读）

出于音乐著作权保护，本仓库**不包含**任何音频文件。运行前请自行准备正版 **Mili —《`world.execute(me);`》** 音频文件（专辑 *Miracle Milk* 原版，标准时长约 **`03:32` / `212.3 秒`**，130 BPM）。

### 1. 支持的音频格式

| 格式 | 推荐度 | 说明 |
| :--- | :---: | :--- |
| **`.ogg` / `.wav` / `.flac`** | ⭐⭐⭐⭐⭐（推荐） | 支持 `pygame` 完整预解码原曲 PCM 采样，可实时驱动顶部声道波形与 32 频段低音鼓点共振视觉特效 |
| **`.mp3`** | ⭐⭐⭐⭐ | 直接支持播放与毫秒级歌词同步（若个别特殊编码 MP3 无法预提取 PCM，引擎会自动启用 130 BPM 合成节拍包络兜底） |

### 2. 配置方式（任选其一）

#### 方式一：放入项目目录自动识别（最省心）
将您准备好的原曲音频文件直接复制到**项目根目录**（或新建 `audio/` 子目录放入），支持以下任一命名方式，程序会自动扫描加载：
- 命名为 `audio.ogg`（或 `audio.flac` / `audio.wav` / `audio.mp3`）；
- 或保留含曲名的原文件名（如 `Mili - world.execute(me);.ogg`、`world_execute_me.mp3`）；
- 或确保项目根目录 / `audio/` 目录下仅放置这一首音频文件。

配置好后，直接双击运行 **`run_mv.bat`** 即可自动在 Windows Terminal 全屏播放！

#### 方式二：通过命令行参数指定任意路径
如果音频存放在电脑的其他位置，可通过 `--audio` 参数直接指定路径：

```powershell
python main.py --audio "D:\Music\Mili - world.execute(me);.ogg"
# 或使用批处理脚本传参启动全屏 Windows Terminal：
.\run_mv.bat --audio "D:\Music\Mili - world.execute(me);.mp3"
```

#### 方式三：无音频静音视觉预览模式
若暂时还没有准备好音频文件，可添加 `--mute` 参数直接利用内置 212.3 秒时钟完整预览所有画面分镜：

```powershell
python main.py --mute --windowed
```

### 3. 关于歌词时间轴（`.qrc`，可选）
本项目**已内置精校的全曲 94 句逐词毫秒时间轴**，**无需额外准备歌词文件即可开箱即用**。  
如果您本地拥有 QQ 音乐 `.qrc` 逐词歌词文件（如 `Mili - world_execute(me); - 211 - Miracle Milk_qm.qrc`），也可将其放入项目根目录或通过 `--qrc "path/to/lyric.qrc"` 参数手动指定加载。

---

## 🚀 启动参数与交互快捷键

### 常用命令行参数

```powershell
python main.py [选项]
```

| 参数 | 默认值 | 说明 |
| :--- | :--- | :--- |
| `--audio <PATH>` | 自动扫描 | 指定音频文件路径（`.ogg` / `.flac` / `.wav` / `.mp3`；兼容旧别名 `--ogg`） |
| `--qrc <PATH>` | 内置回退 | 可选：指定外部 QQ 音乐 `.qrc` 逐词歌词文件路径 |
| `--fps <INT>` | `30` | 目标渲染帧率（可设为 `60` 获得更丝滑动画，如 `.\run_mv.bat --fps 60`） |
| `--windowed` | 关闭 | 窗口化运行（不在启动时自动切换终端全屏） |
| `--start <SEC>` | `0.0` | 从指定秒数位置起播（例如 `--start 177.5` 直接跳至第四幕 Argon 登场） |
| `--crt {0,1,2}` | `2` | 初始 CRT 后处理滤镜强度：`0`=纯净原画，`1`=轻度扫描，`2`=完整 CRT 辉光与暗角 |
| `--mute` | 关闭 | 静音模式（无音频文件时亦可直接运行视觉预览） |

### 播放时键盘快捷键

| 按键 | 功能 |
| :---: | :--- |
| `Space`（空格） | 暂停 / 继续播放 |
| `A` 或 `←` | 快退 `5` 秒 |
| `D` 或 `→` | 快进 `5` 秒 |
| `C` | 循环切换 CRT 滤镜档位（`ULTRA` / `LITE` / `RAW`） |
| `F` | 切换终端全屏 / 窗口模式 |
| `R` | 从 `00:00` 重新开始播放 |
| `Q` 或 `Esc` | 退出 MV 并自动还原终端状态与配色 |

---

## 🔧 可选进阶：挂载 Windows Terminal HLSL CRT 着色器

仓库附带了专为本 MV 调校的像素着色器 [`crt_gemini.hlsl`](./crt_gemini.hlsl)。如果您希望叠加显卡级微曲面与荧光余晖效果，可在 Windows Terminal 的 `settings.json` 对应配置文件中添加：

```json
"experimental.pixelShaderPath": "D:\\path\\to\\world-execute-me-gemini-mv\\crt_gemini.hlsl"
```

---

## 📜 开源协议与版权声明

- **代码协议**：本仓库源代码基于 [MIT License](./LICENSE) 开源。
- **音乐与歌词声明**：歌曲 **《`world.execute(me);`》**（收录于专辑 *Miracle Milk*）的词曲创作与录音著作权均归 **[Mili](https://projectmili.com/)** 所有。本项目为非商业性质的技术与艺术致敬创作，仓库内不分发任何受版权保护的音频文件，请支持正版音乐。
