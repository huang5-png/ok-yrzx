# 更新日志

## v0.8.0 — 16:9 多分辨率、三级关卡下拉、切磋自动切冒险与点击稳定性（2026-12-20）

- **修复反馈的“鼠标能放上去但点击不生效”**：反馈日志来自 v0.7.1 安装包，可见 `Pynput.left.click` 已发出但界面连续不变化；同时日志暴露出旧版只有修身任务开启 `keep_on_top`。`tasks/common.py` 统一将点击按压下限提高到 **80ms**（`CLICK_DOWN_TIME = 0.08`，直接 `self.click()` 也生效），`_tap`/`_tap_box`/`_scroll` 前主动 `ensure_in_front` 将游戏置前；`ensure_hub`、`EnterGameTask`、`DailyRoutineTask` 统一启用 `Pynput keep_on_top`，避免 GUI 在前台时点击被漏掉。
- **修复切磋模式下的两个实机边界问题**：① 大厅出现「冒险历程进行中」提示气泡时，不再把气泡误当「冒险」点击目标；左右模式标签改为精确文本且按与「切磋」同一行筛选。② 切磋模式主按钮为「对决」且日常卡片显示「今日活跃度(0/100)」时，大厅不再被误判成日常任务页，`ensure_hub()` 可正常自动切冒险并返回。
- **大厅右下角「切磋」自动切「冒险」**：`tasks/common.py` 新增 `hub_mode_from_boxes` / `hub_toggle_click_targets` / `YirenTask.ensure_adventure_mode`。识别以主按钮文案为主（「对决/对决新」=切磋，「启程」=冒险）；OCR 漏按钮时用右下角「切磋」标签金色/灰白像素比例兜底，并用固定右侧标签区域防 OCR 漏字。切磋模式点击顺序为『冒险』选项 → 阴阳切换按钮中心 →『切磋』选项，每次点击后回读验证；三次仍为切磋则报错停止，绝不继续点对决误入 PvP。已接入 `ensure_hub()`、`HeroCultivationTask._recover_to_hub()`、`EnterGameTask` 与 `DailyRoutineTask`（一条龙开始若已在大厅立即切换）。用户提供的切磋模式真实截图回归（含六档分辨率重采样）、模式判定/金色兜底/点击顺序/重试/失败保护及一条龙调用测试全部通过。
- **修身/研武任务设置改为三级联动下拉**：`HeroCultivationTask` 不再使用「挑战目标」多选列表，改为先选「挑战道路」（修身之路/研武之路），再选对应「大类」（修身：基础材料/异人突破/法器突破/异人技能；研武：五行研武），最后选「具体关卡」（各大类对应关卡或五行研武之一）。通过 ok-script `sub_configs` 只显示当前道路/大类对应的第三个下拉框，选项共覆盖原 24 个副本；运行时校验大类与关卡归属，非法/跨大类配置直接报错。旧版 `挑战目标` 配置首次加载自动迁移为三级字段并保留首个有效目标（多选只保留第一个，写入日志提示）。配置字段可见性、24 目标映射、非法组合拦截与迁移测试全部通过。
- **16:9 多分辨率适配（参考 ok-ww）**：`config.py` 新增 `supported_resolution`（`ratio: 16:9`、最低 1280×720、自动调整档位 2560×1440/1920×1080/1600×900/1280×720）；`tasks/common.py` 使用 ok-script `adjust_coordinates` 右/下边缘锚点换算点击、滚动与 OCR 框比较阈值；邮件/活动/赛季入口、研武轮盘滚动、编队角色间距、难度锁 ROI 等残留的 1440p 原始像素全部改为随当前帧缩放。命名模板继续由 `generate_templates` 导出、ok-script `FeatureSet` 按当前帧自动重采样，锁图标阈值调为 0.88。新增 1280×720、1366×768、1600×900、1920×1080、2560×1440、3840×2160 六档真实截图重采样回归与空白帧负例。实机仍以 2560×1440 为基线，其他分辨率属离线验证。
- 新增面向普通用户的 `docs/用户使用指南.md`：覆盖 v0.7.1 安装包选择、首次启动、抓帧/交互选择、GUI任务、修身研武配置、一键日常、全局热键、Mirror酱CDK、日志反馈与常见问题；README顶部加入醒目入口。

**验证汇总**：完整离线回归 **46 项全部通过**。Windows 2560×1440 实机已验证：v0.8.0 开发运行时 80ms 点击从标题页进入大厅、点右上「功能」打开功能页、切磋↔冒险切换与 `_recover_to_hub()` 自动回切；三级下拉实机到达「金行研武」「土行研武」详情与「异人技能·火」卡片选中页（未点进入/挑战，未消耗资源）。

## v0.7.1 — 修复 Mirror酱应用内更新源（2026-12-19）

- **修复 `8001 resource not found`**：`pyappify.yml` 的 MirrorChyan 更新源补齐 `os: "win"`。打包内 pyappify 1.0.29 只会发送配置中显式声明的平台字段；省略 os 时 CDK 校验请求缺少平台参数，现与 Mirror 已上传的 Windows ZIP 资源匹配。
- v0.7.0 的网页下载仍可用，但应用内 Mirror 源查询存在该缺陷，推荐升级 v0.7.1；本版本重新由官方 PyAppify Action 构建全部安装/便携包。

## v0.7.0 — PyAppify 安装版与 Mirror酱应用内更新（2026-12-19）

- **升级 ok-script 3.0.28 → 3.0.29**：包含避免更新/捕获丢失时重复启动 Windows 游戏、校验 WebRTC/CDP 视口、UI日志订阅失败不影响文件日志等上游修复；31项回归全部通过。
- **官方 PyAppify 构建流水线**：新增 `.github/workflows/pyappify_build.yml`，使用 `ok-oldking/pyappify-action@v2.0.1` 按 `pyappify.yml` 生成安装包、HTTP更新安装包、完整便携ZIP、更新清单，并创建 GitHub Release 后自动触发 MirrorChyan 上传/日志同步。
- **应用内 Mirror酱更新源可用**：官方 RID `mirrorchyan_rid: "ok-yrzx"`；PyAppify 启动器运行时 ok-script 在 GUI「关于」页显示 Mirror酱 CD-KEY/更新源设置，Mirror 优先、GitHub 回退。旧 v0.6.0 PyInstaller 便携包不具备应用内更新，继续仅作为历史版本。**注意：v0.7.0 初版源配置遗漏 `os: "win"` 会导致8001，已由 v0.7.1 修复，请使用 v0.7.1。**
- **删除不可用交互方式**：GUI交互列表从 `Pynput/PyDirect/ForegroundPostMessage/PostMessage/Genshin` 缩减为 `Pynput/PyDirect`；PostMessage 实测不能命中指定坐标，ForegroundPostMessage 会移动真实光标/BlockInput并卡死，Genshin 未适配。
- **Release 说明按版本独立**：`release_notes/vX.Y.Z.md` 只写当前版本更新，不把 CHANGELOG 历史全文塞入 Release；v0.6.0、v0.5.0 也已在线清理。
- MirrorChyan 官方上传 PR #2 已合并；README 与 Release 底部提供可选 Mirror酱高速下载链接，GitHub Releases 仍免费提供。

## v0.6.0 — 独立便携版（2026-12-19）

- **完整自包含 Windows x64 GUI 便携包**：`ok-yrzx-v0.6.0-win64-portable.zip` 内含 PyInstaller one-dir（Python 3.12、ok-script 3.0.28、PySide6、OpenCV、ONNX Runtime、onnxocr 模型、模板资源）。用户下载解压后直接双击 `ok-yrzx.exe`，不需要 Python/.venv/pip；首次运行自动请求管理员权限，配置/日志/截图位于解压目录。
- 冻结构建保持源码开发模式不变：`config.py`/`start_gui.py` 增加 frozen 路径与自身 EXE 提权兼容；包内可见 `使用说明.txt` 与免责声明。
- 一键日常顺序调整：进入游戏 → 邮件领取 → 修身/研武自动战斗 → 活动签到 → 日常任务领奖 → 赛季通行证领奖。战斗后领取日常/通行证，可纳入刚获得的资源与活跃度；签到继续保留。
- 新增社区群 `ok-yrzx交流群`（1140866837），`community_links.yml` 与 README 二维码/邀请链接已配置，可随 ok-script.com 官网 Community 收录生效。
- 新增 ffmpeg 演示录屏工具 `record-screen.cmd` / `tools/record_ffmpeg.ps1`：F10全局开始/停止、NVENC优先且可回退x264、30/60fps、定时录制、输出到忽略的`captures/`。

## v0.5.0 — 首个公开测试版（2026-12-19）

这是 `ok-yrzx` 的首个 GitHub Pre-release，用于收集真实使用反馈。请先阅读 [DISCLAIMER.md](DISCLAIMER.md)。

### 新增与改进

- 基于 ok-script 3.0.28 的《异人之下》PC 端日常自动化，WGC 优先截图、自动回退 BitBlt，Pynput 真实键鼠。
- 修身之路：4 大类 19 个副本 OCR 识别、最高未锁难度、真实奖励倍数/费用核对、快捷编队与角色头像模板、自动连击、再次挑战直至资源不足。
- 研武之路：金/木/水/火/土五行 5 个副本（合计 24 个目标），横向滚动识别，难度 1–4 锁图标识别；费用按弹窗 OCR（x1..x5=行动力3/6/9/12/15、凭证0/2/3/4/5）。
- 奖励倍数策略：`自动最高可用` 或 `仅 x1`；与最大挑战次数独立。
- 日常领奖：今日活跃度 100 奖励领取及连续「恭喜获得…点击继续」弹窗自动关闭。
- 赛季通行证：大厅赛季1→特辑→一键领取→关闭弹窗→返回主界面；已领取/无按钮时安全跳过。
- 任务内 F11 暂停/继续、F12 仅停止当前任务（保留 ok-script GUI/运行时，不关闭应用）。
- 启动器：v0.5.0仅提供 `ok-yrzx.exe`（GUI，带管理员清单）；不再附带一键日常 EXE，开发者仍可用 `run_daily.py` 无界面运行。

### 已知限制

- 仅在一台 Windows 11 / 2560×1440 全屏 / 管理员环境的账号上验证；其他分辨率、无边框/窗口模式、输入法或系统版本未保证。
- 研武之路已验证菜单、五行详情、难度、倍数费用等；尚未公开实跑完整研武战斗，战斗沿用修身流程。
- 赛季通行证完整领取已人工验证，任务已实跑“已领取跳过”；日常整线的最新全部步骤仍需更多整线运行与社区反馈。
- 输入仍是前台真实键鼠；`PostMessage` 与 `ForegroundPostMessage` 在本游戏实测不可用于纯后台，不支持不占用键鼠的后台挂机。
- 游戏更新可能改变 UI/OCR 文案，维护者不保证持续可用。详见 [README](README.md) 和免责声明。

### 下载说明

- `ok-yrzx.exe` 是**GUI 薄启动器**，必须与源码目录及已安装依赖的 `.venv` 放在一起；仅下载 EXE 不能独立运行。
- 推荐下载 `ok-yrzx-0.5.0.zip` 或克隆仓库，按 README 安装 Python 3.12 / requirements，再双击启动器。
