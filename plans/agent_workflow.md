# Plan: an agent loop that builds and refines pairs → dictionaries → HMMs

Status: proposal for the group, nothing built (2026-11-30). Builds on
[agent_plan1.md](agent_plan1.md): its terms, its scores, and its acceptance
rule "keep a change only if nothing regresses".

## 1. Summary

- **One loop per stage** (pairs, motif dictionary, theme HMM, and later the
  phrase detector):
  propose a change → run a tool → the harness scores it → accept or reject →
  the score diff goes back to the proposer.
- **The critic is code, not an LLM.** The harness computes the scores and the
  orchestrator accepts or rejects. No LLM is asked whether a result is good.
- **Proposals come from the cheapest decider that works:**
  1. fixed rules;
  2. a numeric optimizer;
  3. an LLM, only when 1 and 2 have stalled or the move is structural.
- **A later stage can ask an earlier one for work** (§4.5). For example, the HMM
  stage can ask the dictionary stage for an atom that separates two themes. The
  change is kept only if the stage that asked actually improves.
- **Held-out recordings and Lei's labelled songs** are scored only by the
  orchestrator, for review. Proposers never see them.
- **A person approves results**: at first every stage, later only each season's
  final result (§8).
- **Everything is recorded** in a ledger. Items needing a person go to a review
  queue and trigger an email (§9, §10).
- **The viewer shows only approved results**; the ledger shows every run it
  took to reach them (§9).

## 2. Terms

| Term | Meaning |
|---|---|
| **Stage** | One element of `agent_plan1` (pairs, dictionary, HMM, later phrases). An "agent" in `agent_plan1` is one stage: its stage card, its proposers, and its human owner. |
| **Stage card** | A stage's fixed description: inputs, knobs, allowed moves, scores, gate, tie-breakers (§5). |
| **Proposer** | Whatever suggests the next change: a rule, the optimizer, or an LLM. |
| **Tool** | An existing command that does the work (`pan-build`, `matching-pursuit`, `split`, `run_train`, …). |
| **Harness** | Code that scores a tool's output with the `agent_plan1` scores. |
| **Orchestrator** | Code that runs the loop: validates, runs tools, scores, accepts or rejects, records (§4). |
| **Gate** | A stage's minimum scores for being done. |
| **Fidelity ladder** | Score on a small sample spread across the season first, and on more data only if the proposal holds up (§4.3). |
| **Ledger** | The record of every run, request, review and open item (§9). |

## 3. Rules

- **Proposers only suggest tool calls.** A proposal is one typed call to a
  known tool with arguments (e.g. `split(template=7)`, `set(epsilon=0.08)`). The
  orchestrator checks it and runs it. Nothing in the loop edits code, runs
  shell commands, or writes files directly. Code changes go through normal
  human-reviewed pull requests.
- **The LLM makes one decision at a time.** It gets the stage card plus a short
  summary of recent runs, and returns one action as JSON. It sees no raw
  spectrograms, no logs, and no held-out data.
- **Every run goes in the ledger.** The ledger is the proposers' memory, so
  prompts stay short: "the 5 best runs and the last 5 tries", not a growing
  transcript.
- **Nothing is computed twice.** A run is keyed by a hash of (stage, inputs,
  parameters, code version). An identical proposal reuses the stored scores.
- **Scores are compared within a tolerance.** A score's tolerance is its noise
  floor, measured by re-running with different random seeds. A change smaller
  than that counts as "no change".

## 4. The orchestrator

### 4.0 The overall design

```
            ┌───────────────────── ledger (agents/ledger.sqlite) ─────────────────────┐
            │ runs, scores, verdicts, upstream requests, reviews, attention items     │
            └──────▲───────────────────────▲───────────────────────▲──────────────────┘
                   │                       │                       │
 season ─► [pairs stage] ──gate──► [dictionary stage] ──gate──► [HMM stage] ──gate──► review ─► season tables
               ▲                        ▲  │                       │                  (held-out data
               └──── upstream request ──┘  └── upstream request ◄──┘                   + a person)

 within a stage:  propose ───► orchestrator: check → run tool → harness scores → accept / reject
                  (rule │ optimizer │ LLM)  ◄──────────────── score diff ─────────────────┘
```

The orchestrator is plain Python. It is the only part that runs tools, writes
the ledger, and decides what happens next. Proposers only suggest.

### 4.1 Run the stage loop

For the current stage and season:

1. Ask the current proposer for one action.
2. Check it: a known tool, arguments in range, within budget.
3. Look up its cache key. If the run exists, reuse its scores; otherwise queue
   the tool.
4. Score the result with the harness at the current rung of the fidelity
   ladder (§4.3).
5. Compare it with the parent run, score by score, within the tolerances. When
   scores disagree, decide with the stage's tie-breaker order.
6. Record accept or reject, the reason, and the cost in the ledger.
7. Send the score diff back to the proposer.

### 4.2 Choose who proposes

- **Fixed rules first**, where `agent_plan1` already implies them:
  - an atom with too many placements → split it;
  - two atoms that are each other's runner-up on many placements → merge them;
  - coverage below target → add an atom from the least-covered window.
- **The optimizer** for continuous knobs (Optuna, a free Python library).
- **The LLM** after K rejections in a row, or for a move no rule covers.
- Token and CPU budgets per stage per season are enforced here.

**Rules vs. the optimizer.** A rule changes the *structure* of a result (which
atoms or themes exist) because of a specific, diagnosed problem. The optimizer
tunes a tool's *settings* (`epsilon`, `n_components`, HMM priors) by trying
values and learning from the scores which regions work. It doesn't know what an
atom is.

| | Rules | Optimizer |
|---|---|---|
| Changes | structure: atoms, themes, length ranges | settings: global numeric knobs |
| Looks at | per-item diagnostics (placements per atom, runner-ups) | overall scores only |
| Knowledge | written by us in advance | learned from its own trials |
| Tries needed | few, each aimed at a cause | tens, mostly cut short on the first rung of the ladder |
| Stops helping when | no rule's condition holds | the fix is structural |

*Example, the dictionary stage.* The optimizer tunes `epsilon` and
`n_components` for the current 20 atoms, and coverage and gap level off. The
diagnostics then show that atom 7 has three times the median number of
placements and the lowest specificity, which points to two motifs sharing one
atom. The split rule fires and proposes `split(template=7)`. The harness
accepts the split if the gap improves and nothing else regresses. The optimizer
then re-tunes from its previous best for the new 21 atoms, because the best
settings for 20 atoms may not suit 21. If the split keeps being rejected, or
several rules fire at once and conflict, that is when the LLM is asked.

### 4.3 The fidelity ladder

Every proposal is scored on a small sample first, and on more data only if it
holds up. The name comes from *multi-fidelity optimization*: judge candidates
cheaply and roughly before paying for an accurate evaluation. Optuna calls each
rung a "step".

**The rungs are samples spread across the season, not single recordings.** A
cheap rung should have less data, not less variety. One clip or the three
LeiData clips cover a few nights in one month. Settings that suit a whole
season (e.g. more atoms for more singers, or an `epsilon` for noisier months)
could lose there and be pruned wrongly.

| Rung | Dictionary and pairs stages | HMM stage | Size |
|---|---|---|---|
| 0 | ~20 two-minute song snippets | ~5 whole songs | ~40 min of audio |
| 1 | ~100 snippets | ~20 songs | ~4–5× rung 0 |
| 2 | a few full days | the songs in those days | ~4–5× rung 1 |
| 3 | the season sample | the season sample | the full sample |

- **Fixed per season:** the samples are drawn once, so every trial is scored on
  the same data and scores are comparable.
- **Song only:** snippets are picked by the energy gating (ratio ≥ 0.15).
- **Spread out:** the samples are drawn across months, nights and noise levels.
- **Nested:** each rung contains the one below, so its runs are reused.
- **No held-out recordings, ever.**
- **The LeiData clips are a sanity check** shown in reviews, not a rung.

Most proposals stop at the first rung, which is where most of the compute
saving comes from.

**How the optimizer uses the ladder (Optuna).** Optuna doesn't need a model: it
tunes any "settings in, score out" function. Its sampler (TPE) starts with
about 10 random trials, then proposes settings where its record of past scores
suggests improvement. Because our tools are slow and the orchestrator owns the
run queue, we use Optuna's **ask-and-tell** interface. Optuna only suggests
settings and records results; the orchestrator runs the tools:

```python
trial = study.ask()                                      # Optuna suggests settings
params = {"epsilon": trial.suggest_float("epsilon", 0.01, 0.3, log=True),
          "n_components": trial.suggest_int("n_components", 1, 6)}
for rung in LADDER:                                      # rungs 0 → 3
    result = run_and_score(params, rung)                 # cache lookup → tool → harness
    if result.hard_failure:                              # rule 1: hard prunes
        study.tell(trial, state=TrialState.PRUNED); break
    trial.report(result.main_score, step=rung.minutes)   # step = minutes of audio scored
    if (trial.should_prune()                             # rule 2: Hyperband says stop
            and clearly_worse(result, rung)              # rule 3: by more than the margin
            and not audit_pick(trial)):                  # rule 4: 1 in 10 goes on anyway
        study.tell(trial, state=TrialState.PRUNED); break
else:
    study.tell(trial, result.main_score)
```

**Pruning rules.** Pruning stops a weak trial at a cheap rung, so it never
reaches the expensive ones. Four rules keep it from stopping good trials:

1. **Hard prunes, at any rung**, only for outcomes that are bad however much
   data is used. A conservative starting list, which the group confirms:
   - the tool crashed or produced no output;
   - the projected run time for the full season exceeds the stage's budget;
   - degenerate output, e.g. an atom with no placements at all, or an HMM
     theme that is never visited.

   If it's unclear whether something counts, it is *not* a hard prune; the
   score-based rules below handle it more gently.
2. **Score-based pruning with Hyperband** (`HyperbandPruner`). Successive
   halving keeps the best part of the trials at each rung. Hyperband runs
   several *brackets* side by side: some prune from rung 0, others don't prune
   until a higher rung, so their trials are never judged on small data alone. If the cheap rungs mislead, the higher brackets still
   find good settings. To be generous, keep the top **half** at each rung
   (reduction factor 2).
3. **A margin.** A trial is pruned only if it is also worse than the best trial
   at that rung by more than *k* times the score's noise floor (e.g. *k* = 3).
   Small differences never prune.
4. **The 1-in-10 audit.** One in ten trials that would be pruned is promoted
   anyway and marked as an audit in the ledger. If audited trials often beat
   the survivors at higher rungs, pruning is too aggressive and is loosened (a
   larger margin, or no pruning at rung 0). Each review summary reports the
   audit result.

**Before pruning is trusted: the rank check** (§11, step 3). Run about 15
settings through every rung and compute the rank correlation (Spearman)
between each rung and the season sample. Score-based pruning at a rung is used
only if that correlation is high enough (e.g. ≥ 0.6). Below that, the rung
uses hard prunes only, and score-based pruning starts at the first rung that
passes.

What else this means for us:

1. **One score for pruning, the rest as constraints.** Pruning needs a single
   number, so the value is the stage's first tie-breaker (e.g. gap for the
   dictionary). The other scores become constraints: none may fall below the
   parent's value minus its tolerance. That is "nothing regresses" in Optuna's
   terms (`constraints_func`).
2. **Small searches.** At minutes or more per run, a study gets about 20–50
   trials, so tune 2–4 knobs per stage over sensible ranges, not every flag.
3. **Warm starts.** `study.enqueue_trial(...)` tries the previous best, or
   last season's best, first.
4. **A new study after each structural change.** Trials for 20 atoms describe a
   different dictionary from 21 atoms. After a split, merge or add, start a new
   study, warm-started with the previous best.
5. **One trial at a time.** With 2 cores, pruning saves compute, not wall-clock
   time through parallel runs. The study's history is saved in SQLite
   (`agents/optuna.sqlite`), so a restart resumes the search.

### 4.4 Gates and stopping

After each accepted change, the orchestrator checks the stage's gate:

- **Gate passed:** the stage goes to review (§4.7, §8). Once it's approved, the
  next stage starts from its output.
- **Budget spent, or M tries in a row with nothing accepted:** the stage stops
  as "not detected" for this season, and an attention item is opened (§9).

### 4.5 Upstream requests

A later stage can ask an earlier one for specific work, e.g. "the HMM confuses
themes 2 and 3; need an atom that separates them". The orchestrator:

1. **Decides whether to reopen the earlier stage.** It reopens only for a
   specific, typed request, and only a limited number of times per season, so
   two stages can't keep sending work back and forth.
2. **Runs the reopened stage with the request as its goal**, e.g. "add or
   split atoms where themes 2 and 3 are confused".
3. **Keeps an upstream change only if it did what was asked.** Both must hold:
   - the earlier stage's own scores don't regress;
   - the stage that asked, re-run on the new output starting from its current
     model, improves on the scores behind the request, without its other
     scores regressing.

   To keep this affordable, the cheap check runs first. Only candidates that
   pass the earlier stage's own scores get the downstream re-run, and that
   re-run climbs the fidelity ladder like any other proposal.
4. **Re-runs everything downstream** of an accepted change. Cache keys change
   automatically, so stale results are never reused.
5. **Gives up after N failed attempts.** A request can fail even when the
   earlier stage did its job, because the problem had another cause. After N
   attempts the request is marked failed and an attention item is opened. The
   later stage carries on with its best result so far, and the season's review
   lists the unresolved request.

### 4.6 Guard the held-out data

- The stage cards and score diffs the orchestrator builds leave out held-out
  recordings and Lei's labels, so proposers never see them.
- Only the orchestrator scores held-out data, and only for review.

### 4.7 Prepare reviews

When a stage passes its gate, the orchestrator:
- marks the stage as awaiting review;
- writes a review summary: the chain of accepted runs, their scores, the
  held-out results, any failed upstream requests, and the cost;
- opens an attention item, which sends an email (§10).

It then works on something else, such as another season, instead of waiting.
The owner approves or rejects on the viewer's review page (§9), which closes
the item and lets the stage continue.

**On approval, the result is registered in the catalog** like any other
dictionary or annotation:
- a dictionary is registered as a dictionary;
- an HMM's decoded songs and themes are written in the song-structure format
  (the same as Lei's CSVs) and registered as an annotation of each recording.

Each registered result stores the id of the ledger run that produced it. The
ledger run's verdict becomes `promoted`. On rejection, nothing is registered.

### 4.8 Schedule work

With 2 cores, one heavy tool runs at a time from a queue, and one season at a
time is in progress (others may be waiting for review).

## 5. Stage cards

Every stage, including the phrase detector later, fills in the same card. A
new stage is a new card plus its tools; the orchestrator doesn't change.

| Field | Pairs | Motif dictionary | Theme HMM |
|---|---|---|---|
| **Inputs** | whitened spectrogram / energy | pairs, GPL islands | placements (dictionary run) |
| **Continuous knobs** (optimizer) | lengths, band, `minlag`, top-k | `epsilon`, `n_components`, `min_coverage`, `max_repeats` | slot sizes, priors, number of EM iterations |
| **Structural moves** (rules, then LLM) | add/drop length ranges, change signal | split atom, merge pair, add atom from a low-coverage window, drop atom | change number of themes, topology, start from the neighbouring year |
| **Scores** (`agent_plan1`) | unusualness, copies, gap | coverage, specificity, gap (+ residual, balance ratios from `evaluation/core.py`) | fit, stability, gap, boundary score |
| **Gate** | group decision | group decision | group decision |
| **Tie-breaker order** | group decision | group decision | group decision |
| **Can ask upstream for** | none | "need pairs near t" | "atom to separate themes i/j", "coverage hole at t" |

The LLM is for what rules can't decide:
- which of several candidate moves to try first;
- why a split keeps getting rejected;
- what to ask an earlier stage for.

**Alternatives considered:**

| Design | Why not (now) |
|---|---|
| A strictly linear chain of stage loops | Can't fix upstream mistakes; stalls on trade-offs between scores. |
| Optimizer only, no LLM | Good for continuous knobs, but can't make structural edits (split, merge, number of themes). **Kept as a control:** the LLM must beat it on held-out recordings with the same budget. |
| An LLM critic | Costly, not repeatable, and easy to fool; the harness already computes the scores. |
| An LLM orchestrator | Harder to predict and audit. Its decisions are simple enough to be rules. |
| Evolutionary search (many candidates, LLM mutates configs) | Too much compute for 2 cores. |

## 6. Keeping compute down

- **The fidelity ladder** (§4.3).
- **Score only what changed.** After a split or merge, re-run matching pursuit
  only where the affected atoms were placed, as a quick estimate. A full
  re-score is reserved for candidates moving up the ladder.
- **Reuse earlier outputs.** The GPL whitened spectrograms and the energy
  gating are computed once per recording and registered in the catalog.
- **Start from last year.** Initialise from the neighbouring season's
  dictionary and HMM, as `agent_plan1` prefers. This cuts the number of
  iterations more than any other single choice.
- **Budgets and stops:** CPU-hours per stage per season, a maximum number of
  proposals, and the stop after M tries with nothing accepted.

## 7. Keeping API cost down

A rough estimate per LLM decision, to be measured:
- a stage card of about 3–6K tokens (the same every call, so it's cached);
- a score diff plus the last ten ledger rows, about 1–2K;
- an answer of about 0.5–1K tokens.

That's a few cents per decision on a mid-size model, less with caching. At
about 100 decisions per stage per season, it's single-digit dollars per season.
Compute, not tokens, should be the main cost.

How to keep it there:

1. **Fewer calls.** Rules and the optimizer handle most moves; aim for at most
   1 LLM call per 10 tool runs.
2. **Small, stable prompts.** Send the stage card, tool definitions and score
   definitions first and identically every time, so prompt caching applies.
   Then send only what changed.
3. **Typed output.** Require a JSON action schema: no retries from unparseable
   answers, and every action can be replayed.
4. **The right model per job.** A small model for routine choices; a larger one
   only when stuck or for upstream requests. Measure which is cheaper *per
   accepted change*.
5. **Batch the offline work.** Review summaries can go through the Batch API
   at half price.
6. **Hard caps.** A token and dollar budget per stage run, recorded next to CPU
   time, so "cost per accepted improvement" is a number we can watch.

## 8. Human review

- **Phase 1 (at first):** a person approves every stage that passes its gate,
  before the next stage builds on it, and also the season's final result. We
  don't yet know how well the methods work, and a bad dictionary should be
  caught before an HMM is trained on it.
- **Phase 2 (once results are trusted):** stage gates pass automatically, and a
  person reviews only each season's final result.
- **When to switch** is a group decision. One way to decide: reviewers agreed
  with the gate on the last X stage reviews.

Every review is recorded (§9), so the switch can be justified from the review
history.

## 9. The ledger and the review queue

The ledger is its own SQLite database in its own directory, e.g.
`agents/ledger.sqlite`, separate from the viewer's catalog:
- agent runs never write to the production catalog;
- the ledger can be backed up, archived or reset on its own.

It refers to catalog objects (WAVs, dictionaries, HMMs) by their catalog ids,
and SQLite's `ATTACH` joins the two when needed. This is also next step 1 of
`agent_plan1`: a score schema and an accept/reject log.

### What the viewer shows vs. what the ledger holds

| | Catalog (the viewer's lists) | Ledger + `agents/` folder |
|---|---|---|
| **Holds** | Approved results only: dictionaries, and HMM song/theme segmentations as annotations | Every run, accepted or rejected, with scores; candidate dictionaries and HMMs; upstream requests; reviews |
| **Written by** | The orchestrator, only when a person approves (§4.7); people, for manual work | The orchestrator, after every run |
| **Seen on** | The existing viewer pages | The review page (`/pmp/review`) |

- **Every approved result links back to its history.** It stores the ledger run
  that produced it, so the viewer can offer a "how was this made?" link to its
  chain of runs on the review page.
- **Reviewers see candidates before they reach the catalog.** The review page
  reads them from the ledger and the `agents/` folder.
- **Manual work is unchanged.** Dictionaries and runs built by hand
  (`pan-build`, matching pursuit) still register in the catalog directly. The
  split applies only to what the agent loop produces.

Tables:

- **`agent_runs`**, one row per tool run:
  - `run_id`, `stage`, `season`, `parent_run_id`;
  - `params_json`, `input_ids`, `code_version`, `cache_key`;
  - `scores_json`, `rung` (0–3), `audit` (promoted by the 1-in-10 audit),
    `verdict` (accepted / rejected / pruned / promoted), `reason`;
  - `proposed_by` (rule / optimizer / llm:model), `cpu_seconds`,
    `llm_tokens_in`, `llm_tokens_out`, `created_at`.
- **`agent_requests`**, one row per upstream request: `from_stage`,
  `to_stage`, `season`, `kind`, `payload_json`, `status` (open / resolved /
  failed), `attempts`, the run ids tried, and the run that resolved it.
- **`stage_gates`**: the gate, tolerances and tie-breaker order per stage.
  This is versioned, so every change to a bar is recorded.
- **`agent_reviews`**: who reviewed, the decision, a comment, and the runs and
  held-out scores they saw.
- **`attention`**, the review queue: one row per thing a person must act on.
  - `kind`: `stage_review`, `upstream_failed`, `stage_stopped` (budget spent or
    nothing accepted), `tool_error`;
  - `season`, `stage`, and the run and request ids involved;
  - `summary`: one line, e.g. "HMM themes 2/3 still confused after 3
    dictionary attempts";
  - `status`: open → acknowledged → resolved, with who, when, and a comment;
  - `created_at`, `emailed_at`.

The **score JSON** has one object per run. Each score has a value,
`higher_is_better`, a tolerance, and an optional per-recording breakdown. The
harness writes it; proposers and the viewer only read it.

### The review page

The review queue gets its own page in the viewer, at its own address, e.g.
`ensemble.ucsd.edu/pmp/review`:

- **A to-do list of open items**, newest first, filterable by season, stage
  and kind.
- **Each item links to its review summary and runs.** Approve, reject,
  acknowledge or resolve from there, with a comment.
- **Resolved items stay visible** under a "done" filter, as the review history.

The backend serves the list from the ledger, e.g. `GET /api/agents/attention`
and `POST /api/agents/attention/<id>` to resolve an item. The links in emails
point at this page.

An item stays open until a person resolves it, so nothing depends on an email
being read.

The viewer is one page today, with no URL routing. It needs a small router,
and nginx must serve the app for `/pmp/review` too.

## 10. Debug logs and email alerts

Three kinds of output, each with one job:

| | Purpose | Where |
|---|---|---|
| **Ledger** (§9) | What happened, and what needs a person | `agents/ledger.sqlite` |
| **Debug logs** | What the code did, for fixing failures | a log file, or journald |
| **Email** | Tell a person that something needs them | the university mail server |

**Debug logs:**
- Python's `logging`, one JSON object per line, to
  `agents/logs/<date>_<orchestrator id>.jsonl`, rotated by size and kept for,
  e.g., 30 days.
- Every line carries `run_id`, `season` and `stage`, so one run's history can
  be filtered out of a busy log.
- If the orchestrator runs as a systemd service, journald collects the same
  output (`journalctl -u <service>`).
- Logs are for developers. Nothing in the loop reads them, and they aren't
  sent to the LLM.

**Email alerts:**
- One email when an attention item opens, to the owner of that stage.
- The email holds only the kind, season, stage, one-line summary, and a link to
  the item on the review page; no data or scores.
- One daily digest of all open items, so nothing is forgotten.
- No email for routine events (accepted or rejected runs); those are in the
  ledger.

No extra services are needed: SQLite, log files and the existing mail server.

## 11. Order to build in

1. **Harness, ledger and review queue, no LLM.** The score JSON, the ledger
   tables, the cache key, and noise floors from about 5 re-runs per stage with
   different seeds. Also debug logging and the email alert.
2. **Group decisions** (§12), using today's best results (dictionary 276,
   `song_soft_hmm_t6`) as reference points.
3. **The orchestrator with the optimizer** for the dictionary stage's
   continuous knobs, plus the fidelity ladder, review summaries and the
   viewer's review page (`/pmp/review`). First, draw the season's samples for
   each rung and run the **rank check** (§4.3): about 15 settings through every
   rung, and score-based pruning only at rungs that rank settings like the
   season sample does.
4. **Rule-based structural moves** for the dictionary (split / merge / add).
5. **LLM proposals** for the dictionary stage. Compare with steps 3 and 4 at an
   equal budget on held-out recordings.
6. **The HMM stage**, then upstream requests (HMM → dictionary).
7. **The pairs stage and warm starts across seasons.** Then the phrase detector
   as a fourth stage card once its scores are defined.

## 12. Decisions for the group

- **Gates:** the minimum scores for each stage, and what counts as "a detected
  season".
- **Held-out data:** which recordings are held out, and whether Lei's labelled
  songs may ever be used for training.
- **Tie-breakers:** a priority order per stage for when scores disagree (e.g.
  for the dictionary: gap > specificity > coverage).
- **Hard prunes:** which failures count as bad at any amount of data, starting
  from the conservative list in §4.3.
- **Pruning settings:** the margin *k*, and the rank-correlation threshold for
  trusting a rung (e.g. 0.6).
- **Limits:** K (rejections before the LLM is asked), M (tries without an
  accepted change before a stage stops), N (attempts per upstream request), and
  how many times a stage may be reopened per season.
- **Owners:** who owns each stage and receives its review emails.
- **The switch from Phase 1 to Phase 2 review:** what evidence is enough.
- **Where the loop runs:** on this machine (2 cores, cheap, slow), or with
  heavy tools sent to the GPU box.
