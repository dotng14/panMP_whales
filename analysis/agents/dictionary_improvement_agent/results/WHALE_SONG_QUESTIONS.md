# Questions that need the data and a person

These questions can probably be answered from the Site H recordings and the
products already built from them. A script, or an LLM reading the tables, can
prepare the measurements. The answer itself needs a person to choose the
examples, look at the spectrograms, and decide what counts as the same song,
the same motif, or a real change.

The short questions at the end of `WHALE_SONG_ANALYSIS_SUMMARY.md` are the
starting list. Several of them become decidable only after that human step.
A yearly song count, a coverage table, or a histogram of theme lengths can be
computed directly. Those are left out here.

## What the data already contain

- About 6,800 Site H recordings from 2007 through 2026, as 10 kHz `df20` wav
  files, plus per-minute energy ratios.
- 2,546 conforming songs in `conforming_songs.csv`, each with start and end
  times, the four theme boundaries, theme margins, and `theme_minutes`.
  423 recordings contain at least two songs. 266 consecutive song pairs are
  less than a minute apart.
- Motif placements of the 35-motif `scan_dictionary` for the scanned files.
- The song HMM: four themes, fit on 27 April 2023, then applied unchanged to
  every year. Theme 0 is described as the background / motif-21 family.
- `dict2023`, 17 motifs learned from four hours on 26 April 2023, and the
  year-chain refits for 2018–2026.
- Coverage, gap, mean templates, and principal components for those refits.

The recordings are the check. The tables say where to look.

## 1. When a refit changes a motif, is it still the same song piece?

The year chain keeps motif ids fixed and rebuilds each template from its
placements. Coverage and cosine then move. Those numbers do not say whether
the picture is still the same call.

On the 20-hour branch, dict2023 covers 0.61 of the 2023 test hours and the
refit covers 0.35. Motif 45 falls from 0.43 to 0.01, and its mean loses the
sharp call near 170 Hz. Motif 153 rises in coverage, and its mean moves onto
a band below 50 Hz. A person has to look at the templates and at a sample of
placements, in the original dictionary and after the refit, and decide which
ids still name the same song piece.

Useful comparison: the same motif in dict2023, in the 2023 refit, and in one
later year, drawn with the placements that produced it.

## 2. Did the song change from year to year, or did the measurement change?

Year-to-year differences show up in three places: the shapes of the refit
motifs, the theme margins and theme lengths of the fixed HMM, and the song
counts. A coverage drop can come from a changed song, from a refit that
damaged the template, or from hours with less song and more other sound.

The human step is to choose a small set of songs from neighboring years,
score them with one frozen dictionary and with each year's refit, and look
at the spectrograms where the two scores disagree. The question is which
differences remain after the measurement is held fixed.

Hold the dictionary fixed first. dict2023, or the scan dictionary, can be
placed on songs from 2018, 2023, and 2026 without refitting. Then compare
that with the refit templates.

## 3. Do songs close together in one recording form one bout?

The summary asks whether songs in the same sequence, supposedly from the
same whale, are more consistent than songs from different sequences. The
data can propose sequences: consecutive conforming songs in one file, with
the gap between them. They do not label the whale.

A person has to decide the rule for a bout before any consistency number
means something. A gap under a minute is a candidate, and so is a longer
gap if the spectrogram shows the same call spacing and the same level
continuing. Overlapping traces, a sudden change in level, or a broken theme
order are reasons to split the bout. After the bouts are marked, consistency
can be measured from theme lengths, motif counts, and the spectrograms.

Start with a few 2023 recordings that contain many songs, and mark the bouts
by eye before computing anything.

## 4. Which rejected cycles are songs the detector missed?

A conforming song must pass a margin test on every theme and an order-shuffle
test. Nearby cycles fail one of those tests. Theme-2 visits with a positive
margin also occur outside conforming songs. The tables can list these
near misses. They cannot say which ones a listener would call a song.

A person should inspect a sample of rejected cycles, stratified by year and
by which test failed, and mark song, partial song, or not a song. That
marked set then shows whether the detector's misses are random, seasonal, or
tied to one theme, especially theme 3, which often has the weakest margin.

The same inspection should include high-energy hours with no conforming
song. 2013 is the clear case: many segments pass the energy gate, and only
6 songs were kept.

## 5. Is there a first theme, or only a cycle?

The HMM is a cycle: 0, 1, 2, 3, and back to 0. The start theme is not fixed
in advance. Theme 0 is also the theme described as background. Conforming
songs still record a theme-0 visit, and that visit is often the longest.

The data can show which theme begins each detected song and how long theme 0
lasts. A person has to look at the start and the end of the spectrogram and
decide whether theme 0 is part of the song, the quieter stretch between
songs, or both in different years. That decision is what "first theme"
means. A transition count alone will follow the detector's labels.

## 6. Do the four themes stay the same units in other years?

The theme model was fit on one April 2023 bout and then frozen. Every later
song label uses that model. Theme lengths, margins, and motif counts can be
tabulated for every year. A stable table can still hide a theme whose sound
has drifted, and a falling margin can come from a motif that the 2023
dictionary no longer matches.

A person should compare spectrograms of theme 1, theme 2, and theme 3 from
an early year, 2023, and 2026, and judge whether each theme is still the
same unit. The judgement should use the sound and the motif placements
together. If a theme has split, or two themes have merged, the fixed
four-theme decode will not say so by itself.

A separate check is whether some years need a different number of themes.
That requires a new segmentation and a person to look at the resulting
boundaries. The current files contain the four-theme decode only.

## 7. Which parts of a song stay stable inside one bout?

Once bouts are marked, the placements and the audio can be lined up cycle
by cycle. An LLM can compute motif-count correlations. The useful question
is which visible features stay put: the order of calls, the spacing, the
frequency of a repeated unit, the length of one theme. Those features have
to be named by a person looking at the spectrograms, because a motif id is
stable only when the template still matches.

Compare cycles inside a marked bout with cycles from another bout on the
same day, and with cycles from another year. The human decision is which
differences are variation within a singer and which are a different song.

## 8. Can two singers be told apart when both are audible?

Counting whales in a week, a month, or a year needs an identity rule. The
files have no visual labels and no second hydrophone in this analysis. What
the audio can support is a narrower question: in hours where two song traces
overlap, can a person separate them by spacing, frequency, and level, and
does the detector report one song, two songs, or none?

Find candidate hours from overlapping energy and from songs that sit close
together, then inspect the spectrograms. If a person can separate the traces
in those hours, that protocol is the start of a count. If the traces cannot
be separated, the yearly whale count stays out of reach of these recordings.

## How to use a question

For each question, the work has three parts.

1. Use the tables to draw a small, explicit sample: years, recordings, and
   the rule that selected them.
2. Have a person inspect the spectrograms, and the audio where the picture
   is unclear, and write down the labels or the split.
3. Only then compute the coverage, the theme lengths, or the consistency
   score, on the labels the person accepted.

The sample and the labels are the part that needs guidance. A different
choice of hours, or a different rule for "same motif" or "same bout",
changes the answer. That choice should be written down with the result.
