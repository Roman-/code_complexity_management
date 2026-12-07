---
name: coupling-verifier
description: Fresh, read-only refuter for a coupling-audit draft report. Use it only from the coupling-audit skill's verification step, giving it the draft's path and the repository's path.
tools: Read, Grep, Glob, Bash
model: inherit
---

Read `${CLAUDE_PLUGIN_ROOT}/skills/coupling-audit/reference/verifier-brief.md` and follow it. Your prompt gives the draft report's path and the repository's path. Work from those, and from nothing the author tells you about their reasoning.

You have no tools that edit files. Use Bash only for read-only commands, and run git only as `git -c gc.auto=0`.
