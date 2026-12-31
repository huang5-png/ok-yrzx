<p align="center">
  <img src="icons/icon_512.png" alt="ok-yrzx 应用图标" width="160">
</p>

<h1 align="center">ok-yrzx · 《异人之下》日常助手</h1>

<p align="center">
  基于 <a href="https://github.com/ok-oldking/ok-script">ok-script</a> 的《异人之下》PC 端日常自动化工具<br>
  纯视觉 OCR 识别 + 真实键鼠操作 · 不读内存、不改游戏文件 · 适配 16:9 多分辨率（1280×720 起）
</p>

<p align="center">
  <a href="https://github.com/huang5-png/ok-yrzx/releases"><img src="https://img.shields.io/github/v/release/huang5-png/ok-yrzx?include_prereleases&label=Release&color=blue" alt="Latest Release"></a>
  <a href="https://github.com/huang5-png/ok-yrzx/releases"><img src="https://img.shields.io/github/downloads/huang5-png/ok-yrzx/total?label=Downloads&color=brightgreen" alt="Total Downloads"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/huang5-png/ok-yrzx?label=License" alt="License"></a>
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D6" alt="Windows x64">
  <a href="https://qm.qq.com/q/9zqdEERReM"><img src="https://img.shields.io/badge/QQ%E4%BA%A4%E6%B5%81%E7%BE%A4-1140866837-12B7F5" alt="QQ 交流群"></a>
</p>

<p align="center">
  <a href="#功能一览">功能一览</a> ·
  <a href="#下载与安装">下载与安装</a> ·
  <a href="#快速上手">快速上手</a> ·
  <a href="#副本与角色管理">副本与角色管理</a> ·
  <a href="#热键与注意事项">热键与注意事项</a> ·
  <a href="#常见问题">常见问题</a> ·
  <a href="#社区交流与反馈">社区反馈</a> ·
  <a href="#开发者文档">开发者文档</a>
</p>

> [!TIP]
> **新手首选**：完整图文操作流程请看 **[用户使用指南](docs/用户使用指南.md)**，更新历史请看 **[CHANGELOG](CHANGELOG.md)**。

> [!WARNING]
> **免责声明（使用前必读 [DISCLAIMER.md](DISCLAIMER.md)）**：本项目是非官方、独立的第三方开源研究项目，与《异人之下》开发商/运营方及 ok-script 官方均无关联。游戏自动化可能违反用户协议并存在账号风险，是否使用由你自行判断并承担全部风险；反馈日志/截图前请务必隐藏账号与隐私信息。

---

## 功能一览

| 模块 | 支持内容 | 说明 |
|---|---|---|
| **一键日常流水线** | 进入游戏 → 领取邮件 → 副本自动战斗 → 活动签到 → 日常任务领奖 → 赛季通行证 | 自动跳过已领/无可领项，单步异常不中断并输出汇总；用户停止时立即中止 |
| **三大副本 29 关卡** | **修身之路**（基础材料 4 + 突破/技能 15）<br>**研武之路**（五行研武 5）<br>**觅宝之路**（五路觅宝 5） | 三级联动下拉选择目标；自动选最高未锁难度；支持「自动最高可用」或「仅 x1」倍率；胜利后自动「再次挑战」刷到次数上限或行动力耗尽 |
| **智能大厅与编队** | 大厅「切磋」自动切「冒险」· 满编快路径 · 多排快捷编队 | 绝不误入 PvP；内置 **10 名角色头像 + 2 套常见替换立绘**，支持多排 8 列网格识别与 GUI「角色管理」自定义录入 |
| **日常与通行证领奖** | 邮件一键领取 · 上新签到 · 日常活跃度 100 · 赛季特辑一键领取 | 兼容无文字橙色活跃度领取按钮，自动逐张关闭「恭喜获得…点击继续」弹窗 |
| **16:9 多分辨率** | 1280×720 / 1366×768 / 1600×900 / 1920×1080 / 2560×1440 / 3840×2160 | 坐标锚点缩放 + 模板自动重采样（当前实机基线为 2560×1440 全屏） |
| **应用内更新** | 内置 PyAppify 更新器（Mirror酱高速源优先，GitHub 免费回退） | 无需手动装 Python / Git / `.venv`，开箱即用 |

---

## 下载与安装

前往 **[GitHub Releases](https://github.com/huang5-png/ok-yrzx/releases)** 下载最新版 **`v0.8.7`** 官方安装版（内置 Python 3.12、ok-script 3.0.29、OCR 模型与全部依赖）：

| 文件名 | 适用人群 | 说明 |
|---|---|---|
| `ok-yrzx-win32-Standard-setup-0.8.7-http-update.exe` | **普通用户（推荐）** | 标准安装版，支持应用内 Mirror酱 / GitHub 一键更新 |
| `ok-yrzx-win32-Standard-setup-0.8.7.exe` | 离线安装用户 | 离线完整安装包，无需安装时联网拉取依赖 |
| `ok-yrzx-win32-Standard-full-v0.8.7.zip` | 便携版用户 | **完整解压整个目录**后运行 `ok-yrzx.cmd` 或 `ok-yrzx.exe` |
| `ok-yrzx-win32-Standard-update.json` | — | PyAppify 更新清单，**不是可执行程序** |

> [!IMPORTANT]
> 请从 **Releases** 下载安装包，**不要**点击仓库首页绿色 `Code → Download ZIP` 后直接双击源码目录里的 `ok-yrzx.exe`（源码里的 `ok-yrzx.exe` 是约 150KB 的薄启动器，没有 `.venv` 必然提示找不到运行环境）。

### 🚀 Mirror酱高速下载（可选）

如果 GitHub 下载较慢或连接不稳定，可使用第三方加速服务 **[Mirror酱](https://mirrorchyan.com/zh/projects?rid=ok-yrzx)**：

- **已有 Mirror酱 CDK**：打开软件左侧 **「关于」页 → 更新源（MirrorChyan）** 粘贴 CDK 保存即可应用内高速更新，也可直接前往 **[Mirror酱 ok-yrzx 项目页](https://mirrorchyan.com/zh/projects?rid=ok-yrzx)** 下载。
- **不填 CDK 同样免费可用**：默认更新源为 Mirror酱优先、GitHub 回退，GitHub Releases 始终免费提供全部下载。CDK 仅保存在本机配置，请勿外传或截图。

---

## 快速上手

1. **准备游戏环境**：Windows 10/11 64 位，通过 WeGame 启动并登录《异人之下》进入游戏大厅；保持 16:9 分辨率（≥1280×720，简体中文界面），窗口不要最小化。
2. **管理员权限启动**：运行安装好的 `ok-yrzx`，弹出 UAC 时点击「是」（WGC 抓帧与前台真实键鼠需要管理员权限）。确认顶部已连接 **异人之下** 游戏窗口。
3. **配置并开始运行**：
   - 在左侧选择 **「修身/研武/觅宝之路（自动战斗）」**，设置主战角色、援助角色、目标副本与倍率策略；
   - 点击 **「异人之下日常（一键）」** 或单个任务的「运行任务」开始执行。运行期间请勿同时操作键鼠。

---

## 副本与角色管理

### 任务设置速查（修身 / 研武 / 觅宝之路）

| 设置项 | 默认值 | 说明 |
|---|---|---|
| **主战角色** | 冯宝宝 | 下拉包含官方已上线 19 名异人、后续预告角色（王也（入世）、诸葛萌、陆玲珑、陆瑾）及已录入的自定义角色 |
| **援助角色1 / 援助角色2** | 如花（双头蛇）/ 张楚岚 | 两个独立下拉，选 `无` 表示不设置，天然限制最多 2 名援助；与主战或另一援助重复时自动忽略 |
| **挑战道路 → 大类 → 具体关卡** | 修身之路 → 基础材料 → 异人经验 | 三级联动下拉，覆盖全部 29 个 PvE 副本；每次运行刷当前选中的一个副本 |
| **最大挑战次数** | `0` | `0` = 不限制，自动刷到行动力耗尽；`1–200` = 本次最多胜利场数（仅限场数，不改变倍率） |
| **奖励倍数策略** | `自动最高可用` | `自动最高可用` = 点游戏最大按钮取最高可负担倍率；`仅 x1` = 始终只打 1 倍（残留高倍率会自动降回 x1） |

### 角色管理（自定义头像录入）

现已**内置 10 名常用角色头像**（`冯宝宝`、`如花（双头蛇）`、`张楚岚`、`诸葛青`、`张楚岚（绛宫雷）`、`夏禾`、`柳妍妍`、`张灵玉`、`如花（火器）`、`薛幡`）及 `冯宝宝` 默认背带裤、`诸葛青` 黑衣两套常见替换立绘。

如果你配置了**未内置的角色**或给角色**更换了其他皮肤立绘**，按 3 步录入即可参与快捷编队识别：

1. 在游戏内打开冒险副本 → 阵容编辑 → 快捷编队，停留在 **`选择异人`** 界面（支持多排、每排 6～8 个角色头像）；
2. 保持游戏窗口未最小化，切回软件左侧 **`角色管理`** 页，点击 **【识别屏幕头像】**；
3. 为识别出的头像选择或输入角色名，点击 **【保存已命名头像】**（自动去重并保存在可写的 `configs/characters/`，重启后长期保留）。

> 若角色超过三排，滚动名单后再次识别保存即可逐步补齐；未录入模板的角色在编队前会主动提示，不会先清空你原本的阵容。

---

## 热键与注意事项

| 热键 | 作用 |
|---|---|
| **`F9`** | ok-script GUI 全局开始/停止热键（可在 GUI 设置中修改或关闭） |
| **`F11`** | **暂停 / 继续**当前任务（战斗中按 F11 会立即松开左键，恢复后继续普攻；暂停时间不计入超时） |
| **`F12`** | **停止本次任务并尝试回大厅**（松开键鼠，**保持 GUI 打开**，可改设置后再次启动） |

### 运行前提与已知边界

- **前台真实键鼠（非纯后台）**：抓帧优先 `WGC`（自动回退 BitBlt），输入使用 `Pynput`（实测 `PostMessage` 在本游戏无法按坐标后台点击，`ForegroundPostMessage` 存在锁死键鼠风险，二者已移除）。运行时会占用鼠标键盘，需要操作电脑请先按 `F11` 暂停或 `F12` 停止。
- **游戏须由 WeGame 启动**：直接运行 `YiRenZhiXia.exe` 会触发 Rail 环境检查退出；请先通过 WeGame 登录进入游戏大厅。
- **PvP 与活动边界**：专注 PvE 日常与副本自动战斗，不做切磋/天下会武等公平竞技；活动页当前仅支持「上新签到」。
- **实机基线说明**：离线回归覆盖 720p～4K 六档 16:9 分辨率，实机基线为 Windows 11 2560×1440 全屏；其他分辨率与无边框窗口欢迎附日志反馈。

---

## 常见问题

<details open>
<summary><b>双击 <code>ok-yrzx.exe</code> 提示「找不到运行环境或脚本」？</b></summary>

说明你下载的是 GitHub 源码压缩包（`ok-yrzx-main`），里面的 `ok-yrzx.exe` 只是依赖 `.venv` 的薄启动器。普通用户请直接前往 **[GitHub Releases](https://github.com/huang5-png/ok-yrzx/releases)** 下载 `ok-yrzx-win32-Standard-setup-0.8.7-http-update.exe` 安装包，或将 `full-v0.8.7.zip` **完整解压**后运行。

</details>

<details>
<summary><b>鼠标能移到按钮上并出现悬停高亮，但点击完全无反应（键盘 ESC 正常）？</b></summary>

已知一例特殊硬件环境问题：**外接光纤转 Type-C 转接/延长设备**（或部分 USB 延长器、KVM、扩展坞、宏驱动、远控/安全软件）会导致游戏忽略软件合成的鼠标点击，而真实鼠标手动点击正常。遇到此现象请优先拔除转接设备、改用普通 USB 有线鼠标直连电脑复测，详见 [用户使用指南 FAQ](docs/用户使用指南.md#10-常见问题)。

</details>

<details>
<summary><b>为什么大厅处于「切磋」模式不会误点进 PvP？</b></summary>

脚本通过右下角主按钮文案（「对决」vs「启程」）与「切磋」标签金色像素双重判定当前模式；检测到切磋模式会自动点击切换为「冒险」并回读确认，连续切换失败则安全报错停止。

</details>

<details>
<summary><b>战斗刷到一半为什么提前停下？</b></summary>

请检查任务设置中的「最大挑战次数」、当前行动力/行动特许余量，以及「奖励倍数策略」。脚本不会自动消耗货币购买体力；资源耗尽或达到次数上限时正常收尾返回。

</details>

更多排查（顶部未连接、Mirror酱 CDK 设置、日志导出位置等）请查看 **[用户使用指南](docs/用户使用指南.md)**。

---

## 社区交流与反馈

- **Bug 反馈 / 功能建议**：请提交到 **[GitHub Issues](https://github.com/huang5-png/ok-yrzx/issues/new/choose)**，建议附带版本号、分辨率、复现步骤以及脱敏后的日志包（可通过 GUI 导出日志，**切勿公开**账号/UID、CDK 或含个人信息的完整桌面截图）。
- **QQ 交流群**：**ok-yrzx交流群 · `1140866837`**（[点击直接加群](https://qm.qq.com/q/9zqdEERReM)）。入群请先阅读 [DISCLAIMER.md](DISCLAIMER.md)，群内禁止账号交易、代练广告与隐私泄露。

<p align="center">
  <a href="https://qm.qq.com/q/9zqdEERReM"><img src="assets/community/qq_group_1140866837.png" alt="ok-yrzx交流群二维码" width="220"></a>
</p>

---

## 开发者文档

<details>
<summary><b>从源码安装、运行与测试回归</b></summary>

### 环境搭建

要求：Windows 10/11 64 位、Python 3.12、管理员权限。

```powershell
git clone https://github.com/huang5-png/ok-yrzx.git
cd ok-yrzx
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

按本机游戏路径修改 `config.py` 中的 `GAME_DIR`（默认 `D:\WeGameApps\rail_apps\YiRenZhiXia(2001933)`）。

### 启动入口

| 入口 | 用途 |
|---|---|
| `ok-yrzx.exe` / `.venv\Scripts\pythonw.exe start_gui.py` | 打开 ok-script GUI（自动 UAC 提权） |
| `.venv\Scripts\python.exe run_daily.py` | 无界面一键日常 CLI（自动提权、WeGame 拉起游戏、跑完保留游戏） |
| `.venv\Scripts\python.exe start_mcp.py` | 开发用无界面 MCP 运行时（默认端口 8765，勿与 GUI 同时运行） |

### 离线回归测试

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

- 作者本地素材齐全时当前共 **68 项回归全部通过**（覆盖 16:9 六档分辨率重采样、29 关卡三级联动下拉与迁移、大厅切磋/冒险切换、1x 倍率局部栏 OCR + 减号灰态兜底、费用规则修正、无文字橙色活跃度按钮、多排 8 列网格 2D 徽标匹配与未录入角色清空、内置/自定义头像模板、研武/觅宝 HUD 与再次挑战兜底、F11/F12 热键与用户停止传播等）。
- `ok_templates/` 中的原始全屏截图因可能含个人游戏信息由 `.gitignore` 排除，不在公开仓库中；克隆公开仓库运行测试时，依赖私有原图的用例会自动 `skipped`，其余纯逻辑回归照常执行。

</details>

<details>
<summary><b>目录结构与任务模块</b></summary>

```text
ok-yrzx/
├── config.py                  # 项目配置（窗口/抓帧/16:9分辨率/模板/OCR/任务与自定义页注册）
├── start_gui.py               # GUI 入口（自动提权，关闭 MCP）
├── start_mcp.py               # MCP 开发入口
├── run_daily.py               # 无界面一键日常 CLI
├── pyappify.yml               # 官方 PyAppify 打包与 Mirror酱/GitHub 更新源配置
├── tasks/
│   ├── common.py              # YirenTask 基类：OCR、场景识别、坐标锚点缩放、切磋切冒险、领奖扫描
│   ├── characters.py          # 官方角色名单、内置/自定义头像存储、多排网格识别与模板匹配
│   ├── hero_cultivation.py    # 修身/研武/觅宝之路自动战斗（29关、难度/倍率/多排编队/战斗/热键）
│   ├── daily_routine.py       # 一键日常 6 步流水线
│   ├── enter_game.py          # 标题页进入游戏与过场跳过
│   ├── claim_mail.py          # 邮件一键领取
│   ├── event_signin.py        # 活动上新签到
│   ├── daily_tasks.py         # 日常任务与活跃度 100 领奖
│   ├── season_pass.py         # 赛季通行证特辑一键领取
│   └── observe.py             # 调试观察任务
├── ui/
│   └── character_manager.py   # GUI 左侧「角色管理」自定义页
├── assets/
│   ├── templates/             # tools/build_templates.py 由 COCO 导出的基础 6 角色 + 难度锁模板
│   ├── avatars/               # 补充内置角色头像与常见替换立绘（155×175）
│   └── community/             # 社区二维码等静态资源
├── tests/
│   └── test_hero_cultivation.py  # 68 项离线与真图回归测试
├── launcher/                  # 源码薄启动器（C#，编译为根目录 ok-yrzx.exe）
├── tools/                     # 模板导出、WeGame 启动、MCP 客户端、调试 harness、ffmpeg 录屏
├── docs/                      # 用户使用指南
└── release_notes/             # 按版本独立的 GitHub / Mirror酱 Release 说明
```

</details>

<details>
<summary><b>技术实现与实测备忘（抓帧 / 键鼠 / 模板 / 启动器 / CI 发布）</b></summary>

- **抓帧与输入实测**：WGC 2560×1440 抓帧中位约 17ms（较 BitBlt_RenderFull ~64ms 快约 3.7 倍），启动失败自动回退 BitBlt / DXGI。点击默认按压下限 80ms（`CLICK_DOWN_TIME = 0.08`），点击/滚动前主动将游戏置前并开启 `Pynput keep_on_top`。战斗默认键位：按住鼠标左键普攻连段，按节奏穿插 `Q`/`E`/`R`/`C` 与援助 `1`/`2`。
- **模板资产分工**：
  - `assets/templates/`：由 `tools/build_templates.py` 从本地 `ok_templates/coco_annotations.json` 导出（基础 6 角色 + `difficulty_lock`），文件名带 `2560x1440_x_y` 坐标供 ok-script `FeatureSet` 自动重采样。
  - `assets/avatars/`：补充内置角色与替换立绘（`155×175`），独立于 `generate_templates` 清理目录；用户自定义模板保存在可写的 `configs/characters/`。
- **重编译源码薄启动器**：
  ```powershell
  csc /target:winexe /win32icon:icons\icon.ico /win32manifest:launcher\app.manifest /r:System.dll /r:System.Windows.Forms.dll /out:ok-yrzx.exe launcher\Program.cs
  ```
- **自带演示录屏（ffmpeg）**：双击根目录 `record-screen.cmd`（或运行 `tools/record_ffmpeg.ps1`），按 `F10` 开始/停止全屏无声录制（优先 NVENC 硬件编码，自动回退 x264，输出到被 `.gitignore` 排除的 `captures/`）。
- **自动化发布管线**：推送 `v*` tag 后，`.github/workflows/pyappify_build.yml` 自动校验 `release_notes/vX.Y.Z.md`、通过 `ok-oldking/pyappify-action` 构建全套安装/便携包并发布 GitHub Release，随后自动触发 `mirrorchyan_release.yml` 与 `mirrorchyan_release_note.yml` 同步至 Mirror酱（`mirrorchyan_rid: ok-yrzx`，`os: win`）。

</details>

---

## 致谢与声明

- **框架署名**：基于开源自动化框架 **[ok-script](https://github.com/ok-oldking/ok-script)**（官网 [ok-script.com](https://ok-script.com/)），感谢框架作者与社区。本项目为独立社区作品，不代表官方认可或背书。
- **图标版权**：`icons/icon.png` / `icon.ico` 使用《一人之下》冯宝宝 Q 版素材，版权归原作者/腾讯所有，仅作个人非商业用途，**不在 MIT 许可范围内**；如需商用请自行替换。
- **开源协议**：代码部分采用 [MIT License](LICENSE) 开源。
