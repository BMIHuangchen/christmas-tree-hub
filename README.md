# 圣诞树合集 · GitHub 专区 + 静态合集站

把网络上收集的互动圣诞树作品聚到一个页面：**别人的站更新什么，这里跟着更新；自己家的作品也能加进来。**

- 在线站点：`https://bihuangchen.github.io/christmas-tree-hub/`（首次推送后由 Actions 自动发布）
- 目录数据源：[圣诞树大王 tree.carlive.xin](https://tree.carlive.xin/) 的公开 `/api/entry` + GitHub API 元数据
- 每天北京时间 06:00 自动同步（也可在 Actions 页手动运行）

## 这个仓库是什么（和 fork 的区别）

| | 做法 | 适合 |
|---|---|---|
| 普通 fork | 每个上游仓库在账号下复制一份完整历史，手动/脚本点 Sync fork | 你要改它的代码、提 PR |
| **本仓库（专区）** | **一个仓库**里放全部作品的目录 +（仅许可允许的）代码快照；Actions 定时拉上游更新 | 不想 fork 一堆仓库，只想一个地方看全、随时更新 |

同步规则（防版权风险）：

- **MIT / Apache-2.0** → `projects/<owner>__<repo>/` 保存最新代码快照（属性见每家的 `UPSTREAM.json`，许可证与版权归原作者）。
- **无许可证 / 自定义非商用许可** → 公开仓库只跟踪仓库链接与最新 commit（`zone/STATUS.md`），**不公开搬运代码**。未声明许可证的仓库默认保留所有权利。
- 所有作品都列出作者 GitHub 与（若在线）演示地址，点卡片即可访问原作。

## 两个仓库的分工（都是你自己账号下的）

| 仓库 | 可见性 | 放什么 | 用途 |
|---|---|---|---|
| `christmas-tree-hub`（本仓库） | 公开（所有人可看） | 站点 + 目录数据 + 5 个 MIT/Apache 许可作品的快照 | 对外展示、别人访问 |
| [`christmas-tree-hub-backup`](https://github.com/BMIHuangchen/christmas-tree-hub-backup) | **私有（只有你能看）** | **全部 11 个作品的完整代码快照** | 个人留档，防作者删库 |

- 公开仓库必须公开：免费账号的 GitHub Pages 只能从公开仓库发布；作者的仓库仍然归作者，这里只是「抄了一份目录/快照」。
- 私有备份仓库每天北京时间 06:20 自动跑：**上游更新 → 覆盖成新版（旧版在 git 历史里能翻回）；上游删库 / 清空 → 保留最后一次快照，绝不跟着删**；状态看该仓库 `MANIFEST.json`（`reachable` / `snapshot` / `inSource`）。
- 本地 `backup-zone/` 是私有备份仓库的工作副本（已在本仓库 `.gitignore` 里忽略，别混着提交）。

## 目录结构

```
site/                    可直接部署的静态站（手机 / 电脑 / 车机都能开）
  index.html app.js style.css
  data.js                由同步脚本生成的目录数据（别手改）
  data/trees.json        同一份数据的机器可读版
  covers/                作品封面（从来源站下载，之后复用）
scripts/
  sync_catalog.py        拉 tree.carlive.xin 公开目录 + GitHub 元数据 + 本地作品 → 生成 site 数据
  sync_zone.py           按许可证把上游代码快照到 projects/，并生成 zone/STATUS.md
  check_site.py          交付自检（字段 / 封面 / 链接 / 搬运许可证合规）
  catalog_override.json  人工确认的 作品→仓库 / 演示地址 映射
  local_trees.json       「自己家」的作品加在这里
zone/STATUS.md           专区同步状态表（自动生成）
projects/                许可允许的作品代码快照（自动生成，别手改）
tests/test_sync.py       纯函数单元测试
.github/workflows/sync-and-deploy.yml   每日同步 + 自测 + 部署 Pages
```

## 怎么加「自己家」的作品

编辑 `scripts/local_trees.json`，在 `trees` 数组里加一项，然后 commit & push（Action 会自动合并并重新部署）：

```json
{
  "name": "我家的圣诞树",
  "author": "BMIHuangchen",
  "repo": "BMIHuangchen/my-christmas-tree",
  "demo": "https://bihuangchen.github.io/my-christmas-tree/",
  "coverUrl": "https://.../cover.webp",
  "features": { "gestures": true, "photos": false, "styling": true }
}
```

也可以本地跑一遍再提交：

```bash
python3 scripts/sync_catalog.py
python3 scripts/sync_zone.py
python3 scripts/check_site.py
```

## 本地预览

```bash
cd site && python3 -m http.server 8080
# 打开 http://127.0.0.1:8080/
```

（页面读同目录 `data.js`，直接双击 `site/index.html` 也能看。）

## 同步机制（为什么是「定时 Actions」）

GitHub 没有「别人仓库更新 → 自动流进我的仓库」的原生机制。所有自动同步都是**定时任务 / 轮询**：

- **Fork + Sync fork**：手动按钮，或 Action 里调 `POST /repos/{owner}/{repo}/merge-upstream`；
- **本仓库的 Actions cron**：每天检测目录变化与上游 commit，有变化才 commit（幂等、不空跑提交）；
- **git submodule**：只存上游 URL + commit 指针，不复制代码（另一种「不搬运代码」的轻量方案）；
- **git subtree / 整仓镜像**：会把上游历史或代码并进自己仓库，体积大；
- **Watch**：只发通知，不动代码。

细节、对比表和托管选型见 `reports/圣诞树合集站_调研与同步机制.md`。

## 许可与致谢

- 本站与专区只做目录收录与链接聚合，**所有作品的著作权归原作者**；
- 代码快照仅针对 MIT / Apache-2.0 仓库，保留原作者许可证与声明（见各家 `UPSTREAM.json` 与 `LICENSE`）；
- 目录来源：[tree.carlive.xin](https://tree.carlive.xin/)（圣诞树大王）；发现侵权或不想被收录，开 Issue 即删。
