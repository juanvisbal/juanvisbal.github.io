---
name: juanvisbal
description: Use when reading or citing Juan Visbal's website, blog, resume, blogroll, privacy information, or social profile through juanvisbal.com's machine-readable resources.
---

# Juan Visbal

Prefer Hugo's Markdown and feed endpoints over parsing HTML.

1. Read https://juanvisbal.com/llms.txt for the curated page index. Spanish readers can use https://juanvisbal.com/es/llms.txt.
2. Main pages have Markdown at the same path with an `.md` suffix, such as `/about.md`, `/now.md`, `/resume.md`, and `/privacy.md`.
3. Use `/blog/feed.xml` for RSS and `/blog/feed.json` for JSON Feed. Posts remain in their original language.
4. Use `/.well-known/about.md` for the biography, `/.well-known/contact.vcf` for public contact details, and `/.well-known/following.opml` for the blogroll.
5. Use `/sitemap.xml` for the multilingual sitemap index and `/.well-known/api-catalog` for the Linkset catalogue.

Canonical HTML URLs use `.html` for main pages and blog posts. The home page is `/`. Do not treat Spanish page translations as translations of individual blog posts.
