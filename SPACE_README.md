---
title: Lakeshore FNOL Assistant
emoji: 🛡️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---
# Lakeshore FNOL Assistant (demo)

An AI first-notice-of-loss assistant for a fictional insurer. Paste a claim email: it extracts the facts, checks coverage against the policy wording with clause citations, routes the claim to fast-track or adjuster review, and drafts an acknowledgment letter. **An adjuster approves before any claim is created.**

All data is synthetic. Free tier: the first visit can take about 30 seconds while the Space wakes up. Built for the FDE Crash Course.

> When you deploy (lecture 9.4): copy this file to `README.md` in the Space repo (the front matter above is what Hugging Face reads), and add Space secrets `OPENROUTER_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`.
