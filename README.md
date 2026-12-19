# ok-yrzx —— 《异人之下》日常自动化（ok-script）

用 ok-script 3.0.28 写的《异人之下》PC 端日常脚本（2560×1440 全屏）。纯视觉 OCR + 真实键鼠输入，不读内存、不改游戏文件。

> 个人学习/自用：原有“入口 + 领取类”日常（进入游戏、邮件、活动签到、日常领奖）之上，新增**修身之路自动战斗**：日常任务里走 PvE【冒险】→成长→修身之路，支持 4 大类共 19 个副本的识别与选择、最高未锁难度、最高可用奖励倍数、快捷编队（角色头像模板 + 名字设置）和局内自动连击。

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
| 异人之下日常（一键） | `tasks.daily_routine.DailyRoutineTask` | 进入游戏 → 领取邮件 → 活动签到 → 日常任务领奖 → 修身之路自动战斗；单步失败不阻断后续，最后汇总 |
| 进入游戏 | `tasks.enter_game.EnterGameTask` | 标题页识别「开始游戏」并点击 → 过场点「跳过」→ 等主界面（OCR 出现 启程/日常任务/仓库 等） |
| 领取邮件 | `tasks.claim_mail.ClaimMailTask` | 功能 → 信封(设计坐标 2150,1268) → 点「一键领取」→ 读 toast（无可领取/结果）→ ESC 返回 |
| 活动签到 | `tasks.event_signin.EventSigninTask` | 活动 → 左侧「上新签到」→ 扫描可领取按钮并点击 → 返回 |
| 日常任务领奖 | `tasks.daily_tasks.DailyTasksTask` | 点左侧「日常任务」卡片 → 扫描含“领取”且非“已领取”的按钮点击（最多8次、同位置无效即停）→ 返回 |
| 修身之路（自动战斗） | `tasks.hero_cultivation.HeroCultivationTask` | 日常【冒险】PvE → 成长 → 修身之路 → 选副本/最高未锁难度/最高可用倍数 → 快捷编队 → 自动战斗 → 退出结算并处理升级提示 |
| ObserveScreenTask | `tasks.observe.ObserveScreenTask` | 调试：仅截图 |

公共逻辑在 `tasks/common.py`：OCR 框定位、场景识别（title/hub/function/mail/activity/tasks）、`ensure_hub()`（逐级 ESC 回大厅，发送按键前确保游戏置前）、按 2560×1440 设计坐标缩放点击。

## 修身之路自动战斗（新）

### 软件里可设置的项（任务卡片设置）

`HeroCultivationTask` 的配置由 ok-script Qt 配置编辑器渲染，保存在 `configs\HeroCultivationTask.json`（首次运行用默认值）：

| 设置项 | 默认 | 说明 |
|---|---|---|
| 主战角色（下拉） | 冯宝宝 | 六名已识别角色：冯宝宝、如花（双头蛇）、张楚岚、诸葛青、张楚岚（绛宫雷）、夏禾 |
| 援助角色（多选） | 如花（双头蛇）、张楚岚 | 最多 2 名；重复/与主战相同自动忽略；超出 2 名记警告并取前两名 |
| 挑战目标（多选） | 异人经验 | 19 个副本全部可选；多选时按列表顺序循环，资源不足时自动跳过该目标 |
| 最大挑战次数 | 0 | **0 = 不限，自动刷到行动力耗尽**；也可设 1–200 作为本次上限 |

### 流程与识别点

1. `reset/run` 先收尾上一场：结算页 ESC 无效，会点右下角「退出」；若出现全屏 **「冒险等级提升 N · 点击继续」** 会识别并点一下中间继续。**若开始时还有未打完的战斗**：先按 ESC 打开战斗设置，点右下角「退出战斗」→ 弹窗「视为挑战失败，是否确认退出?」点「确认」，等结算后再退出回大厅。
2. 从大厅右下角**启程**进入冒险副本（OCR 定位「启程」，失败用实测坐标 2300,1325）。实测日常任务进度过半（如行动力 10/20）时同行的「立即前往」会点不动、完成后变「已完成」，所以运行时不依赖日常按钮；保留 `_find_daily_pve_button` 做 PvE/切磋行识别与回归。
3. 冒险地图 → 点右下角**成长图标**（不是只点文字）→ 右侧成长面板点「修身之路」。
4. 总览按 OCR 识别四个副本大类并进入：**基础材料**（异人经验、法器经验、佩玉经验、铜币 4 张卡）、**异人突破·金/木/水/火/土**、**法器突破·金/木/水/火/土**、**异人技能·金/木/水/火/土**（后三类各 5 张）。每次进入都重新 OCR 页面标题、识别目标卡片并点击；未知/漏识别直接报错，不盲点坐标。
5. **难度**：右上角下拉逐行识别「难度1..N」，用导出的锁图标模板 `difficulty_lock` 区分锁定行；取未锁定的最大数字，点击后回读顶部确认。
6. **奖励倍数**：右下角打开倍数弹窗，点界面自己的「一键最大」。行动力（左上 `xx/100`）是每次消耗；**行动特许**限制 x1 以上的倍数：有特许时自动取 `min(10, 可负担行动力, 可用特许)`，例如 19 行动力 + 8 张特许时取 x8，打完后特许归零；**没有特许时 max 会回到 x1，不消耗特许，之后逐场 x1 把剩余行动力刷完**。脚本读弹窗的实际倍率、行动力消耗、行动特许消耗并与顶部资源核对，不足则取消跳过。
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
- **纯后台实测（否）**：参考 `F:\ok-ww` 的公开说明与 ok-script 源码，ok-ww 的后台模式用 `PostMessageInteraction`。本机用该后端发消息时系统光标不动（前后均 2318,1281），但连续两次后台点击切换的是**真实光标当前悬停的「挑战」页签**（开→关），发送的任意坐标没有按窗口客户区命中；说明本游戏不按消息里的 lParam 坐标做 UI 点击。`PostMessage` 在当前《异人之下》不能实现全流程纯后台键鼠，因此运行任务时仍要用真实前台输入并占用指针键盘。若未来官方支持或换用 Windows 子会话隔离，再另测。

### 全局热键（参考 okww 语义）

- `F11`：**暂停/继续切换**。第一次按：立即松开当前按住的鼠标左键并挂起执行（加载、等待 OCR、战斗中均可暂停）；再按：恢复执行；若暂停发生在战斗中，会重新按住左键继续普攻。暂停期间不计入战斗/等待超时。
- `F12`：**只停止本次脚本任务，保留 ok-script GUI/运行时**。松开鼠标左键→置停止标志（若当前暂停则恢复执行线程以便它看到停止标志）→任务在下一个检查点退出战斗/菜单流程并回到大厅→方法返回、热键注销；不调用 `executor.stop()`，所以 GUI 窗口/运行时继续存在，可以改设置再次启动。取消一轮正在进行的 MCP `run_task` 也属于只停任务，MCP 服务仍在。
- 实测（MCP 运行中）：F11 在出战加载时暂停约21秒，恢复后战斗继续并胜利（活跃用时66.8秒），随后正常「再次挑战」进下一场；实机日志见 `logs\ok-script.log`（后台监听线程日志在应用主日志，不在 MCP 的 run.log）。F12 任务级停止由回归测试校验不会调用 `executor.stop()`；早先误做成关闭运行时的那版已改回。

### 模板与回归素材

- 原始全截图与标注：`ok_templates\`（`coco_annotations.json`）。角色头像 6 个：`avatar_fengbaobao`、`avatar_ruhua`、`avatar_zhangchulan`、`avatar_zhugeqing`、`avatar_zhangchulan_lei`、`avatar_xiahe`；锁图标：`difficulty_lock`。
- 导出资产：`assets\templates\`，由 `tools\build_templates.py` 调用 `CocoTemplateStore` + `FeatureSet.generate_templates` 生成，运行时不读手裁 PNG。
- 回归命令（项目根目录）：
  ```powershell
  .venv\Scripts\python.exe -m unittest tests.test_hero_cultivation -v
  ```
  当前共 **21 项全部通过**。覆盖：19 副本名齐全；配置别名/去重/2 援助上限；再次挑战资源判断；最大次数 0=不限；日常 PvE 行识别；冒险/总览场景；4 类页面全部 19 卡 OCR；难度锁模板 1–4 行；头像在名单变序时仍能定位并映射主战/援助；满编阵容头像+像素快速判定；战斗/成功/失败/设置页场景与资源 OCR；真实升级提示 OCR；弹窗解析；`keep_on_top` 开关；F11 暂停/恢复/松鼠标；F12 仅停止任务且不关闭运行时。

> 公开仓库只提交 `assets/templates/` 导出的7个小模板和代码；`ok_templates/` 原始全屏截图可能含个人游戏信息，继续由 `.gitignore` 排除，不推送到 GitHub。公开克隆若没有本地 `ok_templates/`，依赖这些原始截图的识别回归会自动 `skipped`；配置、解析、再次挑战资源、F11/F12 等纯逻辑测试仍会执行。原作者本地素材齐全时为上述21项全过。

### exe 启动器说明

- `ok-yrzx.exe` 与 `ok-yrzx-daily.exe` 是同一个用 .NET Framework `csc.exe` 编译的极薄启动器（源码在 `launcher/`，约 150KB，内嵌 `icons/icon.ico`），只负责用 `.venv\Scripts\pythonw.exe` 启动对应脚本并继承管理员权限，不打包 Python 运行时，所以**必须保留 `.venv` 和项目文件在同一目录**。
- 自己重新编译：
  ```powershell
  csc /target:winexe /win32icon:icons\icon.ico /win32manifest:launcher\app.manifest /r:System.dll /r:System.Windows.Forms.dll /out:ok-yrzx.exe launcher\Program.cs
  copy ok-yrzx.exe ok-yrzx-daily.exe
  ```

## 已实测（2026-12-18 晚 ~ 12-19 凌晨）

- [x] 环境：Python 3.12.13 + ok-script 3.0.28 + extras `[default,qt,ocr]` + `opencv-python-headless` + `onnxruntime`；OCR(onxxocr ppocrv6 small) 加载正常。
- [x] 捕获：2026-12-18 旧结论是 `BitBlt_RenderFull`（2560×1440），当时记录 WGC 不可用；**2026-12-19 12:11 复测已推翻该旧结论**：当前安装 WGC `connected=True`，首帧有效、40帧基准无失败，抓帧中位17.01ms vs BitBlt_RenderFull 64.22ms，因此配置已改为 WGC 优先并保留 BitBlt 回退。
- [x] 输入：`Pynput`（需管理员，真实前台键鼠，启用 keep_on_top 自动置前）。`PostMessage` 纯后台在本游戏实测无效（点击按真实光标命中，不按消息坐标）。
- [x] 直接运行 `YiRenZhiXia.exe` 不可行：Player.log 报 `RailNeedRestartAppForCheckingEnvironment return true!` 后退出，必须经 WeGame 启动。
- [x] WeGame 启动：最大化置前 → 右下角橙黄色「启动」按钮（物理坐标约 2348,1347，按颜色动态定位）→ 第一次点击可能只弹协议清单，自动重点最多 5 次 → 等 Unity 窗口 2560×1440 可见。
- [x] `EnterGameTask`：从标题页 OCR 点「开始游戏」(2357,1293) → 过场 OCR「跳过」(184,1359) → 进入主界面，约 14 秒。
- [x] `ClaimMailTask`：收件箱 5/99，点一键领取后 toast「当前无可领取邮件。」→ 返回主界面（今日邮件已领完）。
- [x] `EventSigninTask`：活动 → 上新签到页，今日第1/2天「已领取」、第3/4天「暂未开放」，扫描点击 0 次并正常返回。
- [x] `DailyTasksTask`：日常任务页 今日活跃度 100/100、奖励「已领取」、各任务行「已结束」，扫描无领取项并正常返回。
- [x] 原版 `DailyRoutineTask` 四步（进入/邮件/签到/日常领奖）曾整线通过；`run_daily.py` 无界面通过两次（旧版未含战斗）。新增修身之路已注册进整线，需重新跑整条时按新日志为准。
- [x] 最终版 WeGame 启动实测：第一次点击可能只触发悬浮协议清单，脚本自动第二次点击即成功拉起游戏（`logs/wegame_launch.log` 记录 `attempt 1 / attempt 2`，随后 `game ready window`）。

## 未验证 / 已知限制

- **“有奖可领”状态未实测**：账号今日活跃度奖励、签到 1/2 天、邮件均已领完。`_claim_visible`（含“领取”排除“已领取”，长度≤12 视为按钮）是通用写法，等次日重置后要对照真实按钮文案/位置验证；可能需要补 `立即领取`/`领取奖励` 等或改模板匹配。
- 修身之路已做 PvE 自动战斗；切磋/天下会武等 PvP 公平竞技未做（日常切磋行会被明确跳过）。
- 角色头像模板/软件下拉目前覆盖参考账号六名已拥有角色（冯宝宝、如花（双头蛇）、张楚岚、诸葛青、张楚岚（绛宫雷）、夏禾）；新角色需在 `ok_templates` 加标注并重导模板/更新 `AVATAR_FEATURES`。
- 最高未锁难度逻辑与锁图标模板已用难度1–4菜单验证；当前账号仅难度1未锁，高难度战斗强度未实测，若失败会报错停止。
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
