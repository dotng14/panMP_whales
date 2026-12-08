# `build` — randomized residual expand

The dictionary-improvement agent’s `build` tool always runs **randomized residual seeding** via `dict_learning.learn_randomized_outer`, with the current candidate passed as `initial`.

There is **no `method` parameter**. Cold start is the same path with an empty candidate.

| Candidate | Behavior |
| --- | --- |
| **Empty** | `initial=∅` — sample seeds from the full train residual (cold start) |
| **Nonempty** | Keep existing atoms fixed; sample new seeds from the **deflated** residual |

Wire-up: [`tools.build`](tools.py) → [`from_scratch_build.build_randomized`](../models/from_scratch_build.py).

---

## Rationale

Motif dictionaries need growth that:

* **Raises coverage** by explaining energy the current set misses.
* **Preserves structure** when a tip already has good gap / useful atoms.

So `build` always **appends relative to the current candidate**. Starting from nothing is just appending onto an empty dictionary—the same algorithm as expanding a tip.

Seeds are drawn uniformly from patches that remain poorly explained (`‖r‖/‖x‖ > ε`), then refined (MP + PCA) and merged. Changing `seed` / `m_per_outer` diversifies retries without wiping the tip.

---

## Arguments

| Arg | Role |
| --- | --- |
| `n_new` (alias `n_atoms`) | How many **new** atoms to attempt this call (default 10) |
| `m_per_outer` | Seeds per outer pass (default `min(5, n_new)`) |
| `seed` | RNG for pool sampling |

Example: `build(n_new=2, seed=42)`.

### Stop criteria

* `min_coverage=1.0` — do not stop early because the tip already has moderate coverage.
* Keep sampling outer passes until `n_new` new atoms survive `n_min` pruning, or 4 passes in a row add nothing.

`n_new` is the number of surviving new atoms. A pass that drops its seeds is retried with the random stream continued.

Requires a configured train split (`configure_data`).

---

## What happens under the hood

1. Load candidate atoms (or empty) → `dict_learning` `Dictionary`.
2. If nonempty: one matching-pursuit pass on train windows for `initial` matchings (atoms with zero placements are omitted from `initial`).
3. Build an energy segment partition on train spectrogram windows.
4. `learn_randomized_outer(..., initial=..., min_coverage=1.0, max_outer=...)`.
5. Write mean + 5-component templates back; remap kept atoms to their **original motif ids**; assign new ids `max+1…`.

---

## Practical guidance

* Empty repo / empty candidate: `build(n_new=20, seed=0)` then refine and `score_and_store`.
* Grow a tip: `build(n_new=1..3, seed=…)`, then refine, score; on gap regression, re-select the tip and retry with another `seed`.
* Prefer small `n_new` when protecting a gap floor; raise `seed` / `m_per_outer` when stuck.

---

## Related code

* Agent tool: [`tools.py`](tools.py) (`build`)
* Implementation: [`../models/from_scratch_build.py`](../models/from_scratch_build.py)
* Core loop: `analysis/dict_learning/code/learn/randomized_dictionary.py`
* Recovery suite (variant-concat synthetic → recovered dict): [`BUILD_RECOVERY.md`](BUILD_RECOVERY.md), tests in `analysis/test/unit/agents/test_build_recovery.py`
* Offline uncovered expand (separate historical pipeline): `analysis/dict_HMM/improve_scan_dictionary/expand_norm_20x.py`
