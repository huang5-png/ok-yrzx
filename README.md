<p align="center">
  <img src="icons/icon_512.png" alt="ok-yrzx 应用图标" width="200">
</p>

<h1 align="center">ok-yrzx —— 《异人之下》日常自动化（ok-script）</h1>

用 ok-script 3.0.29 写的《异人之下》PC 端日常脚本，支持 **16:9 多分辨率（1280×720 起，含 720p/900p/1080p/1440p/4K）**；当前实机基线为 2560×1440 全屏。纯视觉 OCR + 真实键鼠输入，不读内存、不改游戏文件。

<p align="center">
  <a href="https://github.com/huang5-png/ok-yrzx/releases"><img src="https://img.shields.io/github/v/release/huang5-png/ok-yrzx?include_prereleases&label=release" alt="Latest Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/huang5-png/ok-yrzx" alt="License"></a>
</p>

> **第一次使用？请看 [ok-yrzx 用户使用指南](docs/用户使用指南.md)**：安装包选择、首次启动、GUI任务与设置、F9/F11/F12、Mirror酱 CDK、常见问题都在这里。README 后半主要是开发与实测记录。

> [!WARNING]
> **免责声明（请先阅读全文 [DISCLAIMER.md](DISCLAIMER.md)）**：本项目是非官方、独立的第三方学习/自动化研究项目，基于 [ok-script](https://github.com/ok-oldking/ok-script) 开发，与《异人之下》开发商、发行商、运营方无任何关联或授权，也不是 ok-script 官方产品。游戏自动化可能违反用户协议并导致账号处罚，作者不保证不封号、不检测或持续可用；是否使用由你自行判断并承担全部风险。请勿上传含账号信息的日志、截图、配置或令牌。

> 项目介绍：这是一个面向 Windows / 16:9 多分辨率的社区测试项目（实机基线 2560×1440 全屏），希望被更多真实用户试用并反馈 Bug。功能包括**日常领奖、赛季通行证领奖、修身之路 / 研武之路 / 觅宝之路自动战斗**：修身 4 大类 19 个副本 + 研武五行 5 个副本 + 觅宝 5 个副本共 29 项识别，自动取最高未锁难度、可选最高可用/仅x1倍数策略、快捷编队、自动连击与再次挑战。日常活跃度满100自动领取，通行证特辑一键领取，并逐张关闭奖励弹窗。

> 框架署名：本项目使用 [ok-script](https://github.com/ok-oldking/ok-script)（官网 [ok-script.com](https://ok-script.com/)）。感谢框架作者 ok-oldking 与社区；本项目当前仅为独立社区项目，收录申请不代表官方认可或背书。

> 图标：`icons/icon.png` / `icon.ico` 使用《一人之下》冯宝宝 Q 版奔跑表情包（素材来自网络公开图片，版权归原作者/腾讯所有，仅个人非商业使用，不在 MIT 许可范围内；如需商用请自行替换）。

## 下载与首次发布

- 最新版见 [GitHub Releases](https://github.com/huang5-png/ok-yrzx/releases)。**推荐下载 `v0.8.6` 官方 PyAppify 安装版**（内置 Python 3.12、ok-script 3.0.29、PySide6、OpenCV、ONNX Runtime、OCR模型，无需自己装 Python 或 `.venv`）：
  - **推荐安装包**：`ok-yrzx-win32-Standard-setup-0.8.6-http-update.exe`，使用 Mirror酱/GitHub 完整更新包，无需 Git 和 pip，支持应用内更新源。
  - **离线安装包**：`ok-yrzx-win32-Standard-setup-0.8.6.exe`。
  - **便携/完整更新包**：`ok-yrzx-win32-Standard-full-v0.8.6.zip`；解压整个目录后运行 `ok-yrzx.cmd` 或 `ok-yrzx.exe`。`ok-yrzx-win32-Standard-update.json` 是更新清单，不是程序。
- **应用内填 Mirror酱 CDK**：打开 GUI 左侧「关于」页 → 更新源（MirrorChyan）卡片，粘贴 CDK 并保存/校验。默认 Mirror酱优先，GitHub回退；不填 CDK 仍能检查版本并使用 GitHub 下载。CDK 只保存在本机配置，不要截图或发到群/Issue。
- 仓库根目录的 `ok-yrzx.exe`（薄启动器）和源码 ZIP 给想运行源码/开发者，需要 `.venv` 和 `requirements.txt`。公开 Release 只提供 GUI 版本，不提供一键日常 EXE；历史 v0.6.0 PyInstaller 便携包没有应用内 CDK，不推荐新用户使用。
- 反馈 Bug 请到 [Issues](https://github.com/huang5-png/ok-yrzx/issues)，附版本、脱敏日志、复现步骤，不要公开账号隐私或 MCP token。
- 社区反馈 QQ 群：**ok-yrzx交流群 · 1140866837**，[点击链接直接加群](https://qm.qq.com/q/9zqdEERReM)。加入后请先看 [DISCLAIMER.md](DISCLAIMER.md)，群内禁止账号交易、代练广告和泄露隐私。

  <a href="https://qm.qq.com/q/9zqdEERReM"><img src="assets/community/qq_group_1140866837.png" alt="ok-yrzx交流群二维码" width="280"></a>

### 🚀 Mirror酱高速下载（可选）

如果 GitHub 下载较慢或失败，可使用第三方 **Mirror酱（MirrorChyan）** 的高速下载：

- **已有 Mirror酱 CDK？[前往 Mirror酱高速下载 ok-yrzx](https://mirrorchyan.com/zh/projects?rid=ok-yrzx)**
- 首次使用 Mirror酱？可在 [ok-yrzx Mirror酱项目页](https://mirrorchyan.com/zh/projects?rid=ok-yrzx) 了解 CDK 订阅后下载；一个 CDK 可订阅多个已接入的应用。
- Mirror酱是独立的可选付费下载加速服务；**GitHub Releases 继续免费提供下载，不强制使用 Mirror酱**。

## 从 GitHub 安装（给想跑/想改的人）

```powershell
git clone https://github.com/huang5-png/ok-yrzx.git
cd ok-yrzx
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
# 按自己的安装位置改 config.py 里的 GAME_DIR（默认 D:\WeGameApps\rail_apps\YiRenZhiXia(2001933)）
.venv\Scripts\python.exe run_daily.py
```

要求：Windows 10/11 64 位、1280×720 及以上的 16:9 分辨率（实机基线 2560×1440 全屏）、PyPI 能装依赖、WeGame 已安装并登录、游戏已登录过。日常脚本必须管理员运行（会弹 UAC）。

## 快速开始

| 入口 | 作用 |
|---|---|
| `ok-yrzx.exe`（双击） | **图形界面启动器**：内嵌冯宝宝图标 + requireAdministrator 清单，双击弹 UAC 后打开 ok-script GUI（等价于 `start_gui.py`） |
| `run_daily.py`（开发者 CLI） | 高级/无界面入口：自动提权(UAC) → 游戏没开就走 WeGame 点「启动」→ 等窗口就绪 → 无界面跑完整日常 → 退出脚本但**保留游戏打开**；不提供独立一键日常 EXE |
| `start_gui.py` / 桌面快捷方式 `ok-yrzx` | 打开 ok-script 图形界面，手动点任务卡片运行（同样自动提权） |
| `start_mcp.py` | 开发用：启动本机 MCP（默认 8765），给 AI/开发工具连接 |

> [!IMPORTANT]
> 上表中的 `ok-yrzx.exe` 是**仓库源码里的薄启动器**，不含 Python 运行时；必须与 `.venv`、`start_gui.py` 位于同一目录且已按下方命令装好依赖，否则会弹「找不到运行环境或脚本：...\.venv\Scripts\pythonw.exe / ...\start_gui.py」。从 GitHub 下载源码 ZIP（`ok-yrzx-main`）后直接双击它必然报此错，**不是程序 Bug**。普通用户请装 Release 的 PyAppify 安装包（内置 Python，不需要 `.venv`）；从源码运行请先执行 `py -3.12 -m venv .venv` 和 `.venv\Scripts\python.exe -m pip install -r requirements.txt`。详细排查见 [用户使用指南](docs/用户使用指南.md) 常见问题。

```powershell
# 手动跑一键日常（会弹 UAC，点“是”）
F:\ok-yrzx\.venv\Scripts\python.exe F:\ok-yrzx\run_daily.py

# 打开 GUI
F:\ok-yrzx\.venv\Scripts\pythonw.exe F:\ok-yrzx\start_gui.py
```

- 运行日志：`logs\daily_run.log`（流程节点）、`logs\wegame_launch.log`（WeGame 点击）、`logs\ok-script*.log`（ok-script 详细日志）、`screenshots\`（任务截图）、`logs\daily_final.png`（结束时的桌面截图）。
- MCP 开发：`python tools\okdo.py code "..."` / `okdo.py task <文件>` / `okdo.py shot`；通用客户端 `tools\mcp_call.py`；连接信息在 `logs\mcp\connection.json`（含 token，勿外传）。

## 任务清单（config.py `onetime_tasks`）

| 任务名 | 类 | 说明 |
|---|---|---|
| 异人之下日常（一键） | `tasks.daily_routine.DailyRoutineTask` | 开始若在大厅先确保右下角为「冒险」模式（是「切磋」则自动点一下切换）→ 进入游戏 → 领取邮件 → **修身/研武/觅宝之路自动战斗** → 活动签到 → 日常任务领奖（含活跃度100奖励及连续弹窗）→ 赛季通行证领奖；先邮件后战斗、最后领日常与通行证，单步失败不阻断后续并汇总 |
| 进入游戏 | `tasks.enter_game.EnterGameTask` | 标题页识别「开始游戏」并点击 → 过场点「跳过」→ 等主界面（OCR 出现 启程/日常任务/仓库 等）；到达大厅若右下角为「切磋」模式自动点一下切换到「冒险」 |
| 领取邮件 | `tasks.claim_mail.ClaimMailTask` | 功能 → 信封(设计坐标 2150,1268) → 点「一键领取」→ 读 toast（无可领取/结果）→ ESC 返回 |
| 活动签到 | `tasks.event_signin.EventSigninTask` | 活动 → 左侧「上新签到」→ 扫描可领取按钮并点击 → 返回 |
| 日常任务领奖 | `tasks.daily_tasks.DailyTasksTask` | 点左侧「日常任务」卡片 → 扫描含“领取”且非“已领取”的按钮点击（含今日活跃度100档）→ 每次领取后自动识别并逐张点击「恭喜获得…点击继续」→ 继续扫描直至无可领/无弹窗 → 返回 |
| 赛季通行证领奖 | `tasks.season_pass.SeasonPassTask` | 大厅左侧「赛季1·风起」→ 底部「特辑」→ 右上检测「一键领取/键领取」（排除已领取）→ 点击后逐页关闭奖励弹窗 → 无一键领取则跳过 → ESC回主界面 |
| 修身/研武/觅宝之路（自动战斗） | `tasks.hero_cultivation.HeroCultivationTask` | 日常【冒险】PvE → 成长 → 修身之路(19副本)/研武之路(五行5副本)/觅宝之路(5副本) → 选副本/最高未锁难度/最高可用倍数 → 快捷编队 → 自动战斗 → 退出结算并处理升级提示 |
| ObserveScreenTask | `tasks.observe.ObserveScreenTask` | 调试：仅截图 |

公共逻辑在 `tasks/common.py`：OCR 框定位、场景识别（title/hub/function/mail/activity/tasks）、`ensure_hub()`（逐级 ESC 回大厅并确保冒险模式）、`ensure_adventure_mode()`（识别右下角切磋/冒险模式并自动切换）、按 2560×1440 设计坐标以 ok-script 锚点规则缩放点击/滚动。

### 16:9 多分辨率适配（参考 ok-ww）

- **分辨率声明**：`config.py` 的 `supported_resolution` 与 ok-ww 同款：`ratio: "16:9"`、`min_size: (1280, 720)`、`resize_to: [(2560,1440),(1920,1080),(1600,900),(1280,720)]`。游戏本身已是 1280×720 及以上的任意 16:9（含 1366×768、1600×900、1920×1080、2560×1440、3840×2160）时直接按当前帧适配；比例/最小尺寸不满足时由 ok-script 自动调整到当前屏幕放得下的最大档位。
- **坐标与阈值**：固定坐标点击/滚动经 `_px()`/`_scroll()` 使用 ok-script `adjust_coordinates` 的右/下边缘锚点换算；OCR 框比较阈值、重复点击容差、角色间距、锁图标 ROI 与文本行高容差全部按当前帧缩放，不再使用 1440p 原始像素。
- **模板自动重采样**：`assets/templates` 由 `generate_templates` 导出的文件名自带 `2560x1440_x_y` 几何信息，ok-script `FeatureSet` 会按当前帧分辨率自动重采样（与 ok-ww 同一条管线）；难度锁图标匹配阈值调整为 0.88，给 720p 小图标留出余量。
- **验证范围**：离线回归把真实截图重采样到 1280×720、1366×768、1600×900、1920×1080、2560×1440、3840×2160 六档，覆盖大厅、总览、技能卡片、难度锁、研武详情、头像/满编编队、倍数弹窗、战斗结算 OCR，并含空白帧负例，全部通过。**实机仍只在 2560×1440 全屏验证过**，其它分辨率为代码与离线重采样验证，欢迎带日志反馈。

## 修身之路自动战斗（新）

### 软件里可设置的项（任务卡片设置）

`HeroCultivationTask` 的配置由 ok-script Qt 配置编辑器渲染，保存在 `configs\HeroCultivationTask.json`（首次运行用默认值）：

| 设置项 | 默认 | 说明 |
|---|---|---|
| 主战角色（下拉） | 冯宝宝 | 下拉包含官方已上线 19 名异人、后续预告角色（王也（入世）、诸葛萌、陆玲珑、陆瑾）及已保存模板的自定义角色；均可直接选择 |
| 援助角色1（下拉） | 如花（双头蛇） | 第一个援助位，下拉选择（含官方/预告/自定义角色，首项『无』表示不设置） |
| 援助角色2（下拉） | 张楚岚 | 第二个援助位，下拉选择（可选『无』）；两个援助位各一个下拉，**天然限制最多 2 名援助**；与主战或另一援助重复时自动忽略并记警告 |
| 挑战道路（下拉） | 修身之路 | 第一步：先选 `修身之路`、`研武之路` 或 `觅宝之路`；切换后下面自动显示对应的大类与具体关卡 |
| 大类（下拉） | 修身：基础材料；研武：五行研武；觅宝：五路觅宝 | 第二步：`修身之路` 可选 基础材料 / 异人突破 / 法器突破 / 异人技能；`研武之路` 为 五行研武；`觅宝之路` 为 五路觅宝 |
| 具体关卡（下拉） | 异人经验 | 第三步随大类变化：基础材料→异人经验/法器经验/佩玉经验/铜币；异人突破、法器突破、异人技能→各自对应的金/木/水/火/土关卡；研武→金行/木行/水行/火行/土行研武；觅宝→炼锋与乱神/蔓刃与震魄/寒渊与摧元/赤炎与破窍/镇岳与蚀脉。每次只刷当前选中的一个副本；旧版「挑战目标」多选会在首次加载时自动迁移并保留首个有效目标 |
| 最大挑战次数 | 0 | **0 = 不限，自动刷到行动力耗尽**；也可设 1–200 作为本次最多胜利场数。它只限制场数，不会自动把奖励倍数改成x1；要只打1倍请同时设置下面的倍数策略 |
| 奖励倍数策略（下拉） | 自动最高可用 | `自动最高可用`=按现有资源点游戏「最大」选最高可负担倍率；`仅 x1`=始终只选1倍，不点最大（若弹窗残留更高倍率会点减号降回x1）。修身/研武/觅宝通用，与挑战次数独立 |

### 角色管理（自定义头像识别，模仿 ok-nte 角色管理）

内置头像模板只覆盖参考账号的 6 名角色。其他已拥有的角色可在 GUI 左侧『角色管理』页自行录入：

1. 游戏内进入冒险副本 → 选择关卡 → 快速编队，打开『选择异人』界面（左上角显示『选择异人』、底部有『异人详情/确定』，多排网格每排 6~8 个头像卡片）；
2. 保持游戏窗口不要最小化，切回软件『角色管理』页点击【识别屏幕头像】；软件会截取当前游戏画面并识别屏幕上的头像卡片，能用内置/已保存模板匹配的会自动预选角色名；
3. 为每个头像选择角色名，点击【保存已命名头像】。名字下拉内置**官方已上线的 19 名异人**（张楚岚（绛宫雷）、冯宝宝、诸葛青、张灵玉、希、云、柳妍妍、夏禾、张楚岚、诸葛观、苑陶、凌九、荣山、诸葛升、憨蛋儿、巴伦、薛幡、如花（火器）、如花（双头蛇）；2026-12-21 官网异人档案核对）以及后续预告/未实装角色（王也（入世）、诸葛萌、陆玲珑、陆瑾），支持关键字搜索，也可直接输入新名字。预选即内置角色的头像会跳过（内置模板已能识别）；新角色头像按 155×175 标准裁剪保存到可写的 `configs\characters\templates\`，名单写入 `configs\characters\characters.json`；相同头像自动去重，每个角色最多保留 6 张模板；
4. 保存后新角色会追加到任务设置『主战角色/援助角色1/援助角色2』下拉中（已打开的任务设置页重新打开生效，重启软件后保留）；任务下拉本身已包含官方 19 名与后续预告角色，无需先保存模板才能看到名字。旧版多选「援助角色」配置首次加载会自动迁移为两个下拉并只保留前两名。快捷编队时 `_detect_avatars` 会在内置 6 个模板之外追加匹配已保存的自定义模板，名字经 `canonical_character` 解析后参与选人校验；同一头像不会同时归属两个角色名（内置模板优先）。

说明：当前按『选择异人』多排网格识别（每排最多 8 个、预留 3 排共 24 槽；旧界面单排 6 个也兼容，空槽自动跳过，模糊背景立绘会通过清晰度过滤排除）；若账号角色超过三排，可滚动后再次识别并保存逐步补齐，已保存模板会保留，也可在同页下方列表删除自定义角色模板。

### 流程与识别点

1. `reset/run` 先收尾上一场：结算页 ESC 无效，会点右下角「退出」；若出现全屏 **「冒险等级提升 N · 点击继续」** 会识别并点一下中间继续。**若开始时还有未打完的战斗**：先按 ESC 打开战斗设置，点右下角「退出战斗」→ 弹窗「视为挑战失败，是否确认退出?」点「确认」，等结算后再退出回大厅。
2. **先确认大厅右下角模式**：主按钮为「对决」/「对决新」或「切磋」标签金色高亮时判定为切磋模式，脚本点击右下角开关切换到冒险模式并回读确认（主按钮变为「启程」、切磋标签变灰白）；OCR 漏掉主按钮时用「切磋」高亮区域金色/灰白像素比例兜底。随后从大厅右下角**启程**进入冒险副本（OCR 定位「启程」，失败用实测坐标 2300,1325）。实测日常任务进度过半（如行动力 10/20）时同行的「立即前往」会点不动、完成后变「已完成」，所以运行时不依赖日常按钮；保留 `_find_daily_pve_button` 做 PvE/切磋行识别与回归。
3. 冒险地图 → 点右下角**成长图标**（不是只点文字）→ 右侧成长面板三行：`修身之路`、`研武之路`、`觅宝之路`。按当前目标 OCR 行名并点击对应行（三条道路均已实现）。
4. **修身之路**总览按 OCR 识别四个副本大类并进入：**基础材料**（异人经验、法器经验、佩玉经验、铜币 4 张卡）、**异人突破·金/木/水/火/土**、**法器突破·金/木/水/火/土**、**异人技能·金/木/水/火/土**（后三类各 5 张）。每次进入都重新 OCR 页面标题、识别目标卡片并点击；未知/漏识别直接报错，不盲点坐标。
   **研武之路**总览底部是横向五行卡片列：**金行研武、木行研武、水行研武、火行研武、土行研武**。初始只显示前4张；脚本在底部卡片区滚轮（正方向向左滚出后面的卡，负方向回最左端），OCR 找到目标标题后点标题框中心进详情。五行共用同一详情模板；选择卡片只读页面不发体力，实际战斗仍走统一的「进入→阵容→自动战斗→再次挑战」。
   **觅宝之路**布局与研武一致：底部横向五卡为 **炼锋与乱神、蔓刃与震魄、寒渊与摧元、赤炎与破窍、镇岳与蚀脉**，同样初始显示前4张、滚轮露出第五张，OCR 定位标题后点入详情，与研武共用卡匣/详情/倍数逻辑。
5. **难度**：右上角下拉逐行OCR「难度1..N」。**文字标记优先**：行内/同一行附近OCR出现`未解锁/未开放/锁定`直接判锁且绝不点击；出现`已解锁/已开放/可用`直接判可用；没有文字标记时才用导出的锁图标模板 `difficulty_lock` 兜底。随后对全部行算最高可用数字，例如1、2可用、3未解锁→选2，只点选中的最高可用行并回读确认。修身和研武共用该控件/锁图标；实际游戏多数只画锁图标不写“未解锁”，所以模板仍是必要兜底。OCR兼容`异人推荐等级`和`异人等级推荐`，并去掉顶部当前难度重复项避免WGC把标题误当下拉行。
6. **奖励倍数**：右下角打开倍数弹窗。先读配置`奖励倍数策略`：
   - `自动最高可用`（默认）：点界面自己的「最大」取最高可负担倍率。**修身之路**行动力=倍率（x8→8/8）；**研武之路 / 觅宝之路**实测均为 x1=行动力3/凭证0，x2=6/2，x3=9/3，x4=12/4，x5=15/5，即行动力=3×倍率，倍率>1时凭证=倍率（x1→x2多2张，此后每+1多1张）。没有足够资源时不确认并跳过/回退；无凭证时游戏自己的最大按钮会回退x1，之后逐场x1消耗剩余行动力。
   - `仅 x1`：不点最大；默认x1直接确认，若弹窗停留/残留x2以上则反复点减号并OCR回读，确认确实为x1才继续；若最终回读不是x1则报错不战斗。此策略同样适用于修身和研武，配合`最大挑战次数=1`就是“只打一场1倍”。
   脚本始终优先使用弹窗OCR读到的实际「奖励倍数 / 行动力消耗 / 行动特许消耗」，只在OCR漏数字时用上述回退公式。
7. 点「挑战」到角色/阵容页：**快速路径**——OCR 主战名字等于配置，右侧援助位像素亮度判定两张头像已填入，并用同样 6 个头像模板在援助位 ROI 识别到恰好配置的 2 名援助时，日志输出「角色选择界面已满且与配置一致…跳过快捷编队直接出战」，直接点「出战」。空位或不匹配才点「快捷编队」：在名单 ROI 内用头像模板定位（**不假设固定顺序**；实测预设阵容会改变名单排序），按头像上方 OCR 的「主战/援助」标记清空旧选择，再按 `主战 → 援助1 → 援助2` 重选并逐步回读校验，确定后回阵容页核对主战名字。
8. 点「出战」→ 加载后 OCR 识别 `当前波次x/3`、`击败所有敌人`；局内**按住鼠标左键**让普攻自动连续段，同时按节奏穿插 Q/E/R/C 与援助 1/2，轮询左上角识别「挑战成功/挑战失败」。**战斗途中若检测到 ESC 设置界面（显示设置/退出战斗）**：松开左键→等 2 秒→按 ESC 回到战斗→重新按住左键继续输出（不会误点退出战斗）。
9. **结算页「再次挑战」**：胜利后不立刻退出，先读顶部剩余行动力/行动特许；仍付得起当前倍率就点左下角「再次挑战」，直接开下一场（沿用同副本/难度/队伍）。付不起当前倍率（通常是特许已花光）才点「退出」，外层重新进入并按新资源取最高倍率；没有特许时最高为 x1，此后会连续点「再次挑战」把剩余行动力逐场刷到 0。达到「最大挑战次数」上限也会退出。失败保留截图、停止并报错。

### 局内按键（默认键鼠方案，已实测）

- 鼠标左键按住：普攻连段（比反复短点输出高很多；实测异人经验难度1 三轮约 66 秒）
- `Q` 一技能、`E` 二技能、`R` 绝技（炁满可用）、`C` 特殊技
- `1`、`2`：右上侧两名援助技能（进冷却会自动忽略按键）
- `Shift` 强制脱出/取消、`Space` 垫步、鼠标右键防御：备用键位；当前 PVE 自动循环只用前面已验证的按键组合。

> 战斗参考：[冯宝宝技能与连招](https://9game.cn/yirenzhixia2/12254727.html)、[雷电模拟器键位教程](https://help.ldmnq.com/docs/yi-ren-zhi-xia-yun-xing-zhi-nan-an-jian-cao-zuo-jiao-cheng/wang-zhe-rong-yao-you-jian-xing-zou)、[异人之下格斗机制 PC 体验](https://www.vgover.com/zh-tw/news/153446)。脚本里没有使用任何未验证的“自动战斗开关”。

### 窗口/后台输入

- 截图优先 `WGC`（Windows Graphics Capture），启动首帧不可用会自动回退 `BitBlt_RenderFull`→`BitBlt`→`DXGI`。2026-12-19 在当前 Windows build 26300 + ok-script 3.0.28 上重测：WGC 当前可用，2560×1440 40/40帧成功、中位17.01ms；原 `BitBlt_RenderFull` 40/40成功、中位64.22ms，WGC 抓帧约快3.6–3.8倍。WGC 小任务实测（大厅→点日常任务→ESC回大厅，无副本消耗）画面/OCR/输入均正常；遮挡/最小化未作为稳定性保证，最小化时仍不要依赖截图。
- 输入后端是 `Pynput`（真实键鼠事件），实际会占用鼠标/键盘；任务启动/恢复时启用 ok-script 自带的 `interaction.keep_on_top = True`：当游戏不在前台但窗口未最小化时，下一次输入会自动 `bring_to_front` 把游戏置前（最多每 0.5 秒一次）再发送。这是“自动重新置前”，不是 ok-ww 那种不影响用户鼠标键盘的纯后台输入。
- **两个候选后台后端都实测（均不采用）**：
  - `PostMessage`：系统光标不动，但游戏不按消息里的坐标命中。复测时光标在(1166,884)，向消息指定(320,645)点大厅「日常任务」，2.2秒后仍在大厅且光标未变；先前光标悬停在「挑战」上时，同样消息却把该页签开/关——说明游戏按真实光标位置判定，不能任意后台点击。
  - `ForegroundPostMessage`：继承 Genshin 流程，会把真实光标移到目标；游戏非前台时会先 `BlockInput(True)` 并尝试激活/保存恢复光标。本轮实测它把光标移到(320,645)，窗口短暂报告不可见，随后作业卡住需取消、人工恢复光标/解阻塞。它既不是纯后台，也有锁住用户键鼠的风险，不作为项目输入方式。
  - 因此当前《异人之下》仍用真实前台 `Pynput` + `keep_on_top`，运行时会占用指针键盘；若换 Windows 子会话隔离可另行评估。

### 已知环境问题：外接光纤转 Type-C 设备导致“鼠标能移上去但点不动”

2026-12-20 实机反馈定位到一例特殊输入环境问题，已确认恢复：

- **现象**：游戏为冒险模式大厅，光标能移动到按钮并出现悬停高亮，脚本日志已记录 `pynput:left_click`/`pydirect:left_click`，但「功能」「启程」「点击继续」等按钮均无响应；真实鼠标手动点击正常，合成键盘 `ESC` 也正常。
- **已排除**：旧版本、非管理员权限、窗口不在前台、坐标/DPI、按压时长（v0.8.0 已 80ms）、Pynput/PyDirect 后端、HDR、无边框窗口、UAC、自动颜色管理、ACE 服务；低级鼠标钩子与跨进程测试窗口均能收到注入的 `WM_LBUTTONDOWN/UP`，但游戏不处理。
- **最终原因**：反馈者确认该机器使用了**光纤转 Type-C 的外接转接/延长设备**连接到鼠标输入链路；拔除/更换该设备后恢复正常。推测该设备或其驱动改变了鼠标输入枚举/兼容路径，使游戏不接收软件合成的鼠标按键；具体底层驱动机制未进一步拆解，但“移除/更换设备即恢复”已确认。
- **遇到同症状先这样做**：
  1. 拔掉光纤转 Type-C 转接/延长设备，改用普通 USB 有线鼠标直连电脑，再测脚本点击；不要只重装 ok-yrzx 或切换 Pynput/PyDirect（两者都走系统模拟输入，均无效不代表脚本问题）。
  2. 一并排查 USB 隔离器/延长器、扩展坞、KVM、采集卡、带宏/板载驱动的鼠标键盘，以及 QQ 远程、远控、安全软件等可能挂钩输入的软件。
  3. 用真实鼠标手动点同一按钮作对照：手动正常但脚本全部后端都无效、而换直连鼠标/移除转接设备后恢复，即可判定为该类环境兼容问题，而不是 ok-yrzx 版本问题。

### 全局热键（参考 okww 语义）

- `F11`：**暂停/继续切换**。第一次按：立即松开当前按住的鼠标左键并挂起执行（加载、等待 OCR、战斗中均可暂停）；再按：恢复执行；若暂停发生在战斗中，会重新按住左键继续普攻。暂停期间不计入战斗/等待超时。
- `F12`：**只停止本次脚本任务，保留 ok-script GUI/运行时**。松开鼠标左键→置停止标志（若当前暂停则恢复执行线程以便它看到停止标志）→任务在下一个检查点退出战斗/菜单流程并回到大厅→方法返回、热键注销；不调用 `executor.stop()`，所以 GUI 窗口/运行时继续存在，可以改设置再次启动。取消一轮正在进行的 MCP `run_task` 也属于只停任务，MCP 服务仍在。
- **GUI 自带「开始/停止」热键（默认 F9）与 F11/F12 不冲突**：F9 由 Qt run bar 注册，管任务开始/停止/暂停，属于应用级全局热键；F11/F12 是本任务运行时才启动的 Pynput 键盘监听，只在任务内切换暂停/停止，任务结束自动注销。三者键位不同；如果不想误触，可在 GUI 设置把开始/停止设为 `None` 或其它键，仍不影响任务内 F11/F12。
- 实测（MCP 运行中）：F11 在出战加载时暂停约21秒，恢复后战斗继续并胜利（活跃用时66.8秒），随后正常「再次挑战」进下一场；实机日志见 `logs\ok-script.log`（后台监听线程日志在应用主日志，不在 MCP 的 run.log）。F12 任务级停止由回归测试校验不会调用 `executor.stop()`；早先误做成关闭运行时的那版已改回。

### 赛季通行证领奖（日常流程新增）

- 位置：`onetime_tasks` 的 `tasks.season_pass.SeasonPassTask`；一键日常顺序为 进入游戏→邮件→**修身/研武/觅宝之路自动战斗**→活动签到→日常任务领奖→**赛季通行证**。
- 路线：大厅左侧「赛季1·风起」→ 赛季主界面底部「特辑」→ 赛季特辑页右下方「一键领取」。OCR 可能漏首字读成「键领取」，识别同时接受两者，并排除「已领取/不可领取」；OCR不出现可领按钮（今天已领取后只剩「购买特辑」）则记录并跳过，不误点购买。
- 领取后奖励为「恭喜获得」汇总弹窗，底部「点击继续」；用共享 `_dismiss_reward_popups` 逐页点继续直到回到赛季特辑。任务 `finally` 始终 `ensure_hub()` ESC回主界面，异常也尽量收尾。
- 实机（2026-12-19）：手工点击一键领取→恭喜获得110/120/63→点继续回特辑，按钮消失、货币增加；新版任务在已领取状态完整实跑 大厅→赛季1→特辑→跳过→回大厅（返回值True，最终scene=hub）。

### 模板与回归素材

- 原始全截图与标注：`ok_templates\`（`coco_annotations.json`）。角色头像 6 个：`avatar_fengbaobao`、`avatar_ruhua`、`avatar_zhangchulan`、`avatar_zhugeqing`、`avatar_zhangchulan_lei`、`avatar_xiahe`；锁图标：`difficulty_lock`。
- 导出资产：`assets\templates\`，由 `tools\build_templates.py` 调用 `CocoTemplateStore` + `FeatureSet.generate_templates` 生成，运行时不读手裁 PNG。
- 回归命令（项目根目录）：
  ```powershell
  .venv\Scripts\python.exe -m unittest tests.test_hero_cultivation -v
  ```
  当前共 **47 项全部通过**。新增觅宝覆盖：29 个目标目录与三级联动下拉（第三道路觅宝、五路觅宝大类、五张关卡卡、非法/跨关卡拦截、旧目标迁移）、觅宝与研武同费用回退；真实实机截图回归觅宝左右总览五张卡/详情/倍数弹窗 x1、x2、x5；此前已覆盖 80ms 点击下限与点击/滚动前自动置前、切磋大厅含提示气泡时不误点「冒险历程进行中」、切磋模式带今日活跃度卡片不被误判为任务页；大厅切磋/冒险模式识别（主按钮文案优先、金色像素兜底、真实切磋截图与旧冒险截图、六档分辨率重采样），自动切换点击顺序、回读验证、失败不进入 PvP 的报错保护，以及进入游戏/一条龙开始调用；三级联动下拉（24 个修身/研武关卡映射、非法/跨大类拦截、旧版多选迁移保留首个有效目标、各道路/大类只显示对应三个下拉与选项）；16:9 多分辨率声明、锚点坐标/点击/滚动缩放、赛季入口缩放过滤；真实 OCR + 模板在 1280×720、1366×768、1600×900、1920×1080、2560×1440、3840×2160 六档的识别回归与空白帧负例。原有覆盖：一键日常顺序固定为进入游戏→领取邮件→修身/研武/觅宝战斗→活动签到→日常任务领奖→赛季通行证；奖励倍数策略缺省/别名/非法值、自动模式点最大并取x3、仅x1绝不点最大、弹窗残留x3会点两次减号到x1、初始x1直接确认、修身x1费用1/0和研武/觅宝x1费用3/0。其余覆盖：修身19+研武5+觅宝5=29目标；研武/觅宝x1..x5费用回退(3/0,6/2,9/3,12/4,15/5)；活跃度领奖连续「点击继续」弹窗清除；难度文字标记优先（1、2可用3未解锁→选2，支持同行/邻近“未解锁”标记）；赛季通行证入口、一键领取/已领取区分与真实OCR五张状态图；队伍配置、满编快路径、头像变序、战斗结算/再次挑战资源、升级提示、`keep_on_top`、F11/F12。

> 公开仓库只提交 `assets/templates/` 导出的7个小模板和代码；`ok_templates/` 原始全屏截图可能含个人游戏信息，继续由 `.gitignore` 排除，不推送到 GitHub。公开克隆若没有本地 `ok_templates/`，依赖这些原始截图的识别回归会自动 `skipped`；配置联动、旧配置迁移、大厅模式判定与切换、坐标缩放、80ms点击/置前、研武/觅宝费用回退、难度文字优先、领奖弹窗、通行证按钮识别、再次挑战资源、F11/F12 等纯逻辑测试仍会执行。原作者本地素材齐全时为上述47项全过。

### exe 启动器说明

- `ok-yrzx.exe` 是用 .NET Framework `csc.exe` 编译的极薄 **GUI 启动器**（源码在 `launcher/`，约 150KB，内嵌 `icons/icon.ico`），只负责用 `.venv\Scripts\pythonw.exe` 启动 `start_gui.py` 并继承管理员权限，不打包 Python 运行时，所以**必须保留 `.venv` 和项目文件在同一目录**。公开版本不再附带 `ok-yrzx-daily.exe`；需要无界面日常的开发者可直接运行 `run_daily.py`。
- 自己重新编译：
  ```powershell
  csc /target:winexe /win32icon:icons\icon.ico /win32manifest:launcher\app.manifest /r:System.dll /r:System.Windows.Forms.dll /out:ok-yrzx.exe launcher\Program.cs
  ```

## 已实测（2026-12-18 晚 ~ 12-19 凌晨）

- [x] 环境：Python 3.12.13 + ok-script 3.0.28 + extras `[default,qt,ocr]` + `opencv-python-headless` + `onnxruntime`；OCR(onxxocr ppocrv6 small) 加载正常。
- [x] 捕获：2026-12-18 旧结论是 `BitBlt_RenderFull`（2560×1440），当时记录 WGC 不可用；**2026-12-19 12:11 复测已推翻该旧结论**：当前安装 WGC `connected=True`，首帧有效、40帧基准无失败，抓帧中位17.01ms vs BitBlt_RenderFull 64.22ms，因此配置已改为 WGC 优先并保留 BitBlt 回退。
- [x] 输入：`Pynput`（需管理员，真实前台键鼠，启用 keep_on_top 自动置前）。`PostMessage` 纯后台在本游戏实测无效（点击按真实光标命中，不按消息坐标）；`ForegroundPostMessage` 会移动真实光标、锁输入并卡死，也排除。
- [x] 直接运行 `YiRenZhiXia.exe` 不可行：Player.log 报 `RailNeedRestartAppForCheckingEnvironment return true!` 后退出，必须经 WeGame 启动。
- [x] WeGame 启动：最大化置前 → 右下角橙黄色「启动」按钮（物理坐标约 2348,1347，按颜色动态定位）→ 第一次点击可能只弹协议清单，自动重点最多 5 次 → 等 Unity 窗口 2560×1440 可见。
- [x] `EnterGameTask`：从标题页 OCR 点「开始游戏」(2357,1293) → 过场 OCR「跳过」(184,1359) → 进入主界面，约 14 秒。
- [x] `ClaimMailTask`：收件箱 5/99，点一键领取后 toast「当前无可领取邮件。」→ 返回主界面（今日邮件已领完）。
- [x] `EventSigninTask`：活动 → 上新签到页，今日第1/2天「已领取」、第3/4天「暂未开放」，扫描点击 0 次并正常返回。
- [x] `DailyTasksTask`：日常任务页 今日活跃度 100/100、奖励「已领取」、各任务行「已结束」，扫描无领取项并正常返回。后又实测手工点「领取」→连续两张「恭喜获得…点击继续」→回到任务页显示已领取；新代码把该流程纳入领奖扫描并加离线回归（本次奖励已领完，无法再次实机触发满额领取）。
- [x] 研武之路（2026-12-19）：成长面板开放研武入口；只做菜单/读取实测，不消耗行动力：左右滚动读到金木水火土五行、详情木行研武难度1推荐10级、难度2–4锁、x1..x5费用如上。完整自动战斗尚未实跑研武副本，发布时如实保留此边界。
- [x] 觅宝之路（2026-12-20）：成长面板开放觅宝入口；实机读取总览五卡（炼锋与乱神、蔓刃与震魄、寒渊与摧元、赤炎与破窍、镇岳与蚀脉）、详情难度1推荐20级、倍数弹窗 x1..x5 消耗与研武一致（3/0、6/2、9/3、12/4、15/5）。已完成自动导航到第一关与需滚动的第五关详情，未点进入、未消耗资源；完整战斗尚未实跑。
- [x] 奖励倍数策略（2026-12-19）：实机在研武详情临时设`仅 x1`，日志「仅x1（未调用最大按钮）x1（行动力-3）」，回读详情`奖励倍数 x1`，资源保持9/9未消耗；随后恢复内存配置为`自动最高可用`并回大厅。默认自动模式此前实机确认x3/9行动力/3凭证。
- [x] 赛季通行证（2026-12-19）：大厅「赛季1·风起」→底部「特辑」→一键领取，奖励提示点击继续，领取后返回主界面；新版SeasonPassTask已实跑已领取的幂等路径并加文字/OCR回归。
- [x] 原版 `DailyRoutineTask` 四步（进入/邮件/签到/日常领奖）曾整线通过；`run_daily.py` 无界面通过两次（旧版未含战斗）。新增修身之路已注册进整线，需重新跑整条时按新日志为准。
- [x] 最终版 WeGame 启动实测：第一次点击可能只触发悬浮协议清单，脚本自动第二次点击即成功拉起游戏（`logs/wegame_launch.log` 记录 `attempt 1 / attempt 2`，随后 `game ready window`）。

## 未验证 / 已知限制

- **“有奖可领”状态**：2026-12-24 实机已验证日常任务 100/100 活跃度奖励按钮渲染为**无文字橙色长条**（OCR 只读到旁边的『280』），v0.8.4 已为 `_claim_visible` 增加橙色色块兜底定位；其余可领文案（如 `立即领取`/`领取奖励`、签到 1/2 天等）仍待次日重置后对照真实按钮验证。
- 修身之路已做 PvE 自动战斗；切磋/天下会武等 PvP 公平竞技未做（日常切磋行会被明确跳过）。
- 角色头像模板：内置 6 名（冯宝宝、如花（双头蛇）、张楚岚、诸葛青、张楚岚（绛宫雷）、夏禾）；其余角色可在 GUI『角色管理』页通过『选择异人』界面截图录入自定义模板（见上）。离线回归覆盖了真实 2560×1440 名单 fixture 与 1920×1080、1280×720 重采样，并用 1920×1080 的真实『选择异人』截图验证 8 个头像全部识别与名字预选；**实机点击保存后的完整选人流程尚未在游戏里复跑**。角色列表按多排网格识别（每排最多 8 个、预留 3 排），超出时需滚动后再次识别；快捷编队的角色位识别同样覆盖多排网格。
- 最高未锁难度逻辑与锁图标模板已用难度1–4菜单验证；当前账号仅难度1未锁，高难度战斗强度未实测，若失败会报错停止。
- 其他活动（命途齐天、会武奇遇、青云有道、异人演练、术法训练）未逐个做领取逻辑；只做了「上新签到」。
- 分辨率/窗口模式：已接入 ok-ww 同款 16:9 多分辨率方案（`supported_resolution` + 模板自动重采样 + 锚点坐标/阈值缩放），离线验证覆盖 720p–4K 六档；**实机仍只在 2560×1440 全屏验证**，其他分辨率/无边框窗口的实际鼠标命中与 OCR 识别率待真实环境反馈。
- 登录/扫码/验证码/用户协议变更需人工；脚本默认已登录。
- WeGame 需处于「异人之下」游戏详情页；若停在 WeGame 商店首页，需要先在左侧点一下游戏图标（本脚本未自动识别商店首页游戏图标）。
- 管理员权限是硬要求（WeGame 与游戏均为管理员进程）。
- 外接**光纤转 Type-C** 转接/延长设备曾导致“光标能移动悬停、键盘注入正常，但游戏的合成鼠标按键全部无响应”；反馈者拔除/更换该设备后恢复，排查步骤见上方「已知环境问题」。此类问题重装软件或切换 Pynput/PyDirect 均无法解决。
- 游戏/WeGame 更新可能导致 OCR 文案或按钮位置变化；脚本有分步失败日志与最终汇总。

## 默认键鼠按键（游戏内 设置 → 键鼠设置 → 键鼠按键自定义，默认方案）

- 战斗操作：普攻 鼠标左键、防御 鼠标右键、强制取消/强制脱出 Shift、垫步 Space、技能一 Q、技能二 E、绝技 R、角色特殊技 C、身外身技能一/二/三 1/2/3、活动玩法按键1 4、移动 W/S/A/D、切换锁敌目标 鼠标滚轮类
- 系统操作：练习场复位 F1、练习场收起/展开 F4、连招统计 F5、动态记录 F6、退出记录/退出练习 F7、更多功能 G
- 大厅/菜单中以鼠标点击为主（G 在大厅无效，ESC 为返回，实测可逐级退出邮件→功能→大厅）

## 目录

```
F:\ok-yrzx\
  config.py            项目配置（窗口 exe/捕获后端/模板/OCR/任务注册/MCP）
  start_gui.py         GUI 入口（自动提权，MCP 关闭）
  start_mcp.py         开发入口（无界面 + MCP）
  run_daily.py         一键日常 CLI（自动提权、WeGame 启动、无界面执行）
  requirements.txt     依赖清单
  tasks\               common.py、hero_cultivation.py（修身之路）、各日常任务模块
  tools\               wegame_launch.py、build_templates.py、okdo.py、mcp_call.py、harness_cultivation.py 等
  assets\templates\    由 OK-Templates 管线导出的 6 个头像 + difficulty_lock 模板
  ok_templates\        原始全截图 + coco_annotations.json（头像、锁图标、战斗/结算/升级提示等回归素材）
  tests\               test_hero_cultivation.py（配置/OCR/模板/战斗状态回归）
  configs\ logs\ screenshots\ cache\
  .agents\skills\ok-script-develop\SKILL.md   项目本地开发 skill 入口
  .venv\               虚拟环境
```

## 开发提示（后续加任务）

1. 先读 `.venv\Lib\site-packages\ok\agent_resources\.agents\skills\develop\SKILL.md`（或 MCP `get_skill("develop")`）。
2. 新任务继承 `tasks.common.YirenTask`，`__init__` 里设置 `self.name`、`self.description`；实现 `reset_to_start()`（一般 `ensure_hub()`）、`verify_start_state()`、`run()`；`run()` 自己也要在开头恢复/校验（普通 GUI/CLI 不会调 MCP hooks）。
3. 注册到 `config.onetime_tasks` 后重启运行时；临时验证用 `tools\harness_*.py`（`class Task(原任务): pass`）配合 MCP `run_task`，改完 `py_compile`。
4. 修改 `tasks\common.py` 等被导入的 helper 后必须重启 ok-script 进程才会生效（run_task 只重新编译被提交的任务文件）。
5. 开发 MCP 运行时需管理员（`Start-Process ... -Verb RunAs`）；运行 `run_daily.py` 同样要管理员。同一项目同时只能有一个 ok-script 运行时（MCP 与 GUI/CLI 不要同时开），MCP 偶发卡住时结束对应 python PID 后重开即可。

## 录制演示素材（ffmpeg，自带脚本）

如果 NVIDIA 录制在进入战斗加载时自动中断，可用项目自带 ffmpeg 录屏器 `record-screen.cmd` / `tools/record_ffmpeg.ps1`：

1. 先关闭聊天/浏览器等隐私窗口，双击项目根目录 **`record-screen.cmd`**（默认建 `captures/`，已在 `.gitignore` 中不入库）。
2. 控制台出现等待提示后切回游戏；等看到你要录的菜单或**战斗 HUD/波次**，按 **F10** 开始录制；再按 **F10** 正常停止并封装 MP4，不需要切回控制台。
3. 默认 2560×1440、30fps、桌面全屏 `gdigrab`，优先 RTX NVENC（`h264_nvenc`）硬件编码，自动回退 libx264；**只录画面不含声音，不录鼠标指针**。录制结束会打印文件路径/时长/大小，并保存编码器诊断 `.log`。
4. 命令行示例：
   ```powershell
   # 等F10开始/停止
   pwsh -NoProfile -ExecutionPolicy Bypass -File tools\record_ffmpeg.ps1
   # 立即录20秒后自动停止；可指定 Fps 24/30/60、Encoder auto/nvenc/x264、输出目录
   pwsh -NoProfile -ExecutionPolicy Bypass -File tools\record_ffmpeg.ps1 -AutoStart -Seconds 20 -Fps 60 -Encoder nvenc
   ```
5. 实测本项目 RTX 4060 Laptop：3秒定时测试 Auto/NVENC，输出 H.264 2560×1440@30、98帧/3.27秒可正常 ffprobe；不依赖 NVIDIA 的菜单录像/显示切换捕获。演示片仍建议分段：先在HUD出现后开录战斗到胜利，再用已有菜单片段一起剪辑；不要在未打码情况下公开整段桌面录像。

## 独立便携包构建（维护者）

- 冻结入口仍是 `start_gui.py`；`config.py` 在 `sys.frozen` 下把 `sys.executable` 同级目录作为可写 ROOT，把 PyInstaller `_internal`（`sys._MEIPASS`）作为只读资源根，因此模板、图标、OCR模型从包内读取而配置/日志写到EXE旁。
- 构建环境：Python 3.12 + requirements.txt + PyInstaller 6.17（含 hooks-contrib、pefile、altgraph、pywin32-ctypes 等构建依赖）。使用 `--onedir --windowed --uac-admin --icon icons/icon.ico --collect-all ok --collect-all onnxocr --collect-all pyappify --collect-submodules tasks`，并加入 `assets/templates`、`icons/icon.png`、`icons/icon.ico`、`DISCLAIMER.md`、`LICENSE`、`community_links.yml`。
- 发布目录根额外复制 `README.md`、`DISCLAIMER.md`、`LICENSE` 与 `packaging/使用说明.txt`，整体压缩为 `ok-yrzx-v0.6.0-win64-portable.zip`。PyInstaller one-dir产物必须整目录分发。

### Mirror酱分发与 PyAppify 配置

- `config.py` 已配置官方资源 RID `mirrorchyan_rid: "ok-yrzx"`；`.github/workflows/mirrorchyan_release.yml` / `mirrorchyan_release_note.yml` 在 GitHub Release 发布/编辑时同步稳定版或预发布版到 MirrorChyan，上传密钥只保存在仓库 Actions Secret `MirrorChyanUploadToken`。
- `pyappify.yml` 为官方 PyAppify 打包/更新器配置：`Standard` profile、`main_script: start_gui.py`、管理员UAC、Python 3.12、`requirements.txt`；MirrorChyan 源使用 RID `ok-yrzx` 并显式设置 `os: "win"`（否则 pyappify 1.0.29 不发平台参数会报8001），GitHub为回退源。
- `.github/workflows/pyappify_build.yml` 在 `v*` tag 或手动指定已有 tag 时，用 `ok-oldking/pyappify-action@v2.0.1` 生成标准安装/便携包并发布；每个版本的 Release 说明来自 `release_notes/vX.Y.Z.md`，只含当前版本内容。v0.7.1 起官方构建产物真正包含应用内 Mirror 更新源；v0.6.0 仅保留为历史 PyInstaller 便携包。
