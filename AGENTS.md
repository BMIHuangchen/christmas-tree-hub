# AGENTS.md — 圣诞树合集项目

## 项目目标

1. 复刻并持续同步 `https://tree.carlive.xin/`（圣诞树大王）的互动圣诞树目录，做成自己的静态站 `site/`（公开仓库）；
2. **公开仓库不放任何作品源码**：只放站点 + 目录（名称/封面/作者/仓库链接/演示地址/许可证元数据）；
3. 作品代码快照统一在**私有归档仓库** `christmas-tree-archive`（私有；本机不常驻副本，需要时再 clone）；
4. 「自己家」的作品通过 `scripts/local_trees.json` 加入站点。

## 目录职责

- `site/`：纯静态站（无框架、无 CDN、手机优先）。数据来自 `site/data.js`，由脚本生成，不手改。
- `scripts/sync_catalog.py`：拉来源站 `/api/entry` + GitHub API（星数/许可证/默认分支/最新提交）+ 本地作品 → 写 `site/data/trees.json`、`site/data.js`，下载封面到 `site/covers/`。来源站失败时**保留旧数据并退出 1**，不许覆盖成空目录。
- `scripts/check_site.py`：交付自检（JSON/封面/链接；并检查公开仓库根目录下**不得出现 `projects/` 或 `zone/`**）。
- `scripts/catalog_override.json`：`名称|作者` → 仓库/演示地址的人工映射；新作品没命中时按作者 GitHub 仓库关键词自动匹配，匹配不到就只显示作者主页。
- `tests/test_sync.py`：纯函数单测（仅目录逻辑；备份逻辑在私有归档仓库的 `backup.py`）。
- `.github/workflows/sync-and-deploy.yml`：每日 06:00（北京时间）+ 手动触发：单测 → 同步目录 → 自检 → 有变化才 commit → 部署 Pages。**没有代码同步步骤**；全在 GitHub 云端运行，不经过本机。
- 私有归档仓库 `christmas-tree-archive`（**不在本工作区常驻**，2026-12-19 已清理本机 `backup-zone/`）：`backup.py` 把全部 11 个仓库拉到 `projects/`，`MANIFEST.json` 总账，每日 06:20 Action；删库保留旧快照、清空拒绝覆盖。本机要看时再 `git clone git@github.com:BMIHuangchen/christmas-tree-archive.git`。
- `reports/`：调研与方案说明（含 2026-12-19 07:05 结构变更说明）。

## 硬规则

- 命名规则：`<主题>-hub` = 公开门面（只放站+目录+链接），`<主题>-archive` = 私有归档（全部源码/原文，只增不改）；完整规范见 `reports/合集与归档仓库规范.md`。
- 公开仓库版本里**严禁**出现 `projects/`、`zone/`、任何作品源码文件；搬运脚本只存在于私有归档仓库侧。
- 不改 `scripts/sync_catalog.py` 的来源接口语义：只读公开 `/api/entry`，不碰其 `/api/click`（需要站点登记）。
- 不把 `.workbuddy/` 提交进仓库（已在 `.gitignore`）。
- 改完脚本必须跑：`python3 -m unittest discover -s tests -v && python3 scripts/check_site.py`。
- 本机为 macOS + 系统 Python 3.9（无 `gh`），HTTP 请求一律显式禁用代理；GitHub 写通道走 SSH（`git@github.com:BMIHuangchen/...`）。
- **push 前先 `git fetch origin && git pull --rebase origin main`**：Actions 每天会提交同步结果，直接 push 会被 non-fast-forward 拒。
- `curl https://github.com/...` 直连会卡住（不带 `--max-time` 能挂 2 分钟）；探仓库用 API 或 `git ls-remote`。

## 常用命令

```bash
cd "/Users/Admin/AI claw/workbuddy/shengdanshu-project-shouji"
python3 -m unittest discover -s tests -v
python3 scripts/sync_catalog.py
python3 scripts/check_site.py
cd site && python3 -m http.server 8080
# 需要本地查看归档代码时再按需拉（平时不常驻）：
# git clone git@github.com:BMIHuangchen/christmas-tree-archive.git
```
