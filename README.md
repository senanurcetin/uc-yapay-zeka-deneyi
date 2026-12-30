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

`ornek.py` is a deliberately poor rule to beat. To play a game, open its `oyun.html` in a browser; it works offline.

## Status

The runs are still going. The remaining results, the answer key and the scoring scripts are added when the last tool has finished, so that no tool can find them early.

All shop data is generated; the people and orders are not real. Tool names belong to their owners, and this is not an official test of any of them. Files under a tool's name were written by that tool.

Made by [Nexusena](https://github.com/senanurcetin).
