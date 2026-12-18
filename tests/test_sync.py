#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯函数单元测试：python3 -m unittest discover -s tests -v"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_catalog as sc  # noqa: E402
import sync_zone as sz  # noqa: E402


class CatalogLogicTest(unittest.TestCase):
    def test_sync_mode_only_permits_open_licenses(self):
        self.assertEqual(sc.sync_mode_for_license("MIT"), "vendor")
        self.assertEqual(sc.sync_mode_for_license("Apache-2.0"), "vendor")
        self.assertEqual(sc.sync_mode_for_license("apache-2.0"), "vendor")
        self.assertEqual(sc.sync_mode_for_license("NONE"), "track")
        self.assertEqual(sc.sync_mode_for_license("NOASSERTION"), "track")
        self.assertEqual(sc.sync_mode_for_license(None), "track")

    def test_pick_repo_candidate_matches_christmas_repo(self):
        repos = [
            {"full_name": "u/tree-farm", "name": "tree-farm", "description": "agriculture tool", "fork": False},
            {"full_name": "u/galaxy-christmas-tree", "name": "galaxy-christmas-tree",
             "description": "Interactive 3D Galaxy Christmas Tree", "fork": False},
            {"full_name": "u/forked-tree", "name": "christmas-tree", "description": "forked", "fork": True},
        ]
        self.assertEqual(sc.pick_repo_candidate("星河粒子圣诞树", repos), "u/galaxy-christmas-tree")

    def test_pick_repo_candidate_returns_none_when_no_match(self):
        repos = [{"full_name": "u/hello", "name": "hello", "description": "first repo", "fork": False}]
        self.assertIsNone(sc.pick_repo_candidate("极光圣诞树", repos))

    def test_diff_catalog_tracks_added_removed_and_sha_change(self):
        old = [
            {"id": "tree-1", "name": "A", "repo": "a/a", "upstream": {"sha": "111"}},
            {"id": "tree-2", "name": "B", "repo": "b/b", "upstream": {"sha": "222"}},
        ]
        new = [
            {"id": "tree-1", "name": "A", "repo": "a/a", "upstream": {"sha": "aaa"}},
            {"id": "tree-3", "name": "C", "repo": "c/c", "upstream": {"sha": "333"}},
        ]
        delta = sc.diff_catalog(old, new)
        self.assertEqual(delta["added"], ["C"])
        self.assertEqual(delta["removed"], ["B"])
        self.assertEqual(delta["changed"], ["A"])

    def test_compute_summary_counts(self):
        trees = [
            {"clicks": 10, "syncMode": "vendor", "features": {"gestures": True, "photos": True, "styling": False}},
            {"clicks": 5, "syncMode": "track", "features": {"gestures": False, "photos": False, "styling": True}},
        ]
        summary = sc.compute_summary(trees, "2026-12-19T06:00:00+08:00")
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["clicks"], 15)
        self.assertEqual(summary["gestures"], 1)
        self.assertEqual(summary["photos"], 1)
        self.assertEqual(summary["styling"], 1)
        self.assertEqual(summary["vendorable"], 1)
        self.assertEqual(summary["trackOnly"], 1)

    def test_github_user_like(self):
        self.assertTrue(sc.github_user_like("zwxll"))
        self.assertTrue(sc.github_user_like("nobody-r"))
        self.assertFalse(sc.github_user_like("某位作者"))
        self.assertFalse(sc.github_user_like("a/b"))


class ZoneLogicTest(unittest.TestCase):
    def test_project_dir_name(self):
        self.assertEqual(sz.project_dir_name("wdaaaa/aurora-noel"), "wdaaaa__aurora-noel")

    def test_safe_extract_strips_top_level_and_blocks_traversal(self):
        import io
        import tarfile

        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as tf:
            for name, data in [
                ("repo-sha/index.html", b"<h1>ok</h1>"),
                ("repo-sha/assets/app.js", b"console.log(1)"),
                ("repo-sha/../evil.txt", b"nope"),
            ]:
                info = tarfile.TarInfo(name=name)
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
        dest = Path(self._tmp()) / "out"
        dest.mkdir(parents=True)
        count = sz.safe_extract_tarball(buf.getvalue(), dest)
        self.assertEqual(count, 2)
        self.assertTrue((dest / "index.html").is_file())
        self.assertTrue((dest / "assets" / "app.js").is_file())
        self.assertFalse((dest.parent / "evil.txt").exists())

    def _tmp(self):
        import tempfile
        d = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, d, True)
        return d


if __name__ == "__main__":
    unittest.main()
