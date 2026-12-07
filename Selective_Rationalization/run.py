"""Train the Folded Rationalization model of one target, with all the seeds.

Example:
    python train.py --target ethnicity --sparsity conditional \
        --embeddings path/to/glove.twitter.27B.25d.txt
"""
import argparse
from pathlib import Path

import lftw
import pyhighlights
from cinnamon.registry import Registry
from lftw.configurations.keys import (
    LFTW_ETHNICITY_FR_TASK,
    LFTW_ETHNICITY_FR_COND_TASK,
    LFTW_GENDER_FR_TASK,
    LFTW_GENDER_FR_COND_TASK,
    LFTW_RELIGION_FR_TASK,
    LFTW_RELIGION_FR_COND_TASK,
    LFTW_SEXOR_FR_TASK,
    LFTW_SEXOR_FR_COND_TASK,
)

TASKS = {
    ("ethnicity", "standard"): LFTW_ETHNICITY_FR_TASK,
    ("ethnicity", "conditional"): LFTW_ETHNICITY_FR_COND_TASK,
    ("gender", "standard"): LFTW_GENDER_FR_TASK,
    ("gender", "conditional"): LFTW_GENDER_FR_COND_TASK,
    ("religion", "standard"): LFTW_RELIGION_FR_TASK,
    ("religion", "conditional"): LFTW_RELIGION_FR_COND_TASK,
    ("sexor", "standard"): LFTW_SEXOR_FR_TASK,
    ("sexor", "conditional"): LFTW_SEXOR_FR_COND_TASK,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--target", required=True, choices=["ethnicity", "gender", "religion", "sexor"])
    parser.add_argument("--sparsity", default="standard", choices=["standard", "conditional"])
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 42, 2026])
    parser.add_argument("--embeddings", required=True, type=Path,
                        help="path to the GloVe file glove.twitter.27B.25d.txt")
    args = parser.parse_args()

    _, invalid = Registry.build(
        directory=Path(lftw.__file__).parent,
        external_directories=[Path(pyhighlights.__file__).parent],
    )
    if invalid:
        print("invalid configurations:", invalid)

    task = Registry.from_key(
        TASKS[(args.target, args.sparsity)],
        seeds=args.seeds,
        embeddings=str(args.embeddings),
    )
    task.run()


if __name__ == "__main__":
    main()



