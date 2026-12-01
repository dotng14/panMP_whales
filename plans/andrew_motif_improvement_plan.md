# Plan: an agent that improves the motif dictionary

## Purpose

The agent improves a motif dictionary.
It makes one change at a time. We call each change a "move".
It keeps a move only if the score gets better.

There are three types of move:

- **Merge.** Join two atoms that are almost the same.
- **Add.** Make one new atom for a sound that no atom matches.
- **Split.** Divide one atom into two atoms.

## Inputs

1. **A starting dictionary.** This is the set of atoms to improve. The "Create motif dictionary" agent makes it. Example: the 35-atom `scan_dictionary`.
2. **Recordings.** Example: the ten 45-minute recordings from 2023 in `analysis/dict_HMM/improve_scan_dictionary/`.

## Outputs

1. **The new dictionary.** Each version points to the version before it.
2. **A scorecard.** It shows the scores of the new dictionary.
3. **A move log.** One line for each move. It shows the move, the reason, the scores before and after, and the result (kept or undone).
4. **A lineage file.** It shows the family tree of the atoms. Example: after atom 8 splits, the file shows `8 → 8, 36`.

## The loop

1. Score the starting dictionary.
2. Use the read-only tools to make a **proposal list** of possible moves.
3. Select one move from the list. The LLM selects the move and gives the reason.
4. Do the move on a copy of the dictionary. Then refine the copy one time.
5. Score the copy.
   - If the score is better, keep the copy.
   - If the score is not better, undo the move. Do not try that move again.
6. Do steps 2 to 5 again. Stop when some moves in a row fail, or when the agent reaches the move limit.

## Rules for each move

- **Merge.** Try two versions: join the two atoms, or delete one of the two atoms. Keep the version with the better score.
- **Add.** Add only one atom in each move. Score it like all other moves. Low coverage only shows where to look. Coverage is not the goal and not the stop rule. (In a teammate's tests, adding atoms to increase coverage made 23 bad atoms.)
- **Split.** After a split, look at the two new atoms. If each new atom is the runner-up for the other, the split is not real. Undo the split.

## Scoring

- Score the song parts of the recordings.
- Also score the quiet parts (no song). An atom must not match background noise. Whales do not sing all the time.

## Open questions for the group

- Which recordings do we use to find moves? Which recordings do we use to score moves?
- Which scores do we use (coverage, runner-up gap, specificity)? What is "better"?
- What are the limits? Examples: how similar two atoms must be before we merge them, how many failed moves before we stop. We will find these values when we experiment on our branch.

## Tools

| Tool | Type | What it does | Code it uses |
|---|---|---|---|
| `find_placements` | read-only | Finds where each atom matches in the recordings | `find_songs/place.py` |
| `atom_stats` | read-only | Shows data for each atom: number of placements, how well it fits | metrics in `refine_unnorm_vs_norm_10x.py` |
| `find_duplicate_pairs` | read-only | Finds pairs of atoms that are often runner-up for each other (merge candidates) | `second_best_pairs.py` |
| `find_uncovered` | read-only | Finds parts of the song that no atom matches (add candidates) | `expand_norm_20x.find_uncovered_segments` |
| `score` | read-only | Gives the scores for a dictionary on a set of recordings. The loop uses it to judge each move | parts of the scripts above; we must put them into one function |
| `merge_atoms` | acting | Joins two atoms, or deletes one of them | **does not exist yet** |
| `add_atom` | acting | Makes one new atom from a part that no atom matches | `expand_norm_20x.py` (it adds up to 20 atoms by default; we must limit it to one) |
| `split_atom` | acting | Divides one atom into two atoms | `split_motif.py` |
| `refine` | acting | Fits all atoms again to their placements after a move | `refine_2023.py` |
