"""Predictions of trained Folded Rationalization models on the gold test set (test2).

For every seed found in the run folder, the script loads the checkpoint, writes the
predictions pickle used by run_selection_analysis.py and a CSV with the text of the
selected words of each sentence.

Example:
    python predict_gold.py --target sexor --sparsity standard \
        --run-dir training results/sexor/task/2026-10-31T09-57-33 \
        --embeddings path/to/glove.twitter.27B.25d.txt
"""
import argparse
from pathlib import Path

import lightning as L
import numpy as np
import pandas as pd
import torch as th

import lftw
import lftw.configurations.keys as keys
import pyhighlights
from cinnamon.registry import Registry, RegistrationKey
from pyhighlights.components.analyzers import reported_head

SUFFIX = {"standard": "", "conditional": "-sparsitycond"}


def task_key(target: str, sparsity: str):
    name = f"LFTW_{target.upper()}_FR{'_COND' if sparsity == 'conditional' else ''}_TASK_TEST2"
    if not hasattr(keys, name):
        raise AttributeError(f"lftw.configurations.keys has no {name}")
    return getattr(keys, name)


def seeds_of(run_dir: Path):
    return sorted(int(d.name.split("=")[1]) for d in run_dir.glob("seed=*") if d.is_dir())


def checkpoint_of(run_dir: Path, seed: int) -> Path:
    found = sorted((run_dir / f"seed={seed}").glob("*.ckpt"))
    if len(found) != 1:
        raise FileNotFoundError(f"expected one checkpoint in {run_dir / f'seed={seed}'}, found {len(found)}")
    return found[0]


def readable(batches, examples) -> pd.DataFrame:
    rows = []
    for batch in batches:
        masks = reported_head(np.asarray(batch["highlight_mask"]))
        valid_positions = np.asarray(batch["mask"]) > 0
        predicted = np.asarray(batch["class_logits"])
        if predicted.ndim == 3:
            predicted = reported_head(predicted)
        predicted = predicted.argmax(-1)

        for index, sample_id in enumerate(batch["sample_ids"]):
            example = examples.get(int(sample_id))
            if example is None:
                continue
            tokens = list(example.tokens)
            length = int(valid_positions[index].sum())
            selected = list(np.flatnonzero(masks[index][:length]))
            rows.append({
                "sample_id": int(sample_id),
                "text": example.text,
                "label": int(example.label),
                "predicted": int(predicted[index]),
                "selected_text": " ".join(tokens[i] for i in selected),
                "n_selected": len(selected),
                "n_tokens": length,
            })
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", required=True, choices=["ethnicity", "gender", "religion", "sexor"])
    parser.add_argument("--sparsity", default="standard", choices=["standard", "conditional"])
    parser.add_argument("--run-dir", required=True, type=Path,
                        help="training run folder, the one that contains the seed=<n> folders")
    parser.add_argument("--embeddings", required=True, type=Path,
                        help="path to the GloVe file glove.twitter.27B.25d.txt")
    parser.add_argument("--seeds", type=int, nargs="+", default=None,
                        help="default: every seed=<n> folder found in --run-dir")
    parser.add_argument("--out", type=Path, default=Path("predictions_gold"))
    args = parser.parse_args()

    seeds = args.seeds if args.seeds is not None else seeds_of(args.run_dir)
    if not seeds:
        raise FileNotFoundError(f"no seed=<n> folder in {args.run_dir}")

    _, invalid = Registry.build(
        directory=Path(lftw.__file__).parent,
        external_directories=[Path(pyhighlights.__file__).parent],
    )
    if invalid:
        print("invalid configurations:", invalid)

    task = Registry.from_key(task_key(args.target, args.sparsity),
                             seeds=seeds, embeddings=str(args.embeddings))
    test_only = {"test": task.splits()["test"]}
    loaders = task.loaders(test_only)
    examples = {int(row.sample_id): row for row in test_only["test"].itertuples(index=False)}
    model = task.build_model()
    args.out.mkdir(parents=True, exist_ok=True)

    for seed in seeds:
        with th.serialization.safe_globals([RegistrationKey, frozenset, set]):
            state = th.load(checkpoint_of(args.run_dir, seed), map_location="cpu")
        model.load_state_dict(state["state_dict"])
        model.eval()

        name = f"{args.target}{SUFFIX[args.sparsity]}-{seed}"
        pickle = args.out / f"predictions-{name}.pkl"
        trainer = L.Trainer(**task.trainer_args)
        print(f"seed {seed}:", task.score(trainer, model, loaders, pickle))

        results = readable(pd.read_pickle(pickle), examples)
        print(results.head(20))
        print("Accuracy:", (results["label"] == results["predicted"]).mean())
        results.to_csv(args.out / f"analysis-{name}.csv", index=False)


if __name__ == "__main__":
    main()