/* OpenMP gap pre-filter + greedy window placer for limited-overlap pursuit.
 *
 * Build:
 *   make -C analysis/dictionary_learning_limited_overlap/c
 */
#include <math.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

#ifdef _OPENMP
#include <omp.h>
#endif

#ifndef INFINITY
#define INFINITY (1.0 / 0.0)
#endif

static inline int is_finite(double x) {
  return isfinite(x);
}

void gap_set_threads(int n) {
#ifdef _OPENMP
  if (n >= 1) {
    omp_set_num_threads(n);
  }
#else
  (void)n;
#endif
}

/* In-place: frac is (n_motifs * n_time) row-major. */
void gap_prefilter(
    double *frac,
    int n_motifs,
    int n_time,
    double gap,
    int runner_shift
) {
  if (frac == NULL || n_motifs <= 1 || n_time <= 0 || gap <= 0.0) {
    return;
  }
  if (runner_shift < 0) {
    runner_shift = 0;
  }

  /* Read runners from an immutable copy so earlier masks do not affect later motifs. */
  size_t n_cells = (size_t)n_motifs * (size_t)n_time;
  double *orig = (double *)malloc(n_cells * sizeof(double));
  double *other_best = (double *)malloc((size_t)n_time * sizeof(double));
  double *runner = (double *)malloc((size_t)n_time * sizeof(double));
  if (orig == NULL || other_best == NULL || runner == NULL) {
    free(orig);
    free(other_best);
    free(runner);
    return;
  }
  memcpy(orig, frac, n_cells * sizeof(double));

  for (int m = 0; m < n_motifs; ++m) {
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (int t = 0; t < n_time; ++t) {
      double best = -INFINITY;
      for (int o = 0; o < n_motifs; ++o) {
        if (o == m) {
          continue;
        }
        double v = orig[(size_t)o * (size_t)n_time + (size_t)t];
        if (is_finite(v) && v > best) {
          best = v;
        }
      }
      other_best[t] = best;
    }

#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (int t = 0; t < n_time; ++t) {
      int lo = t - runner_shift;
      int hi = t + runner_shift;
      if (lo < 0) {
        lo = 0;
      }
      if (hi >= n_time) {
        hi = n_time - 1;
      }
      double best = -INFINITY;
      for (int u = lo; u <= hi; ++u) {
        double v = other_best[u];
        if (is_finite(v) && v > best) {
          best = v;
        }
      }
      runner[t] = best;
    }

    double *row = frac + (size_t)m * (size_t)n_time;
#ifdef _OPENMP
#pragma omp parallel for schedule(static)
#endif
    for (int t = 0; t < n_time; ++t) {
      double s = row[t];
      double r = runner[t];
      if (is_finite(s) && is_finite(r) && (s - r) < gap) {
        row[t] = -INFINITY;
      }
    }
  }

  free(orig);
  free(other_best);
  free(runner);
}

/* Greedy k-cover placement on one window with prefiltered scores.
 * fraction/explained: (n_motifs, n_time) row-major.
 * Returns number of placements written (≤ max_out).
 */
int greedy_place_window(
    const double *fraction,
    const double *explained,
    const int *widths,
    const unsigned char *accept_mask,
    int n_motifs,
    int n_time,
    int k_cover,
    double eps,
    int *out_motif,
    int *out_start,
    double *out_score,
    double *out_energy,
    int max_out
) {
  if (fraction == NULL || explained == NULL || widths == NULL ||
      n_motifs <= 0 || n_time <= 0 || max_out <= 0) {
    return 0;
  }
  if (k_cover < 1) {
    k_cover = 1;
  }

  double *score = (double *)malloc((size_t)n_motifs * (size_t)n_time * sizeof(double));
  int *counts = (int *)calloc((size_t)n_time, sizeof(int));
  if (score == NULL || counts == NULL) {
    free(score);
    free(counts);
    return 0;
  }
  memcpy(score, fraction, (size_t)n_motifs * (size_t)n_time * sizeof(double));

  if (accept_mask != NULL) {
    for (int m = 0; m < n_motifs; ++m) {
      if (!accept_mask[m]) {
        double *row = score + (size_t)m * (size_t)n_time;
        for (int t = 0; t < n_time; ++t) {
          row[t] = -INFINITY;
        }
      }
    }
  }

  int n_out = 0;
  double first_energy = -1.0;

  while (n_out < max_out) {
    double best = -INFINITY;
    int best_m = -1;
    int best_t = -1;
    for (int m = 0; m < n_motifs; ++m) {
      int w = widths[m];
      if (w < 1 || w > n_time) {
        continue;
      }
      int n_valid = n_time - w + 1;
      const double *row = score + (size_t)m * (size_t)n_time;
      for (int t = 0; t < n_valid; ++t) {
        int ok = 1;
        for (int u = t; u < t + w; ++u) {
          if (counts[u] > k_cover - 1) {
            ok = 0;
            break;
          }
        }
        if (!ok) {
          continue;
        }
        double s = row[t];
        if (is_finite(s) && s > best) {
          best = s;
          best_m = m;
          best_t = t;
        }
      }
    }
    if (best_m < 0) {
      break;
    }
    double energy = explained[(size_t)best_m * (size_t)n_time + (size_t)best_t];
    if (first_energy < 0.0) {
      first_energy = energy;
    } else if (energy < eps * first_energy) {
      break;
    }
    int w = widths[best_m];
    for (int u = best_t; u < best_t + w && u < n_time; ++u) {
      counts[u] += 1;
    }
    for (int m = 0; m < n_motifs; ++m) {
      int wm = widths[m];
      int lo = best_t - wm + 1;
      if (lo < 0) {
        lo = 0;
      }
      int hi = best_t + w;
      if (hi > n_time) {
        hi = n_time;
      }
      double *row = score + (size_t)m * (size_t)n_time;
      for (int t = lo; t < hi; ++t) {
        row[t] = -INFINITY;
      }
    }
    out_motif[n_out] = best_m;
    out_start[n_out] = best_t;
    out_score[n_out] = best;
    out_energy[n_out] = energy;
    ++n_out;
  }

  free(score);
  free(counts);
  return n_out;
}
