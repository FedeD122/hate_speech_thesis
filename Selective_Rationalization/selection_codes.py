import argparse
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from pyhighlights.components.analyzers import reported_head
from pyhighlights.components.codes import (
    codes, kept_by_label, mask_probes, selection_entropy, summarize,
)

TARGETS = {"ethnicity": "Ethnicity", "gender": "Gender",
           "religion": "Religion", "sexor": "Sexual Orientation"}
SEEDS = ("0", "42", "2026")


def frame(pickle: Path, csv: Path, run: str, seed: str) -> pd.DataFrame:
    texts = pd.read_csv(csv)["text"].astype(str).tolist()
    rows = []
    for batch in pd.read_pickle(pickle):
        masks = reported_head(np.asarray(batch["highlight_mask"]))
        valid = np.asarray(batch["mask"]) > 0
        truth = np.asarray(batch["highlight_true"])
        predicted = reported_head(np.asarray(batch["class_logits"])).argmax(-1)
        for index, sample_id in enumerate(batch["sample_ids"]):
            tokens = texts[int(sample_id)].split()
            length = int(valid[index].sum())
            if len(tokens) != length:
                raise ValueError(f"{pickle}: sample {sample_id} has {len(tokens)} words, mask {length}")
            gold = truth[index][:length]
            rows.append({
                "run": run, "seed": seed, "sample_id": int(sample_id),
                "label": int(batch["y_true"][index]),
                "predicted": int(predicted[index]),
                "tokens": tokens,
                "selected": [int(p) for p in np.flatnonzero(masks[index][:length] * valid[index][:length])],
                "highlights": None if (gold < 0).all() else [int(p) for p in np.flatnonzero(gold > 0)],
            })
    return pd.DataFrame(rows)


def analysis(frames):
    # Every measure groups by (run, seed): all the seeds can go in one frame.
    data = pd.concat(frames, ignore_index=True)
    return {
        "summary": summarize(data),
        "codes": codes(data),
        "kept": kept_by_label(data),
        "entropy": selection_entropy(data),
        "probes": mask_probes(data),
    }


def gold_pickle(gold_dir: Path, target: str, conditional: bool, seed: str) -> Path:
    suffix = "-sparsitycond" if conditional else ""
    path = gold_dir / f"predictions-{target}{suffix}-{seed}.pkl"
    if not path.exists():
        raise FileNotFoundError(f"missing gold predictions: {path}")
    return path


def training_pickle(train_dir: Path, target: str, conditional: bool, seed: str) -> Path:
    """Finds predictions-seed=<seed>.pkl among the run folders of a target.

    The standard runs are in folders named <target> or <target>-<anything>,
    the conditional ones in <target>_cond or <target>_cond-<anything>.
    """
    base = f"{target}_cond" if conditional else target
    folder = re.compile(rf"^{re.escape(base)}(-.*)?$")
    found = [d / f"predictions-seed={seed}.pkl" for d in sorted(train_dir.iterdir())
             if d.is_dir() and folder.match(d.name) and (d / f"predictions-seed={seed}.pkl").exists()]
    if len(found) != 1:
        raise FileNotFoundError(
            f"expected exactly one predictions-seed={seed}.pkl for '{base}' in {train_dir}, found {len(found)}: {found}")
    return found[0]


def main(root: Path, out: Path, seeds):
    gold_dir = root / "predictions_gold"
    train_dir = root / "training results"
    sets = {
        "gold": [frame(gold_pickle(gold_dir, t, bool(s), seed), gold_dir / "test2.csv",
                       f"{t}{'_cond' if s else ''}", seed)
                 for seed in seeds for t in TARGETS for s in ("", "-sparsitycond")],
        "test_standard": [frame(training_pickle(train_dir, t, False, seed), train_dir / "test.csv", t, seed)
                          for seed in seeds for t in TARGETS],
        "test_cond": [frame(training_pickle(train_dir, t, True, seed), train_dir / "test.csv", f"{t}_cond", seed)
                      for seed in seeds for t in TARGETS],
    }
    out.mkdir(parents=True, exist_ok=True)
    for name, frames in sets.items():
        result = analysis(frames)
        pd.to_pickle(result, out / f"{name}.pkl")
        with pd.option_context("display.width", 250, "display.max_columns", 40,
                               "display.max_colwidth", 60, "display.float_format", "{:.3f}".format):
            print(f"\n######## {name}")
            for key, table in result.items():
                print(f"--- {key}\n{table.to_string(index=False)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seeds", default=",".join(SEEDS),
                        help="comma-separated seeds (default: %(default)s)")
    args = parser.parse_args()
    main(args.root, args.out, [s.strip() for s in args.seeds.split(",")])
