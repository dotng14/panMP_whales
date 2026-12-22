# Whale song analysis so far

This is a plain summary of the Site H work: when songs occur, what dictionary was
learned from 2023, and how those song pieces change when the same dictionary is
carried to other years.

## The recordings

Site H has about 6,800 recordings from 2007 through 2026. Two numbers are used
throughout.

**Energy fraction** is the share of whitened energy that falls in 50–500 Hz. It
rises in the song season and is used to decide which hours are worth analyzing.

**A song** is a conforming detection: a stretch that passes the song detector's
margin and order tests. The collection has 2,546 such songs.

Songs fall between about November and April. From May to October the energy
fraction sits near 0.10–0.15 and almost no songs are detected. Detections are
scarce before 2019, then rise: 359 songs in 2022, 968 in 2023, and already 427
in the partial 2026 season. Yearly totals also depend on which months a
deployment covered. 2013 is an exception: energy was high, but only 6 songs
were detected.

## The 2023 dictionary

The reference dictionary is **dict2023**. It was learned from four hours on
26 April 2023. It has 17 learned motifs, short spectrogram pieces with widths
from 10 to 40 frames. On its own train and test hours it covers about 67% and
68% of the spectrogram columns.

A motif is placed only when it explains a patch better than the background and
is distinct from the other motifs. Coverage is the fraction of time columns
those placements explain.

Most of the coverage comes from a few short motifs: 153, 52, 46, 54, and 53.
Motifs 42, 49, 184, and 457 are almost never placed.

## Carrying the dictionary to other years

The 17 motifs were copied and then refit, year by year. Each year the incoming
dictionary was scored as it stood, then given 10 rounds of place-and-refine on
that year's training hours. A motif was rebuilt from its own placements only
when it had at least 3 placements. No motifs were added or removed, so the same
ids can be followed across years.

Two designs were used.

**High-energy blocks.** Each year used the 10 consecutive hours with the
highest energy, every hour at least 0.2, split into 5 train and 5 test hours.
2019 had no such block. On this design, dict2023 already covered 2022 at 0.44
and the refit raised that to 0.56. The refit also helped in 2018, where the
incoming dictionary covered only 0.25 and the refit reached 0.52. It hurt in
2017, 2021, and 2024: the incoming dictionary scored higher than the refit one.
Within a chain, neighboring years stayed fairly close. The largest template
changes were the steps that left dict2023.

**Random hours at energy 0.15.** The later rerun drew hours at random from
those with hourly energy at least 0.15. The 20-hour arm used 20 train and 20
test hours. A 10-hour arm was also run once, then dropped. In the first version
of this rerun, 2023 itself was left as the original dict2023. Incoming coverage
on 2022 and 2024 was high, about 0.63 to 0.66, and the first refit cut it
roughly in half. Later years started from that weaker dictionary, and the refit
recovered only a little, to about 0.30–0.44.

The latest run refits 2023 first, on the same kind of random 2023 hours, and
then chains the other years from that refit dictionary. On 2023, dict2023
covered 0.61 of the test hours and the refit covered 0.35. In every other year
the refit raises test coverage, and the result stays between 0.30 and 0.44.
The gain is largest in 2018, from 0.39 to 0.44, and smallest in 2025, from
0.38 to 0.39.

## What the motifs look like after the refit

Once 2023 is refit the same way as the other years, the year-to-year template
changes become smaller. The mean change between consecutive years is about
0.05–0.10. Motif 153, the highest-coverage motif, barely moves from 2024 to
2026.

The refit does not always preserve the original song shape. Several short
motifs, including 153, 46, and 52, pick up a strong band below about 50 Hz.
That happened to motif 153 during the 2023 refit as well: the original template
peaks near 650 Hz, and after a few refine rounds the placements and the mean
move onto the low band. A large change number can therefore mean that the
template absorbed low-frequency energy, and the spectrograms have to be read
with the coverage numbers.

The component grids show the same thing in more detail. For each top motif,
the mean and the five principal components are drawn for 2019–2026. The mean
is the song piece. The components show how the placements vary around that
mean, and they also pick up the low-frequency band when the mean does.

## What this adds up to

The 2023 dictionary describes the high-energy 2023 hours it was trained on.
On a single strong block from a neighboring year, refitting can raise coverage.
On randomly chosen hours that only clear energy 0.15, the same refit often
lowers coverage and pulls short motifs onto a low-frequency band. Neighboring
years look similar to each other after that refit, but the shared templates are
not always the original 2023 song shapes.

## Where the details are

- Twenty-year energy and song counts: `dict_HMM/find_songs/siteH_all_songs/ENERGY_AND_SONGS_YEARLY_SUMMARY.md`
- dict2023: `dictionaries/dict2023/SUMMARY.md`
- High-energy year chains: `agents/dictionary_improvement_agent/results/year_chain_report/REPORT.md`
- Random-hour rerun, 2023 left unrefit: `agents/dictionary_improvement_agent/results/year_chain_thr015/REPORT.md`
- Latest run, 2023 refit first: `agents/dictionary_improvement_agent/results/year_chain_thr015/refit2023/REPORT.md`
- Component grids: `agents/dictionary_improvement_agent/results/year_chain_thr015/refit2023/COMPONENTS.md`

# Some open questions
* What are the main changes from year to year, are they in the shapes of the motifs, the characteristics of the HMM? Or something else?
* Do songs that belong to the same song sequence, and supposedly were emitted by the same whale, show more consistency than songs from different sequences?
* How many different whales are detected  (in a week, a month, a year)
* Is there a "first" theme or is the order of the themes circular.
* How many themes define a song, does this number change?
* What is the distribution of the length of each theme?
 