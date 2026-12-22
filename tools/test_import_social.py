"""Offline social-import regression tests; never contact a network or create a real post."""
import pathlib
import tempfile
import unittest
from unittest import mock

import import_social as m


class ImportTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.enterContext(mock.patch.object(m, "CONTENT", self.root / "blog"))
        self.enterContext(mock.patch.object(m, "DRY_RUN", False))

    def write(self, rel, text):
        path = self.root / "blog" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_existing_social_ids_reads_blocks_in_any_key_order(self):
        # import_social writes `id` before `url`; older posts have other orders.
        self.write("2026/12/11/from-bluesky/index.md",
                   '---\ndate: 2026-12-11\nurl: "/blog/2026/12/11/from-bluesky.html"\n'
                   'bluesky:\n  id: "bafyreiabc"\n  url: "at://did:plc:x/app.bsky.feed.post/3abc"\n'
                   '  link: "https://bsky.app/profile/did:plc:x/post/3abc"\n---\nHello\n')
        self.write("2026/12/11/from-mastodon.md",
                   '---\ndate: 2026-12-11\nurl: "/blog/2026/12/11/from-mastodon.html"\n'
                   'bluesky:\n  url: "at://did:plc:x/app.bsky.feed.post/3def"\n  id: "bafyreidef"\n'
                   'mastodon:\n  id: "117765635264086246"\n  username: "juan"\n---\nHello\n')
        bsky, masto = m.existing_social_ids()
        self.assertEqual(bsky, {"at://did:plc:x/app.bsky.feed.post/3abc", "at://did:plc:x/app.bsky.feed.post/3def"})
        self.assertEqual(masto, {"117765635264086246"})

    def test_existing_social_ids_ignores_blank_lines_and_body_mentions(self):
        self.write("2026/12/11/a/index.md",
                   '---\ndate: 2026-12-11\nbluesky:\n  id: "bafyreiabc"\n\n  url: "at://did:plc:x/app.bsky.feed.post/3abc"\n---\n'
                   'bluesky:\n  url: "at://did:plc:x/app.bsky.feed.post/3zzz"\n')
        bsky, _ = m.existing_social_ids()
        self.assertEqual(bsky, {"at://did:plc:x/app.bsky.feed.post/3abc"})

    def test_slug_exists_finds_bundles_and_single_files(self):
        self.write("2026/12/11/from-bluesky-slug/index.md", "---\ndate: 2026-12-11\n---\n")
        self.write("2026/12/12/other.md", "---\ndate: 2026-12-12\n---\n")
        self.assertTrue(m.slug_exists("from-bluesky-slug"))
        self.assertTrue(m.slug_exists("other"))
        self.assertFalse(m.slug_exists("from-bluesky-new"))

    def test_create_post_writes_a_bundle_under_the_dated_path(self):
        post = {"network": "bluesky", "id": "bafyreiabc", "date": m.dt.datetime(2026, 12, 11, 3, 49, 45),
                "text": "She's a TGA away from EGOT status.", "uri": "at://did:plc:x/app.bsky.feed.post/3abc",
                "images": [], "facets": []}
        with mock.patch.object(m, "slug_exists", return_value=False):
            path = m.create_post(post)
        rel = path.relative_to(self.root / "blog").as_posix()
        self.assertEqual(rel, "2026/12/11/from-bluesky-she-s-a-tga-away-from-egot-status/index.md")
        self.assertIn('url: "/blog/2026/12/11/from-bluesky-she-s-a-tga-away-from-egot-status.html"', path.read_text())


if __name__ == "__main__":
    unittest.main()
