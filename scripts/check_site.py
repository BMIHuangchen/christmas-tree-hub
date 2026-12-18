#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交付前自检：目录完整、封面存在、链接合法、公开仓库不存放任何作品代码。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CATALOG = SITE / "data" / "trees.json"
DATA_JS = SITE / "data.js"

errors: list[str] = []
checks = 0


def ok(msg: str) -> None:
    global checks
    checks += 1
    print("  ✓ " + msg)


def fail(msg: str) -> None:
    errors.append(msg)
    print("  ✗ " + msg)


def main() -> int:
    print("[check] 检查站点")
    for rel in ("index.html", "style.css", "app.js", "data.js", "data/trees.json"):
        if (SITE / rel).is_file() and (SITE / rel).stat().st_size > 0:
            ok("存在 site/" + rel)
        else:
            fail("缺少或为空：site/" + rel)

    if not CATALOG.is_file():
        print("[check] 无法继续")
        return 1
    doc = json.loads(CATALOG.read_text("utf-8"))
    trees = doc.get("trees") or []
    if trees:
        ok("目录共 %d 棵作品" % len(trees))
    else:
        fail("目录为空")

    data_js = DATA_JS.read_text("utf-8")
    if data_js.startswith("//") and "window.TREE_DATA = " in data_js:
        payload = data_js.split("window.TREE_DATA = ", 1)[1].rstrip().rstrip(";")
        try:
            if json.loads(payload) == doc:
                ok("site/data.js 与 trees.json 一致")
            else:
                fail("site/data.js 与 trees.json 不一致（请重跑 sync_catalog.py）")
        except Exception as exc:  # noqa: BLE001
            fail("site/data.js 不是合法 JSON：%s" % exc)
    else:
        fail("site/data.js 格式不对")

    seen_ids = set()
    for tree in trees:
        tid = tree.get("id")
        if not tid or tid in seen_ids:
            fail("id 缺失或重复：%r" % tid)
        seen_ids.add(tid)
        if not tree.get("name"):
            fail("作品缺少 name：%r" % tid)
        cover = tree.get("cover") or ""
        if not cover:
            fail("%s 缺少封面" % tree.get("name"))
        elif not (SITE / cover).is_file() or (SITE / cover).stat().st_size == 0:
            fail("%s 封面文件不存在：site/%s" % (tree.get("name"), cover))
        for field in ("demoUrl", "repoUrl", "authorUrl"):
            val = tree.get(field)
            if val and not str(val).startswith("https://"):
                fail("%s 的 %s 不是 https 链接：%s" % (tree.get("name"), field, val))
        if tree.get("repo") and "/" not in tree["repo"]:
            fail("%s 的 repo 格式应为 owner/name：%s" % (tree.get("name"), tree["repo"]))
        if tree.get("source") == "tree.carlive.xin" and not tree.get("repo"):
            # 允许未识别仓库（先展示作者主页），但打印提示
            print("  ! 提示：%s（%s）尚未识别到 GitHub 仓库" % (tree.get("name"), tree.get("author")))
    ok("字段与链接抽查通过（%d 棵）" % len(trees))

    # 公开仓库只放站点与目录，不放作品代码；代码快照统一在私有备份仓库 christmas-tree-hub-backup
    forbidden = [p.name for p in (ROOT / "projects", ROOT / "zone") if p.exists()]
    if forbidden:
        fail("公开仓库不应包含代码/专区目录：%s（代码只放私有备份仓库）" % "、".join(forbidden))
    else:
        ok("公开仓库不含作品代码目录（代码只在私有备份仓库）")

    if errors:
        print("[check] 失败 %d 项" % len(errors))
        return 1
    print("[check] 全部通过（%d 项检查）" % checks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
