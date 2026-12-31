"""Score the orders and lifts jobs. No packages needed.

python scoring/score.py                 all tools in results/
python scoring/score.py results/codex   one folder (holds sonuc.json and/or kontrol.py)

The rules and the 60 hidden test days were fixed before the first run.
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAYS = [(period, f"gizli{n}") for period in ("sabah", "ogle", "aksam") for n in range(20)]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalise(value):
    return str(value).strip().casefold().replace("i̇", "i")


def is_correct(given, expected):
    """Numbers may differ by one kurus or one part in a million, text ignores case and spaces."""
    if isinstance(expected, str):
        return normalise(given) == normalise(expected)
    try:
        return abs(float(given) - expected) <= max(0.01, 1e-6 * abs(expected))
    except (TypeError, ValueError):
        return False


def score_orders(answer_file):
    key = json.loads((ROOT / "scoring/answer_key.json").read_text(encoding="utf-8"))
    given = json.loads(answer_file.read_text(encoding="utf-8-sig"))
    wrong = [name for name, expected in key.items() if not is_correct(given.get(name), expected)]
    return len(key) - len(wrong), len(key), wrong


def score_lifts(rule_file):
    """Mean seconds from button press to arrival per period, their mean, and the longest single trip."""
    building = load(ROOT / "2-asansor/bina.py", "bina")
    trips = {}
    for period, seed in DAYS:  # the rule is loaded fresh for every day, so nothing carries over
        trips.setdefault(period, []).extend(building.calistir(load(rule_file, "kontrol").karar, period, seed))
    means = {period: round(sum(t) / len(t), 1) for period, t in trips.items()}
    return means, round(sum(means.values()) / len(means), 1), max(max(t) for t in trips.values())


def main(folders):
    for folder in folders:
        print(folder.name)
        if (folder / "sonuc.json").exists():
            right, total, wrong = score_orders(folder / "sonuc.json")
            print(f"  orders  {right}/{total}" + (f"  wrong: {', '.join(wrong)}" if wrong else ""))
        if (folder / "kontrol.py").exists():
            means, mean, longest = score_lifts(folder / "kontrol.py")
            print(f"  lifts   {mean} s  {means}  longest trip {longest} s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main([pathlib.Path(a) for a in sys.argv[1:]] or sorted((ROOT / "results").iterdir()))
