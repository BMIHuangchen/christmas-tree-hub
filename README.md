# 圣诞树合集 · 公开站点（christmas-tree-hub）

把网络上收集的互动圣诞树作品聚到一个页面：**别人的站更新什么，这里跟着更新；自己家的作品也能加进来。**

- 在线站点：https://bmihuangchen.github.io/christmas-tree-hub/
- 目录数据源：[圣诞树大王 tree.carlive.xin](https://tree.carlive.xin/) 的公开 `/api/entry` + GitHub API 元数据
- 每天北京时间 06:00 自动同步（也可在 Actions 页手动运行）
- **本仓库只放站点、目录与链接，不放任何作品源码**；作品代码快照全部在私有备份仓库（见下）

## 两个仓库的分工（都是你自己账号 BMIHuangchen 下的）

| 仓库 | 可见性 | 放什么 | 用途 |
|---|---|---|---|
| `christmas-tree-hub`（本仓库） | 公开（所有人可看） | 站点（`site/`）+ 目录数据（11 棵的名称/封面/作者/仓库链接/演示地址）+ 同步脚本 | 对外展示、别人访问 |
| [`christmas-tree-archive`](https://github.com/BMIHuangchen/christmas-tree-archive) | **私有（只有你能看）** | **全部 11 个作品的完整代码快照** + `MANIFEST.json` 总账 | 个人留档，防作者删库 |

- 作者（wdaaaa、zwxll 等）的仓库永远归作者；本仓库只是收录目录与链接。
- 私有备份仓库每天北京时间 06:20 自动跑：**上游更新 → 覆盖成新版（旧版在 git 历史里能翻回）；上游删库 / 清空 → 保留最后一次快照，绝不跟着删**；状态看该仓库 `MANIFEST.json`（`reachable` / `snapshot` / `inSource`）。
- 本机不再常驻保存归档副本（2026-12-19 已清理 `backup-zone/`，省 282MB）；每日自动同步全在 GitHub 云端 Actions，**不经过本机**；需要本地查看时按需克隆：`git clone git@github.com:BMIHuangchen/christmas-tree-archive.git`。
- 命名规则：**`-hub` = 公开门面（只站+目录+链接），`-archive` = 私有归档（全部原始内容）**；完整规范见 `reports/合集与归档仓库规范.md`。

## 这个仓库和普通 fork 的区别

| | 做法 | 适合 |
|---|---|---|
| 普通 fork | 每个上游仓库在账号下复制一份完整历史，手动/脚本点 Sync fork | 你要改它的代码、提 PR |
| **本仓库** | 一个仓库只放目录 + 站点，Actions 定时发现来源站/上游的新变化 | 不想 fork 一堆仓库，只想一个地方看全 |
| **私有备份仓库** | 一个私有仓库存全部 11 份完整代码，每天比对上游 | 防删库留档，不公开分发 |

## 目录结构

```
site/                    可直接部署的静态站（手机 / 电脑 / 车机都能开）
  index.html app.js style.css
  data.js                由同步脚本生成的目录数据（别手改）
  data/trees.json        同一份数据的机器可读版
  covers/                作品封面（从来源站下载，之后复用）
scripts/
  sync_catalog.py        拉 tree.carlive.xin 公开目录 + GitHub 元数据 + 本地作品 → 生成 site 数据
  check_site.py          交付自检（字段 / 封面 / 链接；并检查公开仓库没混进代码目录）
  catalog_override.json  人工确认的 作品→仓库 / 演示地址 映射
  local_trees.json       「自己家」的作品加在这里
tests/test_sync.py       纯函数单元测试
.github/workflows/sync-and-deploy.yml   每日同步 + 自测 + 部署 Pages
reports/                 调研与同步机制说明
```

## 怎么加「自己家」的作品

编辑 `scripts/local_trees.json`，在 `trees` 数组里加一项，然后 commit & push（Action 会自动合并并重新部署）：

```json
{
  "name": "我家的圣诞树",
  "author": "BMIHuangchen",
  "repo": "BMIHuangchen/my-christmas-tree",
  "demo": "https://bmihuangchen.github.io/my-christmas-tree/",
  "coverUrl": "https://.../cover.webp",
  "features": { "gestures": true, "photos": false, "styling": true }
}
```

也可以本地跑一遍再提交：

```bash
python3 scripts/sync_catalog.py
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
- **本仓库的 Actions cron**：每天检测目录变化，有变化才 commit（幂等、不空跑提交）；
- **git submodule**：只存上游 URL + commit 指针，不复制代码（另一种「不搬运代码」的轻量方案）；
- **git subtree / 整仓镜像**：会把上游历史或代码并进自己仓库，体积大；
- **Watch**：只发通知，不动代码。

细节、对比表和托管选型见 `reports/圣诞树合集站_调研与同步机制.md`。

## 许可与致谢

- 本仓库只做目录收录与链接聚合，**所有作品的著作权归原作者**；仓库内不存放作品源码。
- 作品代码仅在私有备份仓库留档（仅供个人防删库使用，不公开分发）；原项目的 LICENSE 与声明跟随各自快照保存。
- 目录来源：[tree.carlive.xin](https://tree.carlive.xin/)（圣诞树大王）；发现侵权或不想被收录，开 Issue 即删。
