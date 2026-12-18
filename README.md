# ok-yrzx —— 《异人之下》日常自动化（ok-script）

用 ok-script 3.0.28 写的《异人之下》PC 端日常脚本（2560×1440 全屏）。纯视觉 OCR + 真实键鼠输入，不读内存、不改游戏文件。

> 个人学习/自用的**基础版**：目前只做“入口 + 领取类”日常（进入游戏、邮件、活动签到、日常任务领奖）。欢迎 issue / PR 补充其它活动、自动战斗、模板素材和新活动适配。

> 图标：`icons/icon.png` / `icon.ico` 使用《一人之下》冯宝宝 Q 版奔跑表情包（素材来自网络公开图片，版权归原作者/腾讯所有，仅个人非商业使用，不在 MIT 许可范围内；如需商用请自行替换）。

## 从 GitHub 安装（给想跑/想改的人）

```powershell
git clone https://github.com/huang5-png/ok-yrzx.git
cd ok-yrzx
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
# 按自己的安装位置改 config.py 里的 GAME_DIR（默认 D:\WeGameApps\rail_apps\YiRenZhiXia(2001933)）
.venv\Scripts\python.exe run_daily.py
```

要求：Windows 10/11 64 位、2560×1440 全屏、PyPI 能装依赖、WeGame 已安装并登录、游戏已登录过。日常脚本必须管理员运行（会弹 UAC）。

## 快速开始

| 入口 | 作用 |
|---|---|
| `ok-yrzx.exe`（双击） | **图形界面启动器**：内嵌冯宝宝图标 + requireAdministrator 清单，双击弹 UAC 后打开 ok-script GUI（等价于 `start_gui.py`） |
| `ok-yrzx-daily.exe`（双击） | **一键日常启动器**：弹 UAC → 若游戏没开则自动走 WeGame 点「启动」→ 无界面跑完日常 → 保留游戏打开（等价于 `run_daily.py`；也支持 `ok-yrzx.exe daily`） |
| `run_daily.py` | **一键日常（推荐）**：自动提权(UAC) → 游戏没开就走 WeGame 点「启动」→ 等窗口就绪 → 无界面跑完整日常 → 退出脚本但**保留游戏打开** |
| `start_gui.py` / 桌面快捷方式 `ok-yrzx` | 打开 ok-script 图形界面，手动点任务卡片运行（同样自动提权） |
| `start_mcp.py` | 开发用：启动本机 MCP（默认 8765），给 AI/开发工具连接 |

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
| 异人之下日常（一键） | `tasks.daily_routine.DailyRoutineTask` | 进入游戏 → 领取邮件 → 活动签到 → 日常任务领奖；单步失败不阻断后续，最后汇总 |
| 进入游戏 | `tasks.enter_game.EnterGameTask` | 标题页识别「开始游戏」并点击 → 过场点「跳过」→ 等主界面（OCR 出现 启程/日常任务/仓库 等） |
| 领取邮件 | `tasks.claim_mail.ClaimMailTask` | 功能 → 信封(设计坐标 2150,1268) → 点「一键领取」→ 读 toast（无可领取/结果）→ ESC 返回 |
| 活动签到 | `tasks.event_signin.EventSigninTask` | 活动 → 左侧「上新签到」→ 扫描可领取按钮并点击 → 返回 |
| 日常任务领奖 | `tasks.daily_tasks.DailyTasksTask` | 点左侧「日常任务」卡片 → 扫描含“领取”且非“已领取”的按钮点击（最多8次、同位置无效即停）→ 返回 |
| ObserveScreenTask | `tasks.observe.ObserveScreenTask` | 调试：仅截图 |

公共逻辑在 `tasks/common.py`：OCR 框定位、场景识别（title/hub/function/mail/activity/tasks）、`ensure_hub()`（逐级 ESC 回大厅，发送按键前确保游戏置前）、按 2560×1440 设计坐标缩放点击。

### exe 启动器说明

- `ok-yrzx.exe` 与 `ok-yrzx-daily.exe` 是同一个用 .NET Framework `csc.exe` 编译的极薄启动器（源码在 `launcher/`，约 150KB，内嵌 `icons/icon.ico`），只负责用 `.venv\Scripts\pythonw.exe` 启动对应脚本并继承管理员权限，不打包 Python 运行时，所以**必须保留 `.venv` 和项目文件在同一目录**。
- 自己重新编译：
  ```powershell
  csc /target:winexe /win32icon:icons\icon.ico /win32manifest:launcher\app.manifest /r:System.dll /r:System.Windows.Forms.dll /out:ok-yrzx.exe launcher\Program.cs
  copy ok-yrzx.exe ok-yrzx-daily.exe
  ```

## 已实测（2026-12-18 晚 ~ 12-19 凌晨）

- [x] 环境：Python 3.12.13 + ok-script 3.0.28 + extras `[default,qt,ocr]` + `opencv-python-headless` + `onnxruntime`；OCR(onxxocr ppocrv6 small) 加载正常。
- [x] 捕获：`BitBlt_RenderFull`（2560×1440），窗口被遮挡也不影响（在管理员 + 置前后抓到干净画面）。
- [x] 输入：`Pynput`（需管理员）。`WGC` 捕获在本机不可用；`PyDirect`/`ForegroundPostMessage`/`Pynput` 均要求管理员；`PostMessage` 无管理员但未用于实际点击。
- [x] 直接运行 `YiRenZhiXia.exe` 不可行：Player.log 报 `RailNeedRestartAppForCheckingEnvironment return true!` 后退出，必须经 WeGame 启动。
- [x] WeGame 启动：最大化置前 → 右下角橙黄色「启动」按钮（物理坐标约 2348,1347，按颜色动态定位）→ 第一次点击可能只弹协议清单，自动重点最多 5 次 → 等 Unity 窗口 2560×1440 可见。
- [x] `EnterGameTask`：从标题页 OCR 点「开始游戏」(2357,1293) → 过场 OCR「跳过」(184,1359) → 进入主界面，约 14 秒。
- [x] `ClaimMailTask`：收件箱 5/99，点一键领取后 toast「当前无可领取邮件。」→ 返回主界面（今日邮件已领完）。
- [x] `EventSigninTask`：活动 → 上新签到页，今日第1/2天「已领取」、第3/4天「暂未开放」，扫描点击 0 次并正常返回。
- [x] `DailyTasksTask`：日常任务页 今日活跃度 100/100、奖励「已领取」、各任务行「已结束」，扫描无领取项并正常返回。
- [x] `DailyRoutineTask` 整线（MCP）通过；`run_daily.py` 无界面整线通过两次：一次 exit_after=True 验证（约 2 分 40 秒，结束会关游戏），最终版改 exit_after=False 后 00:04:14→00:06:27 跑完（约 2 分 13 秒），日志四步全部 OK，脚本退出且**游戏进程保持在大厅**（见 `logs/daily_final.png`）。
- [x] 最终版 WeGame 启动实测：第一次点击可能只触发悬浮协议清单，脚本自动第二次点击即成功拉起游戏（`logs/wegame_launch.log` 记录 `attempt 1 / attempt 2`，随后 `game ready window`）。

## 未验证 / 已知限制

- **“有奖可领”状态未实测**：账号今日活跃度奖励、签到 1/2 天、邮件均已领完。`_claim_visible`（含“领取”排除“已领取”，长度≤12 视为按钮）是通用写法，等次日重置后要对照真实按钮文案/位置验证；可能需要补 `立即领取`/`领取奖励` 等或改模板匹配。
- 3D 战斗玩法（切磋/天下会武/冒险消耗行动力）**未自动化**：目前只做领奖类日常；自动战斗需另做，难度高。
- 其他活动（命途齐天、会武奇遇、青云有道、异人演练、术法训练）未逐个做领取逻辑；只做了「上新签到」。
- 分辨率/窗口模式：只在 2560×1440 全屏验证；其它分辨率固定坐标按比例换算，OCR 锚点可用但未实测。
- 登录/扫码/验证码/用户协议变更需人工；脚本默认已登录。
- WeGame 需处于「异人之下」游戏详情页；若停在 WeGame 商店首页，需要先在左侧点一下游戏图标（本脚本未自动识别商店首页游戏图标）。
- 管理员权限是硬要求（WeGame 与游戏均为管理员进程）。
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
  tasks\               common.py + 各任务模块
  tools\               wegame_launch.py、okdo.py、mcp_call.py、 harness_*.py（MCP 验证薄壳）
  assets\templates\    模板素材目录（OK-Templates 管线导出；当前 OCR 为主暂为空）
  ok_templates\        原始截图+COCO 标注（预留）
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
