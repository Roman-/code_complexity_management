# History

How the coupling-audit skill was built, kept as evidence for `docs/lessons.md` and `docs/principles.md`.

- `sources/`: the two source texts. The SE Radio 662 transcript (Khononov on balancing coupling) and Dumchev's "Agentic Development, or How to Write Code Now", in translation.
- `versions/`: the single-file skill as it stood at each round. v1 (about 2,300 words), v2, v3 (about 3,550) and the hand-shortened v3-lite, which drifted from v3. The plugin layout under `skills/` replaced them.
- `review/`: blind reviews of v1 and v2. r1 is a proofread, r2 checks fidelity to the sources, r3 is an adversary given the evidence pack, r4 proofreads v2 and the lite version. Also here are the dry runs on Flask (reports and friction logs) and a fresh agent's fact-check of the v1 Flask report. Reviews of the plugin layout carry numbers from r5 up.
- `tools/`: the adversary's original `verify_report.py`, which `check_report.py` grew from, and the co-change script v3 embedded, which `cochange.py` replaced. On Flask and on the private repo, cochange.py printed the same counts as the v3 script.
- `narrative.md`: the script of the audio narration about building v1 to v3.
- `private/` (git-ignored): the dry run on a private repository, with its fact-check.
