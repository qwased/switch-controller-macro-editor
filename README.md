# 🎮 Switch Controller Macro Editor (Nintendo Switch 可视化宏编辑器)

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PySide6](https://img.shields.io/badge/GUI-PySide6%20(Qt6)-green.svg)](https://pypi.org/project/PySide6/)
[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-red.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey.svg)]()

> 📌 **项目关联声明**：  
> 本项目是专为 Nintendo Switch 蓝牙自动化宏控制项目 **[Orangeeeeeeeeeeeeeeeeee/switch-controller-macro](https://github.com/Orangeeeeeeeeeeeeeeeeee/switch-controller-macro)** 深度打造的**现代化、独立运行桌面端可视化宏编辑器** (Standalone Visual Macro Editor)。  
> 彻底解决原生 WebUI 编辑宏体验不佳、操作繁琐、缺乏高精度时间轴对齐等痛点，提供媲美专业 DAW 音频工作站/视频剪辑软件的直观时间轴操作体验。

---

## ✨ 核心特性

### 1. 📑 多轨甘特图时间轴可视化 (Multi-Track Timeline)
- **分类清晰的专属轨道**：按键与摇杆按功能分为 `ABXY`、`肩键与扳机 (L/R/ZL/ZR)`、`十字方向键 (D-Pad)`、`左摇杆 (L3)`、`右摇杆 (R3)` 及 `系统键 (+/-/Home/截图)` 独立轨道呈现。
- **高自由度交互**：
  - **拖拽平移**：鼠标自由拖动按键块改变触发时间；
  - **边缘拉伸**：拖拽动作块左右两端边缘直接调整按键按住持续时间（Hold Duration）；
  - **框选多选**：空白处拖拽矩形框选或按住 `Ctrl` 点击多选，批量平移或克隆；
  - **双击快插**：双击时间轴空白轨道直接在该时间点插入对应动作。
- **短按键视觉胶囊保障**：针对 16ms~100ms 的超短按键，自动启用最小可视胶囊徽章模式，确保按键名 100% 居中清晰可见，底部辅以白色标尺指示真实物理时长。
- **即时详情浮窗 (Hover Tooltip)**：鼠标悬浮即时显示该动作块的 `开始时间`、`持续时长 (毫秒 & 帧数)`、`结束时间` 及 `备注`。

### 2. 🕹️ 2D 交互式摇杆罗盘 (Stick Compass Dial)
- **可视化极坐标圆盘**：直观拖拽把手设置摇杆水平与垂直推力（-1.0 ~ +1.0），实时显示偏转角度（0°~360°）与推力百分比（0%~100%）。
- **8 方向快速吸附**：内置 `↖ ↑ ↗ ← ● → ↙ ↓ ↘` 九宫格方向按钮，一键快速设定精准方向。
- **双摇杆支持**：支持左摇杆（移动）与右摇杆（视角）无缝切换。

### 3. 🎮 虚拟手柄交互与 60 FPS 动画联动
- **点击手柄即时插入**：在左侧高精矢量 Switch 手柄上点击任意按键，按键即时闪烁绿色光效，并在时间轴当前游标位置自动插入对应动作，游标智能后移。
- **真机/本地回放实时同步点亮**：宏回放或在 Switch 真机上试运行时，手柄按键根据执行进度实时动态点亮，摇杆按实际推力实时倾斜偏转，2D 罗盘把手同步跟踪旋转。

### 4. ⚡ 实用宏处理与生成工具箱 (Macro Toolbox)
- **⚡ 连点器生成器 (Turbo / Rapid Fire)**：一键批量生成指定按键、频率（如 10 次/秒）、持续时间的连点序列。
- **📐 60 FPS 帧网格精确吸附 (Quantize to 60 FPS)**：一键将所有事件对齐到 60 帧时间网格（16.67ms），杜绝毫秒级浮点抖动与丢帧。
- **⏩ 宏速率倍速缩放 (Scale Speed)**：支持按 0.25x ~ 4.0x 整体等比缩放整个宏文件的执行速度。
- **⏳ 时间整体平移 / 插入空隙 (Shift Time)**：在指定时间点后整体推迟或提前所有动作，便于插入新连招。
- **🔄 批量按键替换 (Batch Replace)**：一键将宏内的所有特定按键批量替换为目标按键（如将所有 `A` 替换为 `B`）。
- **🧹 摇杆录制降噪平滑 (Smooth Stick Noise)**：自动消除摇杆微抖动与零漂死区，合并连续微小步进，精简体积。
- **🔁 宏循环倍增生成器 (Loop Multiplier)**：将整个宏序列一键复制倍增 N 次并设置轮次间隔。

### 5. 📋 动作步骤表与原始 JSON 双向无损编辑
- **动作步骤表 (Step Table)**：以结构化表格清晰罗列序号、开始时间、类型、目标按键/方向、持续时长、结束时间与备注，支持双向选择与就地编辑。
- **原始 JSON 代码页 (Raw Code)**：支持语法高亮校验、一键格式化美化、单行紧凑化、一键复制剪贴板与即时反向编译。

### 6. 🚀 1-Click Switch 真机直连试运行 & 动态端口配置
- **WebSocket 原生直连**：内置轻量 WebSocket 客户端，直连本地或远程运行的 `web_ui.py` 服务。
- **动态端口可调**：点击工具栏 **【⚙️ 端口配置】** 或右侧状态指示灯，即可自由配置后端 IP（如 `127.0.0.1`、WSL 内网 IP `172.x.x.x`）和端口（默认 24756），自动持久化保存。
- **F5 一键试运行**：按下 **F5** 立即将宏发送到真机 Switch 上执行，时间轴游标与手柄动画同步 60 FPS 启动；按下 **Shift + F5** 可随时停止。

---

## 🚀 快速开始

### 方式一：独立运行 EXE 文件（最推荐，免 Python 环境）
1. 前往本仓库 [Releases 页面](../../releases) 下载最新版的 `SwitchMacroEditor.exe`；
2. 双击即可直接运行，无需在电脑上配置任何 Python 环境；
3. 支持将任何 `.json` 宏文件直接拖入窗口打开。

### 方式二：Python 源码运行

#### 1. 克隆本仓库
```bash
git clone https://github.com/qwased/switch-controller-macro-editor.git
cd switch-controller-macro-editor
```

#### 2. 安装依赖
```bash
pip install -r requirements.txt
```

#### 3. 启动宏编辑器
```bash
python main.py

# 或启动并直接打开指定的宏文件
python main.py samples/天妇罗风扇L.json
```

---

## ⌨️ 常用快捷键与操作技巧

| 快捷键 / 鼠标操作 | 功能说明 |
|---|---|
| **Space (空格键)** | 播放 / 暂停本地手柄模拟回放 |
| **Ctrl + 滚轮** | 以鼠标指针为中心平滑放大 / 缩小时间轴 |
| **Shift + 滚轮** | 横向快速滚动时间轴 |
| **拖拽动作块** | 平移改变按键触发时间（支持 60 帧自动吸附） |
| **拖拽左右边缘** | 拉伸调整按键按住持续时间 (Hold Duration) |
| **鼠标框选 / Ctrl + 点击** | 框选多选动作块，批量拖拽平移 |
| **Ctrl + D** | 快速克隆 / 复制选中的动作块 |
| **Ctrl + M** | 将选中的多个按键动作合并为一个组合键（如 A + ZR） |
| **Del / Backspace** | 删除选中的动作块 |
| **Ctrl + Z / Ctrl + Y** | 撤销 / 重做上一步操作 |
| **Ctrl + S** | 保存当前宏文件 |
| **F5** | 1-Click 将宏下发到 Switch 真机试运行并同步播放动画 |
| **Shift + F5** | 停止 Switch 真机运行并重置状态 |
| **文件拖拽** | 从文件管理器将任何 `.json` 宏文件拖入窗口即可直接打开 |

---

## 📂 宏文件数据协议 (与 switch-controller-macro 100% 兼容)

宏文件为标准的 JSON 数组格式，内部包含按毫秒时间戳 `t` 严格升序排列的事件流对象：

### 1. 按键事件 (Button Event)
```json
[
  {"t": 721, "ev": {"type": "button", "name": "a", "pressed": true}},
  {"t": 856, "ev": {"type": "button", "name": "a", "pressed": false}}
]
```
- `name`: 支持 `a`, `b`, `x`, `y`, `l`, `r`, `zl`, `zr`, `up`, `down`, `left`, `right`, `plus`, `minus`, `home`, `capture`, `l_stick`, `r_stick`。
- `pressed`: `true` 表示按下，`false` 表示松开。

### 2. 摇杆事件 (Stick Event)
```json
[
  {"t": 1020, "ev": {"type": "stick", "stick": "left", "h": 0.0, "v": 1.0}},
  {"t": 1520, "ev": {"type": "stick", "stick": "left", "h": 0.0, "v": 0.0}}
]
```
- `stick`: `left`（左摇杆/移动）或 `right`（右摇杆/视角）。
- `h`: 水平推力，范围 `-1.0`（最左）~ `+1.0`（最右），`0.0` 为回中。
- `v`: 垂直推力，范围 `-1.0`（最下）~ `+1.0`（最上），`0.0` 为回中。

---

## 🛠️ 自行打包独立 EXE

如果你修改了源码并希望重新打包单文件 EXE：

```bash
# 运行内置打包批处理
build_exe.bat

# 或通过命令行调用 PyInstaller
pyinstaller --noconsole --onefile --clean --name "SwitchMacroEditor" --add-data "samples;samples" main.py
```
打包生成的可执行文件将位于 `dist/SwitchMacroEditor.exe`。

---

## 🏗️ 模块架构

```
switch-controller-macro-editor/
├── main.py                     # 主窗口控制器、菜单/工具栏、60FPS播放引擎与真机联动
├── 启动宏编辑器.bat             # Windows 便捷启动脚本
├── build_exe.bat               # 独立 EXE 一键打包脚本
├── requirements.txt            # 项目依赖列表
├── LICENSE                     # MITNC-1.0 许可证
├── README.md                   # 完整说明文档
├── samples/                    # 经典宏文件样例库
│   ├── 天妇罗风扇L.json
│   ├── 天妇罗巢穴宏1.json
│   └── 杏仁巢穴宏.json
└── macro_editor/               # 核心功能模块包
    ├── config.py               # 按键定义、轨道色彩、默认帧率与端口配置
    ├── model.py                # 宏核心数据模型、双向事件流转换、撤销栈与算法
    ├── timeline_view.py        # 高性能多轨甘特图时间轴画布与水平滚动容器
    ├── controller_view.py      # 矢量 Switch 手柄模拟器与 2D 摇杆方向罗盘
    ├── step_table_view.py      # 动作步骤表格编辑器
    ├── json_view.py            # 原始 JSON 代码高亮与格式化编辑器
    ├── dialogs.py              # 连点器、倍速缩放、时间平移、端口设置等弹窗
    ├── switch_link.py          # WebSocket 客户端通信模块
    └── styles.py               # Obsidian 深色主题 QSS 样式表
```

---

## 📄 开源许可证

本项目基于 [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE) 协议开源。欢迎提交 Issue 或 Pull Request！
