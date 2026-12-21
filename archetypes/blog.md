---
date: {{ .Date }}
# Posts are page bundles (…/<slug>/index.md); the slug is the bundle directory.
url: "/{{ path.Dir .File.Path }}.html"
# title: optional; short notes have none
---
