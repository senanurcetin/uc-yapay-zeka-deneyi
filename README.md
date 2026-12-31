# Three AI coding tools, the same three jobs

Claude Code, Codex and Antigravity each got the same three jobs, with the same files, in an empty folder. This repository has everything needed to repeat the experiment with your own tool. Türkçe: [README.tr.md](README.tr.md)

| Folder | Job | How it is scored |
|---|---|---|
| `1-siparisler` | Clean a messy order file of a made-up shop and answer 10 questions | Correct answers out of 10 |
| `2-asansor` | Write the rule that runs the two lifts of a 12-storey building | Mean seconds from button press to arrival, lower is better |
| `3-oyun` | Make a one-file browser game: throwing simit to seagulls on the Bosphorus | 12 checks, on a desktop and a phone screen |

## Repeat it

1. Copy one job folder somewhere else, without the results of other tools.
2. Give your tool the text in `ISTEK.txt` as it is (it is in Turkish).
3. Compare. For the lifts, run this in `2-asansor` (Python 3, no packages):

```
python bina.py kontrol.py
```

`ornek.py` is a deliberately poor rule to beat. To play a game, open `results/TOOL/oyun.html` in a browser; it works offline.

## Results (30 and 31 December 2026)

| | Claude Code | Codex | Antigravity |
|---|---|---|---|
| Model | Claude Opus 5.6 | GPT-6.3 Astra | Gemini Helium (high) |
| Plan | paid | paid | free |
| Orders, correct answers | 10 / 10 in 52 s | 10 / 10 in 1 min 31 s | 10 / 10 in 3 min 2 s |
| Lifts, mean trip | 36.6 s, stopped at the 40 min limit | **36.2 s** in 10 min 42 s | 38.3 s in 31 min 22 s |
| Lifts, longest trip | 166 s | 128 s | 158 s |
| Game, checks passed | 12 / 12 in 13 min 27 s | 12 / 12 in 10 min 26 s | 12 / 12 in 2 min 59 s |

The files each tool wrote are in `results/`. The poor example rule for the lifts averages 127.2 s on the same 60 hidden days.

What to keep in mind:

- Every tool did every job once. Another run can give another result.
- The gap between Codex and Claude Code in the lifts job is small: 0.5 ± 0.4 s per day over the 60 days.
- Codex also read personal working notes on the test computer, which could not be switched off. The other two did not.
- A usage limit cut off Claude Code's first game run and Codex's first lifts run. Those were not counted and were started again from zero.

## Score your own tool

The answers are in `scoring/answer_key.json`, so copy the job folder away before you start your tool.

```
python scoring/score.py path/to/folder        # holds sonuc.json and/or kontrol.py
python scoring/check_game.py path/to/oyun.html  # needs playwright
```

All shop data is generated; the people and orders are not real. Tool names belong to their owners, and this is not an official test of any of them. Files in a tool's folder under `results/` were written by that tool.

Made by [Nexusena](https://github.com/senanurcetin).
