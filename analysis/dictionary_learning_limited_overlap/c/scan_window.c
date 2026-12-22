/* Fixed-dictionary limited-overlap pursuit, one spectrogram window per task.
 *
 * Reproduces learn._pursuit (k=1, normalize_patches) restricted to one window:
 *   1. novelty: learned start fails if e - e_bg(same width) < tau_bg
 *      (background scores are the pristine maps);
 *   2. background rows never place;
 *   3. diversity: learned start fails if e - max_{other learned, |dt|<=rs} < gap
 *      (same semantics as gap_filter.c);
 *   4. greedy: repeatedly take the best remaining start (first motif, then
 *      first column on ties) and block every start that would overlap it.
 * The pick sequence per window is score-descending. learn._pursuit's eps stop
 * couples windows (relative to the first accepted energy of the whole call), so
 * the caller merges per-window sequences by score and applies eps / tau.
 *
 * For every pick we also report, from the raw (pre-mask) maps,
 *   gap = max(0, winner - best other atom within +-rs)   (NaN if undefined)
 *   div = winner - best other learned atom within +-rs   (winner if none)
 *
 * Layout: frac / expl are (n_win, n_motifs, n_time) row-major float64; entries
 * at t >= n_time - width + 1 are ignored.
 *
 * Build: make -C analysis/dictionary_learning_limited_overlap/c
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifdef _OPENMP
#include <omp.h>
#endif

static int scan_one(const double *raw, const double *expl, int M, int T,
                    const int *widths, const unsigned char *is_bg,
                    const int *bg_row, double gap, double tau_bg, int rs,
                    int max_out, int *o_m, int *o_t, double *o_s, double *o_e,
                    double *o_gap, double *o_div)
{
    const size_t MT = (size_t)M * (size_t)T;
    double *work = (double *)malloc(MT * sizeof(double));
    double *orig = (double *)malloc(MT * sizeof(double));
    double *other = (double *)malloc((size_t)T * sizeof(double));
    double *runner = (double *)malloc((size_t)T * sizeof(double));
    int *nv = (int *)malloc((size_t)M * sizeof(int));
    if (!work || !orig || !other || !runner || !nv) {
        free(work); free(orig); free(other); free(runner); free(nv);
        return -1;
    }

    int n_learned = 0;
    for (int m = 0; m < M; ++m) {
        int v = T - widths[m] + 1;
        nv[m] = v < 0 ? 0 : (v > T ? T : v);
        if (!is_bg[m]) ++n_learned;
        double *row = work + (size_t)m * T;
        const double *src = raw + (size_t)m * T;
        for (int t = 0; t < T; ++t) row[t] = t < nv[m] ? src[t] : -INFINITY;
    }

    for (int m = 0; m < M; ++m) {
        if (is_bg[m] || bg_row[m] < 0) continue;
        const int b = bg_row[m];
        const int n = nv[m] < nv[b] ? nv[m] : nv[b];
        double *row = work + (size_t)m * T;
        const double *bg = raw + (size_t)b * T;
        for (int t = 0; t < n; ++t) {
            const double s = row[t], g = bg[t];
            if (isfinite(s) && isfinite(g) && (s - g) < tau_bg) row[t] = -INFINITY;
        }
    }
    for (int m = 0; m < M; ++m) {
        if (!is_bg[m]) continue;
        double *row = work + (size_t)m * T;
        for (int t = 0; t < T; ++t) row[t] = -INFINITY;
    }

    if (gap > 0.0 && n_learned > 1) {
        memcpy(orig, work, MT * sizeof(double));
        for (int m = 0; m < M; ++m) {
            if (is_bg[m]) continue;
            for (int t = 0; t < T; ++t) {
                double best = -INFINITY;
                for (int o = 0; o < M; ++o) {
                    if (o == m || is_bg[o]) continue;
                    const double v = orig[(size_t)o * T + t];
                    if (isfinite(v) && v > best) best = v;
                }
                other[t] = best;
            }
            for (int t = 0; t < T; ++t) {
                const int lo = t - rs < 0 ? 0 : t - rs;
                const int hi = t + rs > T - 1 ? T - 1 : t + rs;
                double best = -INFINITY;
                for (int u = lo; u <= hi; ++u) {
                    const double v = other[u];
                    if (isfinite(v) && v > best) best = v;
                }
                runner[t] = best;
            }
            double *row = work + (size_t)m * T;
            const double *src = orig + (size_t)m * T;
            for (int t = 0; t < T; ++t) {
                const double s = src[t], r = runner[t];
                if (isfinite(s) && isfinite(r) && (s - r) < gap) row[t] = -INFINITY;
            }
        }
    }

    int n = 0;
    while (n < max_out) {
        double best = -INFINITY;
        int bm = -1, bt = -1;
        for (int m = 0; m < M; ++m) {
            if (is_bg[m]) continue;
            const double *row = work + (size_t)m * T;
            for (int t = 0; t < nv[m]; ++t) {
                const double s = row[t];
                if (isfinite(s) && s > best) { best = s; bm = m; bt = t; }
            }
        }
        if (bm < 0) break;

        const double winner = raw[(size_t)bm * T + bt];
        const int lo = bt - rs < 0 ? 0 : bt - rs;
        const int hi = bt + rs + 1 > T ? T : bt + rs + 1;
        double ru = -INFINITY, ru_learned = -INFINITY;
        for (int m = 0; m < M; ++m) {
            if (m == bm) continue;
            const double *row = raw + (size_t)m * T;
            const int h = hi < nv[m] ? hi : nv[m];
            double lb = -INFINITY;
            for (int u = lo; u < h; ++u) if (row[u] > lb) lb = row[u];
            if (lb > ru) ru = lb;
            if (!is_bg[m] && lb > ru_learned) ru_learned = lb;
        }
        o_m[n] = bm;
        o_t[n] = bt;
        o_s[n] = best;
        o_e[n] = expl[(size_t)bm * T + bt];
        o_gap[n] = (isfinite(ru) && isfinite(winner))
                       ? (winner - ru > 0.0 ? winner - ru : 0.0) : NAN;
        o_div[n] = isfinite(winner)
                       ? (isfinite(ru_learned) ? winner - ru_learned : winner) : NAN;
        ++n;

        const int wb = widths[bm];
        for (int m = 0; m < M; ++m) {
            if (is_bg[m]) continue;
            int a = bt - widths[m] + 1;
            int z = bt + wb - 1;
            if (a < 0) a = 0;
            if (z > nv[m] - 1) z = nv[m] - 1;
            double *row = work + (size_t)m * T;
            for (int t = a; t <= z; ++t) row[t] = -INFINITY;
        }
    }

    free(work); free(orig); free(other); free(runner); free(nv);
    return n;
}

/* Returns 0 on success, -1 on allocation failure. out_n[w] = picks in window w;
 * per-pick outputs are (n_win, max_out) row-major. */
int scan_windows(const double *frac, const double *expl, int n_win, int n_motifs,
                 int n_time, const int *widths, const unsigned char *is_bg,
                 const int *bg_row, double gap, double tau_bg, int runner_shift,
                 int max_out, int n_threads, int *out_n, int *out_motif,
                 int *out_start, double *out_score, double *out_energy,
                 double *out_gap, double *out_div)
{
    if (n_win <= 0) return 0;
    if (n_threads < 1) n_threads = 1;
    int failed = 0;
    const size_t stride = (size_t)n_motifs * (size_t)n_time;
#pragma omp parallel for schedule(dynamic) num_threads(n_threads)
    for (int w = 0; w < n_win; ++w) {
        const size_t o = (size_t)w * (size_t)max_out;
        const int n = scan_one(frac + w * stride, expl + w * stride, n_motifs,
                               n_time, widths, is_bg, bg_row, gap, tau_bg,
                               runner_shift, max_out, out_motif + o, out_start + o,
                               out_score + o, out_energy + o, out_gap + o,
                               out_div + o);
        if (n < 0) {
#pragma omp atomic write
            failed = 1;
            out_n[w] = 0;
        } else {
            out_n[w] = n;
        }
    }
    return failed ? -1 : 0;
}
