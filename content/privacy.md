---
title: Privacy
layout: about
outputs: [HTML, markdown]
note: "How this site handles your data."
description: "Privacy practices for juanvisbal.com, including local preferences, hearts, comments, hosting, and your choices."
llms: How this site handles preferences, hearts, comments, and hosting data.
stylesheet: about.css
lastmod: 2026-12-02
---
This site is a static personal website and blog built with Hugo and hosted on Cloudflare Pages. It does not have accounts, advertising, analytics, or tracking cookies. This policy explains the limited data used by the site.

## Preferences stored in your browser

The theme control saves your Light or Dark choice in `localStorage` under `color-scheme`. Choosing System removes that saved preference. The heart control stores a random visitor identifier and the posts you liked in `localStorage`. These values stay in your browser and are not cookies. You can clear them through your browser settings.

## Hearts

When you like a post, the Open Heart endpoint stores an aggregate like count, a SHA-256 hash of your random visitor identifier, and a SHA-256 hash of your IP address combined with the post path and current day. The raw IP address and random identifier are not stored. Daily IP-derived hashes are deleted after two days. The hashed visitor identifier is kept while your heart remains so the site can remove it when you unlike the post. The service runs on Cloudflare Pages Functions and D1.

## Comments and external services

When comments load, your browser contacts the public Bluesky API and social.lol's Mastodon API. Those services receive technical request data such as your IP address and the requested post or account. Their own privacy policies apply. Comment text and profile pictures are public information supplied by those services. Links to GitHub, LinkedIn, Bluesky, Mastodon, Letterboxd, and other sites take you to separate services with their own practices.

## Hosting and security logs

Cloudflare serves the site and processes technical data such as IP address, browser user agent, requested URL, and request time to deliver, secure, and troubleshoot the service. Cloudflare determines its log retention and international processing under its own privacy policy. The site does not sell visitor data or share it with advertisers or analytics providers.

## Email and public posts

If you email me, I receive the address and information you choose to send and keep it only as long as needed to respond and maintain any resulting conversation. Blog posts, replies, likes, and social-network copies are public. Cross-posting sends new blog posts and their public images to Bluesky, Mastodon, and /dev/null.

## Legal basis and your rights

Limited technical processing supports the legitimate interests of delivering and securing the site and providing the features you request. Theme storage follows your explicit action. Depending on where you live, you may have rights to access, correct, delete, restrict, object to, or export personal data, and to complain to a data-protection authority. You can manage local preferences and hearts through your browser or the controls on the page. For hosting data, contact Cloudflare. For anything under my control, or for privacy questions, email [me@juanvisbal.com](mailto:me@juanvisbal.com).

Last updated: 2 December 2026.
