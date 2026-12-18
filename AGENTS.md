# AGENTS.md — 圣诞树合集项目

## 项目目标

1. 复刻并持续同步 `https://tree.carlive.xin/`（圣诞树大王）的互动圣诞树合集，做成自己的静态站 `site/`；
2. 在 GitHub 用**一个专区仓库**管理全部作品：目录自动同步 + 许可允许的代码快照，不 fork 一堆仓库；
3. 「自己家」的作品通过 `scripts/local_trees.json` 加入。

## 目录职责

- `site/`：纯静态站（无框架、无 CDN、手机优先）。数据来自 `site/data.js`，由脚本生成，不手改。
- `scripts/sync_catalog.py`：拉来源站 `/api/entry` + GitHub API（星数/许可证/默认分支/最新提交）+ 本地作品 → 写 `site/data/trees.json`、`site/data.js`，下载封面到 `site/covers/`。来源站失败时**保留旧数据并退出 1**，不许覆盖成空目录。
- `scripts/sync_zone.py`：仅对 `syncMode == "vendor"`（许可证 MIT / Apache-2.0）的仓库，按最新 commit 下载 codeload tar.gz 解压到 `projects/<owner>__<repo>/`（带 `UPSTREAM.json`）；其余只跟踪链接，生成 `zone/STATUS.md`。幂等：commit 没变跳过。
- `scripts/check_site.py`：交付自检（JSON/封面/链接/搬运许可证合规）。
- `scripts/catalog_override.json`：`名称|作者` → 仓库/演示地址的人工映射；新作品没命中时按作者 GitHub 仓库关键词自动匹配，匹配不到就只显示作者主页。
- `tests/test_sync.py`：纯函数单测。
- `.github/workflows/sync-and-deploy.yml`：每日 06:00（北京时间）+ 手动触发：单测 → 同步目录 → 同步专区 → 自检 → 有变化才 commit → 部署 Pages。
- `reports/`：调研与方案说明。

## 硬规则

- 许可证白名单只认 `MIT`、`Apache-2.0`（大小写无关比较）。`NONE` / `NOASSERTION` / 其它一律 `track`，不搬运代码。
- 不改 `scripts/sync_catalog.py` 的来源接口语义：只读公开 `/api/entry`，不碰其 `/api/click`（需要站点登记）。
- 不把 `.workbuddy/` 提交进仓库（已在 `.gitignore`）。
- 改完脚本必须跑：`python3 -m unittest discover -s tests -v && python3 scripts/sync_catalog.py && python3 scripts/sync_zone.py && python3 scripts/check_site.py`。
- 本机为 macOS + 系统 Python 3.9（无 `gh`），HTTP 请求一律显式禁用代理；GitHub 写通道走 SSH（`git@github.com:BMIHuangchen/...`）。

## 常用命令

```bash
cd /Users/Admin/AI\ claw/workbuddy/shengdanshu-project-shouji
python3 -m unittest discover -s tests -v
python3 scripts/sync_catalog.py
python3 scripts/sync_zone.py
python3 scripts/check_site.py
cd site && python3 -m http.server 8080
```
