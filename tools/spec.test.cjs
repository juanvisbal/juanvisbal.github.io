// Website Specification regression tests: node --test tools/spec.test.cjs
const assert = require("node:assert/strict");
const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const test = require("node:test");

const root = path.join(__dirname, "..");
const out = fs.mkdtempSync(path.join(os.tmpdir(), "juanvisbal-site-"));
execFileSync("hugo", ["--destination", out, "--cleanDestinationDir"], { cwd: root, stdio: "pipe" });

const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
  const file = path.join(dir, entry.name);
  return entry.isDirectory() ? walk(file) : [file];
});
const htmlFiles = walk(out).filter((file) => file.endsWith(".html"));
const read = (file) => fs.readFileSync(file, "utf8");
const htmlDecode = (value) => value.replace(/&#39;/g, "'").replace(/&#43;/g, "+").replace(/&amp;/g, "&");
const localPath = (page, ref) => {
  const clean = ref.split("#")[0].split("?")[0];
  if (!clean || /^[a-z][a-z0-9+.-]*:/i.test(clean) || clean.startsWith("mailto:") || clean.startsWith("tel:")) return null;
  return path.join(out, decodeURIComponent(clean.replace(/^\//, "")));
};

test("the built site has a sound document shell on every HTML response", () => {
  assert.ok(htmlFiles.length > 40, "expected the full site");
  for (const file of htmlFiles) {
    const relative = path.relative(out, file);
    const html = read(file);
    if (relative === path.join("index.htmlen", "index.html")) {
      assert.match(html, /rel="canonical"/, `${relative}: Hugo legacy alias has canonical`);
      assert.match(html, /<body>/, `${relative}: Hugo legacy alias has a body`);
      continue;
    }
    assert.match(html, /^<!DOCTYPE html>/i, `${relative}: doctype first`);
    assert.match(html, /<html lang="(?:en|es-CO)">/, `${relative}: language`);
    assert.match(html, /<title>[^<]+<\/title>/, `${relative}: title`);
    assert.equal((html.match(/<meta charset="utf-8"\s*\/?>/gi) || []).length, 1, `${relative}: UTF-8`);
    assert.match(html, /name="viewport"/, `${relative}: viewport`);
    assert.equal((html.match(/<h1[\s>]/g) || []).length, 1, `${relative}: one h1`);
    assert.equal((html.match(/<main\b/g) || []).length, 1, `${relative}: one main landmark`);
    assert.match(html, /<a class="skip-link" href="#content">/, `${relative}: skip link`);
    assert.match(html, /rel="canonical"/, `${relative}: canonical URL`);
    assert.match(html, /property="og:url"/, `${relative}: Open Graph URL`);
    assert.match(html, /name="robots"/, `${relative}: indexing policy`);
    assert.match(html, /rel="manifest"/, `${relative}: app manifest`);
    assert.match(html, /rel="describedby"[^>]+type="text\/markdown"/, `${relative}: llms.txt discovery`);
    const csp = htmlDecode(html.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/)?.[1] || "");
    assert.ok(csp, `${relative}: CSP`);
    assert.ok(!csp.includes("unsafe-eval") && !csp.includes("object-src 'self'"), `${relative}: resource policy`);
    const json = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)?.[1];
    assert.ok(json, `${relative}: JSON-LD`);
    JSON.parse(json);
    const hash = crypto.createHash("sha256").update(json).digest("base64");
    assert.ok(csp.includes(`sha256-${hash}`), `${relative}: CSP allows its JSON-LD hash`);
  }
});

test("images are labelled and dimensioned", () => {
  for (const file of htmlFiles) {
    const html = read(file);
    for (const [tag] of html.matchAll(/<img\b[^>]*>/g)) {
      assert.match(tag, /\salt="[^"]*"/, `${path.relative(out, file)}: image alternative text`);
      assert.match(tag, /\swidth="\d+" height="\d+"/, `${path.relative(out, file)}: image dimensions`);
      assert.match(tag, /\sdecoding="async"/, `${path.relative(out, file)}: asynchronous decoding`);
    }
  }
});

test("visible media tables are accessible", () => {
  for (const file of htmlFiles) {
    const html = read(file);
    for (const [table] of html.matchAll(/<table\b[\s\S]*?<\/table>/g)) {
      assert.match(table, /<caption\b/, `${path.relative(out, file)}: table caption`);
      assert.match(table, /<tbody>/, `${path.relative(out, file)}: table body`);
      assert.match(table, /<th scope="row">/, `${path.relative(out, file)}: row headers`);
    }
  }
});

test("local links and assets resolve in the built site", () => {
  for (const file of htmlFiles) {
    const html = read(file);
    for (const [, ref] of html.matchAll(/(?:src|href)="([^"]+)"/g)) {
      const target = localPath(file, ref);
      if (target) assert.ok(fs.existsSync(target), `${path.relative(out, file)}: ${ref}`);
    }
  }
});

test("discovery files and machine-readable feeds are valid", () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(out, "images/favicons/site.webmanifest")));
  assert.deepEqual(manifest.icons.map((icon) => icon.purpose).filter(Boolean), ["any", "any", "maskable"]);
  assert.ok(fs.existsSync(path.join(out, manifest.icons[0].src.slice(1))));
  const catalog = JSON.parse(fs.readFileSync(path.join(out, ".well-known/api-catalog")));
  assert.ok(catalog.linkset[0].alternate.some(({ href }) => href.endsWith("/index.md")));
  const skillIndex = JSON.parse(fs.readFileSync(path.join(out, ".well-known/agent-skills/index.json")));
  const skill = skillIndex.skills[0];
  const bytes = fs.readFileSync(path.join(out, ".well-known/agent-skills/juanvisbal/SKILL.md"));
  assert.equal(skill.digest, `sha256:${crypto.createHash("sha256").update(bytes).digest("hex")}`);
  assert.match(fs.readFileSync(path.join(out, "robots.txt"), "utf8"), /Sitemap: https:\/\/juanvisbal\.com\/sitemap\.xml/);
  assert.match(fs.readFileSync(path.join(out, "sitemap.xml"), "utf8"), /<sitemapindex/);
});

test("Cloudflare headers cover the documented trust boundaries", () => {
  const headers = fs.readFileSync(path.join(out, "_headers"), "utf8");
  for (const expected of [
    "Strict-Transport-Security: max-age=",
    "Content-Security-Policy: frame-ancestors 'none'",
    "X-Content-Type-Options: nosniff",
    "Referrer-Policy: strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy: same-origin",
    "immutable",
  ]) assert.ok(headers.includes(expected), expected);
});
