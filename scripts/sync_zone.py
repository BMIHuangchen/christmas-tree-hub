#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同步 GitHub 专区：把许可允许的作品代码快照拉到 projects/，并生成 zone/STATUS.md。

规则（防版权风险）：
- 只有许可证是 MIT / Apache-2.0 的仓库才搬运源码快照到 projects/；
- 其它（无许可证 / 自定义非商用许可）只做「链接 + 上游提交跟踪」，不搬运代码。
- 重复跑是幂等的：上游 commit 没变就跳过，不会重复提交。
"""
from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import tarfile
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_FILE = ROOT / "site" / "data" / "trees.json"
PROJECTS_DIR = ROOT / "projects"
ZONE_DIR = ROOT / "zone"
TZ = timezone(timedelta(hours=8))
ALLOW_VENDOR = {"mit", "apache-2.0"}
USER_AGENT = "christmas-tree-hub-sync/1.0 (+https://github.com/BMIHuangchen)"


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def download(url: str, timeout: int = 240, retries: int = 2) -> bytes:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with opener.open(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
    assert last is not None
    raise last


def safe_extract_tarball(raw: bytes, dest: Path) -> int:
    """解压 GitHub codeload 的 tar.gz：剥掉首层目录，跳过软链接/越界路径。返回写入文件数。"""
    count = 0
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as tf:
        for member in tf.getmembers():
            parts = [p for p in member.name.split("/") if p not in ("", ".")]
            if len(parts) < 2:
                continue  # 顶层目录本身
            rel_parts = parts[1:]
            if ".." in rel_parts:
                continue
            if member.isdir():
                (dest.joinpath(*rel_parts)).mkdir(parents=True, exist_ok=True)
                continue
            if not member.isfile():
                continue  # 跳过软链接、设备文件等
            target = dest.joinpath(*rel_parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            src = tf.extractfile(member)
            if src is None:
                continue
            with open(target, "wb") as fh:
                shutil.copyfileobj(src, fh)
            count += 1
    return count


def project_dir_name(repo: str) -> str:
    return repo.replace("/", "__")


def vendor_one(tree: dict, force: bool = False) -> str:
    """搬运一个仓库的快照。返回 updated / unchanged / skipped。"""
    repo = tree.get("repo")
    license_id = (tree.get("license") or "NONE").strip()
    if not repo:
        return "skipped"
    if license_id.lower() not in ALLOW_VENDOR:
        return "skipped"
    sha = (tree.get("upstream") or {}).get("sha")
    if not sha:
        return "skipped"
    dest = PROJECTS_DIR / project_dir_name(repo)
    marker = dest / "UPSTREAM.json"
    if marker.exists() and not force:
        try:
            old = json.loads(marker.read_text("utf-8"))
            if old.get("sha") == sha and (dest / "index.html").exists():
                return "unchanged"
        except Exception:  # noqa: BLE001
            pass
    url = "https://codeload.github.com/%s/tar.gz/%s" % (repo, sha)
    raw = download(url)
    tmp = PROJECTS_DIR / (".tmp-" + project_dir_name(repo))
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    file_count = safe_extract_tarball(raw, tmp)
    if file_count == 0:
        shutil.rmtree(tmp)
        raise RuntimeError("解压后没有文件：" + repo)
    meta = {
        "repo": repo,
        "sha": sha,
        "branch": (tree.get("upstream") or {}).get("branch"),
        "license": license_id,
        "sourceUrl": "https://github.com/" + repo,
        "importedAt": now_iso(),
        "fileCount": file_count,
    }
    (tmp / "UPSTREAM.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", "utf-8")
    if dest.exists():
        shutil.rmtree(dest)
    tmp.rename(dest)
    return "updated"


def snapshot_status(tree: dict) -> str:
    repo = tree.get("repo")
    if not repo:
        return "—"
    if tree.get("syncMode") != "vendor":
        return "仅跟踪"
    marker = PROJECTS_DIR / project_dir_name(repo) / "UPSTREAM.json"
    if not marker.exists():
        return "待同步"
    try:
        old = json.loads(marker.read_text("utf-8"))
    except Exception:  # noqa: BLE001
        return "待同步"
    sha = (tree.get("upstream") or {}).get("sha")
    return "已快照" if old.get("sha") == sha else "待同步"


def render_status(doc: dict) -> str:
    trees = doc.get("trees") or []
    summary = doc.get("summary") or {}
    lines = [
        "# 专区同步状态",
        "",
        "> 由 `scripts/sync_zone.py` 自动生成，不要手改。最近目录同步：%s" % doc.get("syncedAt", "-"),
        "",
        "- 收录 **%d** 棵：可搬运源码（MIT / Apache-2.0）**%d** 棵，仅跟踪链接 **%d** 棵"
        % (summary.get("total", 0), summary.get("vendorable", 0), summary.get("trackOnly", 0)),
        "",
        "| 作品 | 作者 | 上游仓库 | 许可证 | 同步方式 | 上游提交 | 快照状态 |",
        "|---|---|---|---|---|---|---|",
    ]
    for tree in trees:
        repo = tree.get("repo")
        repo_cell = "[%s](https://github.com/%s)" % (repo, repo) if repo else "未识别"
        sha = ((tree.get("upstream") or {}).get("sha") or "")[:7] or "-"
        mode = "搬运快照" if tree.get("syncMode") == "vendor" else "仅跟踪"
        lines.append("| %s | %s | %s | %s | %s | `%s` | %s |" % (
            tree.get("name", ""), tree.get("author", ""), repo_cell,
            tree.get("license") or "NONE", mode, sha, snapshot_status(tree),
        ))
    lines.append("")
    lines.append("同步方式说明：**搬运快照** = 许可允许，Action 每日把上游最新代码解压进 `projects/`；**仅跟踪** = 未授权搬运，只记录仓库链接与最新提交（未注明许可证的仓库默认保留所有权利）。")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", default="", help="只同步名字/仓库包含该子串的作品（调试用）")
    parser.add_argument("--force", action="store_true", help="即使 commit 没变也重新解压")
    args = parser.parse_args()

    if not CATALOG_FILE.exists():
        print("[zone] 缺少 site/data/trees.json，请先跑 scripts/sync_catalog.py")
        return 1
    doc = json.loads(CATALOG_FILE.read_text("utf-8"))
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    ZONE_DIR.mkdir(parents=True, exist_ok=True)

    updated, unchanged, skipped, failed = [], [], [], []
    for tree in doc.get("trees") or []:
        repo = tree.get("repo") or ""
        if args.only and args.only.lower() not in (repo + " " + tree.get("name", "")).lower():
            continue
        if not repo:
            continue
        mode = tree.get("syncMode")
        if mode != "vendor":
            skipped.append("%s（仅跟踪：%s）" % (tree.get("name"), tree.get("license") or "NONE"))
            continue
        try:
            result = vendor_one(tree, force=args.force)
        except Exception as exc:  # noqa: BLE001
            failed.append("%s（%s）" % (repo, exc))
            print("[zone] ✗ 快照失败 %s: %s" % (repo, exc))
            continue
        if result == "updated":
            updated.append(repo)
            print("[zone] ✓ 已快照 %s @ %s" % (repo, ((tree.get("upstream") or {}).get("sha") or "")[:7]))
        elif result == "unchanged":
            unchanged.append(repo)
        else:
            skipped.append("%s（%s）" % (repo, tree.get("license") or "NONE"))

    if not args.only:
        (ZONE_DIR / "STATUS.md").write_text(render_status(doc), "utf-8")

    print("[zone] 快照：更新 %d · 未变 %d · 跳过（仅跟踪）%d · 失败 %d" % (len(updated), len(unchanged), len(skipped), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
