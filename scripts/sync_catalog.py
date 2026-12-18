#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同步圣诞树合集目录。

数据来源（只读公开接口，不抓站内代码）：
1. https://tree.carlive.xin/api/entry 的公开作品列表
2. scripts/catalog_override.json 里人工确认的仓库 / 演示地址
3. scripts/local_trees.json 里「自己家」的作品
4. GitHub REST API 的仓库元数据（星数、许可证、默认分支、最新提交）

产物：
- site/data/trees.json   机器可读目录
- site/data.js           给静态页直接 <script> 加载的同一份数据
- site/covers/*          封面图（下载一次，之后复用）
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_DIR = ROOT / "site"
COVERS_DIR = SITE_DIR / "covers"
DATA_DIR = SITE_DIR / "data"
OVERRIDE_FILE = ROOT / "scripts" / "catalog_override.json"
LOCAL_FILE = ROOT / "scripts" / "local_trees.json"
SOURCE_URL = "https://tree.carlive.xin/api/entry"
SOURCE_ORIGIN = "https://tree.carlive.xin"
SOURCE_NAME = "圣诞树大王"
TZ = timezone(timedelta(hours=8))
ALLOW_VENDOR = {"mit", "apache-2.0"}

USER_AGENT = "christmas-tree-hub-sync/1.0 (+https://github.com/BMIHuangchen)"


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


def http_get(url: str, headers: dict | None = None, timeout: int = 30, retries: int = 2) -> bytes:
    """直连读取（显式禁用代理，避免沙箱代理返回假 502）。"""
    hdrs = {"User-Agent": USER_AGENT}
    hdrs.update(headers or {})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with opener.open(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    assert last_exc is not None
    raise last_exc


def github_token() -> str:
    return os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""


def github_api(path: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = github_token()
    if token:
        headers["Authorization"] = "Bearer " + token
    raw = http_get("https://api.github.com" + path, headers=headers)
    return json.loads(raw.decode("utf-8"))


# ---------- 纯函数（有单元测试） ----------

def github_user_like(author: str | None) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", author or ""))


def tree_key(name: str, author: str) -> str:
    return "%s|%s" % (name, author)


def score_repo_candidate(tree_name: str, repo: dict) -> int:
    """给作者名下的仓库打分，用于自动认出某个作品对应哪个仓库。"""
    name = (repo.get("name") or "").lower()
    desc = (repo.get("description") or "").lower()
    blob = name + " " + desc
    score = 0
    for kw in ("christmas", "xmas", "noel", "圣诞"):
        if kw in blob:
            score += 3
    for kw in ("tree", "树"):
        if kw in blob:
            score += 3
    for kw in ("gesture", "手势", "particle", "粒子", "photo", "相册", "照片", "aurora", "极光", "letter", "书信"):
        if kw in blob:
            score += 1
    if "tree" in name or "christmas" in name or "noel" in name or "xmas" in name:
        score += 2
    core = tree_name.replace("圣诞树", "").strip()
    if core and len(core) >= 2 and core in desc:
        score += 2
    return score


def pick_repo_candidate(tree_name: str, repos: list[dict]) -> str | None:
    best, best_score = None, 0
    for repo in repos:
        if repo.get("fork"):
            continue
        s = score_repo_candidate(tree_name, repo)
        if s > best_score:
            best, best_score = repo.get("full_name"), s
    return best if best_score >= 6 else None


def sync_mode_for_license(spdx: str | None) -> str:
    """许可证允许才搬运代码；否则只跟踪链接。默认版权下未授权不搬。"""
    return "vendor" if (spdx or "").strip().lower() in ALLOW_VENDOR else "track"


def diff_catalog(old_trees: list[dict], new_trees: list[dict]) -> dict:
    old_by_id = {t.get("id"): t for t in old_trees}
    new_by_id = {t.get("id"): t for t in new_trees}
    added = [t.get("name") for tid, t in new_by_id.items() if tid not in old_by_id]
    removed = [t.get("name") for tid, t in old_by_id.items() if tid not in new_by_id]
    watched = ("repo", "demoUrl", "license", "name", "author", "syncMode")
    changed = []
    for tid, t in new_by_id.items():
        if tid not in old_by_id:
            continue
        old = old_by_id[tid]
        if any(old.get(k) != t.get(k) for k in watched):
            changed.append(t.get("name"))
        elif (old.get("upstream") or {}).get("sha") != (t.get("upstream") or {}).get("sha"):
            changed.append(t.get("name"))
    return {"added": added, "removed": removed, "changed": changed}


# ---------- 数据获取 ----------

def resolve_override(tree: dict, override: dict) -> dict:
    return override.get(tree_key(tree.get("name", ""), tree.get("author", ""))) or {}


def auto_resolve_repo(tree_name: str, author: str) -> str | None:
    if not github_user_like(author):
        return None
    try:
        repos = github_api("/users/%s/repos?per_page=100&sort=updated" % author)
    except Exception as exc:  # noqa: BLE001
        print("[sync] 自动识别仓库失败 %s: %s" % (author, exc))
        return None
    if not isinstance(repos, list):
        return None
    return pick_repo_candidate(tree_name, repos)


def github_repo_meta(full_name: str, cache: dict | None = None) -> dict:
    """仓库元数据；接口失败时退回上次缓存，不让整次同步挂掉。"""
    try:
        info = github_api("/repos/" + full_name)
        branch = info.get("default_branch") or "main"
        lic_raw = ((info.get("license") or {}).get("spdx_id") or "NONE").strip()
        if lic_raw.upper() == "APACHE-2.0":
            lic = "Apache-2.0"
        elif lic_raw.upper() == "MIT":
            lic = "MIT"
        else:
            lic = lic_raw.upper()
        sha, pushed_at = None, info.get("pushed_at")
        try:
            commits = github_api("/repos/%s/commits?per_page=1&sha=%s" % (full_name, branch))
            if isinstance(commits, list) and commits:
                sha = commits[0].get("sha")
                committer = ((commits[0].get("commit") or {}).get("committer") or {})
                pushed_at = committer.get("date") or pushed_at
        except Exception:  # noqa: BLE001
            pass
        return {
            "stars": info.get("stargazers_count"),
            "license": lic,
            "branch": branch,
            "homepage": (info.get("homepage") or "").strip() or None,
            "sha": sha,
            "pushedAt": pushed_at,
            "error": None,
        }
    except Exception as exc:  # noqa: BLE001
        fallback = dict(cache or {})
        fallback["error"] = str(exc)[:200]
        return fallback


def download_cover(cover_path: str, dest_name: str) -> str:
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    dest = COVERS_DIR / dest_name
    if dest.exists() and dest.stat().st_size > 0:
        return "covers/" + dest_name
    url = cover_path if cover_path.startswith("http") else SOURCE_ORIGIN + cover_path
    content = http_get(url, timeout=30)
    if not content:
        raise RuntimeError("封面为空: " + url)
    dest.write_bytes(content)
    return "covers/" + dest_name


def build_record(*, rid, name, author, repo, demo, cover, clicks, features, source, source_id, meta):
    lic = meta.get("license") or "NONE"
    upstream = {
        "branch": meta.get("branch"),
        "sha": meta.get("sha"),
        "pushedAt": meta.get("pushedAt"),
    }
    return {
        "id": rid,
        "name": name,
        "author": author,
        "authorUrl": ("https://github.com/" + author) if github_user_like(author) else None,
        "repo": repo or None,
        "repoUrl": ("https://github.com/" + repo) if repo else None,
        "demoUrl": demo or None,
        "cover": cover,
        "clicks": int(clicks or 0),
        "features": {
            "gestures": bool(features.get("gestures")),
            "photos": bool(features.get("photos")),
            "styling": bool(features.get("styling")),
        },
        "license": lic,
        "stars": meta.get("stars"),
        "syncMode": sync_mode_for_license(lic) if repo else "track",
        "upstream": upstream,
        "source": source,
        "sourceId": source_id,
    }


def compute_summary(trees: list[dict], synced_at: str) -> dict:
    return {
        "total": len(trees),
        "gestures": sum(1 for t in trees if t["features"]["gestures"]),
        "photos": sum(1 for t in trees if t["features"]["photos"]),
        "styling": sum(1 for t in trees if t["features"]["styling"]),
        "clicks": sum(int(t.get("clicks") or 0) for t in trees),
        "vendorable": sum(1 for t in trees if t.get("syncMode") == "vendor"),
        "trackOnly": sum(1 for t in trees if t.get("syncMode") != "vendor"),
        "syncedAt": synced_at,
    }


def main() -> int:
    print("[sync] GitHub 认证：%s" % ("有 token" if github_token() else "无 token（60 次/小时限额）"))
    try:
        source_raw = http_get(SOURCE_URL)
        entry = json.loads(source_raw.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        print("[sync] 来源站抓取失败：%s" % exc)
        if (DATA_DIR / "trees.json").exists():
            print("[sync] 保留旧目录不动，本次不同步")
        return 1

    source_trees = entry.get("trees") or []
    if not source_trees:
        print("[sync] 来源站返回空列表，保留旧目录不动")
        return 1

    override = json.loads(OVERRIDE_FILE.read_text("utf-8")).get("repos", {}) if OVERRIDE_FILE.exists() else {}
    local_doc = json.loads(LOCAL_FILE.read_text("utf-8")) if LOCAL_FILE.exists() else {"trees": []}
    local_trees = local_doc.get("trees") or []

    old_doc = {}
    if (DATA_DIR / "trees.json").exists():
        try:
            old_doc = json.loads((DATA_DIR / "trees.json").read_text("utf-8"))
        except Exception:  # noqa: BLE001
            old_doc = {}
    old_trees = old_doc.get("trees") or []
    cache_by_repo = {t["repo"]: dict(t.get("upstream") or {}, stars=t.get("stars"), license=t.get("license"))
                     for t in old_trees if t.get("repo")}

    records = []
    for tree in source_trees:
        name = tree.get("name", "").strip()
        author = tree.get("author", "").strip()
        ov = resolve_override(tree, override)
        repo = (ov.get("repo") or "").strip() or auto_resolve_repo(name, author)
        resolved_by = "manual" if ov.get("repo") else ("auto" if repo else "none")
        if not repo:
            print("[sync] ⚠ 未识别仓库：%s（%s）→ 先只放作者主页" % (name, author))
        meta = github_repo_meta(repo, cache_by_repo.get(repo)) if repo else {}
        if meta.get("error"):
            print("[sync] ⚠ 仓库元数据回退缓存：%s（%s）" % (repo, meta["error"]))
        cover_path = tree.get("cover") or ""
        suffix = Path(cover_path).suffix or ".webp"
        cover = download_cover(cover_path, "tree-%s%s" % (tree.get("id"), suffix)) if cover_path else ""
        if "demo" in ov:
            demo = ov.get("demo")
        else:
            demo = meta.get("homepage")
        rec = build_record(
            rid="tree-%s" % tree.get("id"),
            name=name,
            author=author,
            repo=repo,
            demo=demo,
            cover=cover,
            clicks=tree.get("clicks"),
            features={
                "gestures": tree.get("gestures"),
                "photos": tree.get("photos"),
                "styling": tree.get("styling"),
            },
            source="tree.carlive.xin",
            source_id=tree.get("id"),
            meta=meta,
        )
        rec["resolvedBy"] = resolved_by
        records.append(rec)

    for idx, lt in enumerate(local_trees, 1):
        name = (lt.get("name") or "").strip()
        if not name:
            continue
        author = (lt.get("author") or "").strip()
        repo = (lt.get("repo") or "").strip() or None
        meta = github_repo_meta(repo, cache_by_repo.get(repo)) if repo else {}
        cover = ""
        if lt.get("coverUrl"):
            try:
                cover = download_cover(lt["coverUrl"], "local-%d%s" % (idx, Path(lt["coverUrl"]).suffix or ".webp"))
            except Exception as exc:  # noqa: BLE001
                print("[sync] ⚠ 本地封面下载失败：%s" % exc)
        rec = build_record(
            rid="local-%d" % idx,
            name=name,
            author=author,
            repo=repo,
            demo=lt.get("demo") or meta.get("homepage"),
            cover=cover,
            clicks=lt.get("clicks") or 0,
            features=lt.get("features") or {},
            source="local",
            source_id=None,
            meta=meta,
        )
        rec["resolvedBy"] = "local"
        records.append(rec)

    synced_at = now_iso()
    summary = compute_summary(records, synced_at)
    doc = {
        "syncedAt": synced_at,
        "source": {
            "name": SOURCE_NAME,
            "url": SOURCE_ORIGIN + "/",
            "api": SOURCE_URL,
            "gateEnabled": entry.get("enabled"),
        },
        "summary": summary,
        "trees": records,
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "trees.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", "utf-8")
    (SITE_DIR / "data.js").write_text(
        "// 由 scripts/sync_catalog.py 自动生成，不要手改\nwindow.TREE_DATA = "
        + json.dumps(doc, ensure_ascii=False)
        + ";\n",
        "utf-8",
    )

    delta = diff_catalog(old_trees, records)
    print("[sync] 来源站公开 %d 棵，本地新增 %d 棵，合计 %d 棵" % (len(source_trees), len(records) - len(source_trees), len(records)))
    print("[sync] 目录变化：新增 %d / 移除 %d / 关键字段变更 %d" % (len(delta["added"]), len(delta["removed"]), len(delta["changed"])))
    if delta["added"]:
        print("[sync] 新增作品：%s" % "、".join(delta["added"]))
    if delta["removed"]:
        print("[sync] 来源站已移除：%s" % "、".join(delta["removed"]))
    print("[sync] 可搬运(MIT/Apache) %d 棵 · 仅跟踪 %d 棵 · 手势 %d · 照片 %d · 样式 %d"
          % (summary["vendorable"], summary["trackOnly"], summary["gestures"], summary["photos"], summary["styling"]))
    print("[sync] 已写出 site/data/trees.json 与 site/data.js（%s）" % synced_at)
    return 0


if __name__ == "__main__":
    sys.exit(main())
