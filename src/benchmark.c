#define _POSIX_C_SOURCE 200809L
#include "benchmark.h"
#include "generator.h"
#include "hash.h"
#include "sequential.h"
#include "parallel.h"

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#ifdef _OPENMP
#  include <omp.h>
#else
#  include <time.h>
#endif
#ifdef _WIN32
#  include <direct.h>
#endif

static double bench_now_seconds(void) {
#ifdef _OPENMP
    return omp_get_wtime();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
#endif
}

#define BENCHMARK_RUNS 5
#define BENCHMARK_WARMUP 1

typedef struct {
    const char *exp_id;
    const char *charset;
    const char *target_password;
    int password_length;
    int num_threads;
    int chunk_size;
} BenchmarkCase;

static int make_dir_if_missing(const char *dir) {
    struct stat st;
    if (stat(dir, &st) == 0) {
        return S_ISDIR(st.st_mode) ? 1 : 0;
    }
#ifdef _WIN32
    if (_mkdir(dir) != 0 && errno != EEXIST) {
        return 0;
    }
#else
    if (mkdir(dir, 0775) != 0 && errno != EEXIST) {
        return 0;
    }
#endif
    return 1;
}

static int ensure_parent_dir(const char *csv_path) {
    if (!csv_path || csv_path[0] == '\0') {
        return 0;
    }

    size_t len = strlen(csv_path);
    char *copy = (char *)malloc(len + 1);
    if (!copy) {
        return 0;
    }
    memcpy(copy, csv_path, len + 1);

    char *last_fwd = strrchr(copy, '/');
    char *last_bck = strrchr(copy, '\\');
    char *slash = (last_fwd && last_bck)
        ? (last_fwd > last_bck ? last_fwd : last_bck)
        : (last_fwd ? last_fwd : last_bck);
    if (!slash) {
        free(copy);
        return 1;
    }
    *slash = '\0';
    if (copy[0] == '\0') {
        free(copy);
        return 1;
    }

    int ok = make_dir_if_missing(copy);
    free(copy);
    return ok;
}

static int file_is_non_empty(const char *path) {
    struct stat st;
    if (stat(path, &st) != 0) {
        return 0;
    }
    return st.st_size > 0;
}

static int validate_benchmark_config(const SearchConfig *cfg, uint64_t *total_out) {
    if (!cfg || !total_out) {
        return 0;
    }
    if (!cfg->charset) {
        return 0;
    }
    size_t charset_len = strlen(cfg->charset);

    if (charset_len == 0 || charset_len > 255) {
        return 0;
    }
    if (cfg->password_length <= 0 || cfg->password_length > MAX_PASSWORD_LENGTH) {
        return 0;
    }
    if (cfg->num_threads <= 0) {
        return 0;
    }

    for (size_t i = 0; i < charset_len; i++) {
        for (size_t j = i + 1; j < charset_len; j++) {
            if (cfg->charset[i] == cfg->charset[j]) {
                return 0;
            }
        }
    }

    return calculate_search_space(total_out, (int)charset_len, cfg->password_length);
}

static int write_csv_row(const char *csv_path,
                         const char *exp_id,
                         const SearchConfig *config,
                         const char *algorithm,
                         const char *schedule,
                         uint64_t total_candidates,
                         int threads_used,
                         int chunk_size_used,
                         int run_id,
                         const Result *result,
                         double init_seconds,
                         double *io_seconds_out,
                         double *total_seconds_out) {
    if (!csv_path || !exp_id || !config || !algorithm || !schedule || !result) {
        return 0;
    }
    if (!ensure_parent_dir(csv_path)) {
        return 0;
    }

    double safe_init = (init_seconds > 0.0) ? init_seconds : 0.0;
    double safe_compute = (result->elapsed_time > 0.0) ? result->elapsed_time : 0.0;
    double throughput = (safe_compute > 0.0) ? ((double)result->attempts / safe_compute) : 0.0;
    size_t charset_size = strlen(config->charset);

    double t_io0 = bench_now_seconds();

    int need_header = !file_is_non_empty(csv_path);
    FILE *fp = fopen(csv_path, need_header ? "w+b" : "r+b");
    if (!fp) {
        perror("fopen benchmark csv");
        return 0;
    }

    if (need_header) {
        fprintf(fp,
                "experiment,algorithm,schedule,charset_size,password_length,"
                "total_candidates,threads,chunk_size,run_id,attempts,"
                "elapsed_seconds,found,found_index,throughput,"
                "init_seconds,compute_seconds,io_seconds,total_seconds\n");
    } else {
        if (fseek(fp, 0, SEEK_END) != 0) {
            fclose(fp);
            return 0;
        }
    }

    fprintf(fp,
            "%s,%s,%s,%zu,%d,%llu,%d,%d,%d,%llu,%.9f,%d,%llu,%.2f,%.9f,%.9f,",
            exp_id,
            algorithm,
            schedule,
            charset_size,
            config->password_length,
            (unsigned long long)total_candidates,
            threads_used,
            chunk_size_used,
            run_id,
            (unsigned long long)result->attempts,
            safe_compute,
            result->found,
            (unsigned long long)result->found_index,
            throughput,
            safe_init,
            safe_compute);

    long tail_pos = ftell(fp);
    /* Placeholder fixed-width 30 bytes: "%14.9f,%14.9f\n" */
    fprintf(fp, "%14.9f,%14.9f\n", 0.0, 0.0);
    fflush(fp);
    fclose(fp);

    double t_io1 = bench_now_seconds();
    double io_seconds = t_io1 - t_io0;
    if (io_seconds < 0.0) io_seconds = 0.0;
    double total_seconds = safe_init + safe_compute + io_seconds;

    if (tail_pos >= 0) {
        FILE *fp_patch = fopen(csv_path, "r+b");
        if (fp_patch) {
            if (fseek(fp_patch, tail_pos, SEEK_SET) == 0) {
                fprintf(fp_patch, "%14.9f,%14.9f\n", io_seconds, total_seconds);
                fflush(fp_patch);
            }
            fclose(fp_patch);
        }
    }

    if (io_seconds_out) *io_seconds_out = io_seconds;
    if (total_seconds_out) *total_seconds_out = total_seconds;
    return 1;
}

int export_result(const char *csv_path,
                  const SearchConfig *config,
                  const char *algorithm,
                  const char *schedule,
                  const Result *result) {
    if (!config || !result) {
        return 0;
    }
    uint64_t total = 0;
    if (!validate_benchmark_config(config, &total)) {
        return 0;
    }
    int threads_used = (strcmp(algorithm, "sequential") == 0) ? 1 : config->num_threads;
    int chunk_used = (strcmp(schedule, "dynamic") == 0) ? config->chunk_size : 0;
    return write_csv_row(csv_path, "MANUAL", config, algorithm, schedule,
                         total, threads_used, chunk_used, 1, result,
                         0.0, NULL, NULL);
}

static int execute_single_variant(const char *csv_path,
                                  const BenchmarkCase *bc,
                                  const char *algorithm,
                                  const char *schedule) {
    int is_seq = (strcmp(algorithm, "sequential") == 0);
    int is_static = (strcmp(schedule, "static") == 0);
    int threads_used = is_seq ? 1 : bc->num_threads;
    int chunk_used = (!is_seq && !is_static) ? bc->chunk_size : 0;

    for (int w = 0; w < BENCHMARK_WARMUP; w++) {
        SearchConfig wcfg;
        wcfg.charset = bc->charset;
        password_hash(bc->target_password, wcfg.target_hash);
        wcfg.password_length = bc->password_length;
        wcfg.num_threads = bc->num_threads;
        wcfg.chunk_size = bc->chunk_size;
        uint64_t wtotal = 0;
        if (!validate_benchmark_config(&wcfg, &wtotal)) {
            return 0;
        }
        Result warm = is_seq
            ? run_sequential(&wcfg)
            : run_parallel(&wcfg, is_static ? SCHEDULE_STATIC : SCHEDULE_DYNAMIC);
        (void)warm;
    }

    for (int run_id = 1; run_id <= BENCHMARK_RUNS; run_id++) {
        double t_init0 = bench_now_seconds();
        SearchConfig cfg;
        cfg.charset = bc->charset;
        password_hash(bc->target_password, cfg.target_hash);
        cfg.password_length = bc->password_length;
        cfg.num_threads = bc->num_threads;
        cfg.chunk_size = bc->chunk_size;

        uint64_t total_candidates = 0;
        if (!validate_benchmark_config(&cfg, &total_candidates)) {
            fprintf(stderr, "[ERROR] Invalid config in %s (%s/%s)\n",
                    bc->exp_id, algorithm, schedule);
            return 0;
        }
        double t_init1 = bench_now_seconds();

        double t_call0 = bench_now_seconds();
        Result res = is_seq
            ? run_sequential(&cfg)
            : run_parallel(&cfg, is_static ? SCHEDULE_STATIC : SCHEDULE_DYNAMIC);
        double t_call1 = bench_now_seconds();

        if (res.elapsed_time < 0.0 || isnan(res.elapsed_time)) {
            fprintf(stderr, "[ERROR] Invalid elapsed_time in %s (%s/%s) run %d\n",
                    bc->exp_id, algorithm, schedule, run_id);
            return 0;
        }
        if (res.attempts != total_candidates) {
            fprintf(stderr,
                    "[WARN] %s (%s/%s) run %d: attempts=%llu != total=%llu\n",
                    bc->exp_id, algorithm, schedule, run_id,
                    (unsigned long long)res.attempts,
                    (unsigned long long)total_candidates);
        }

        double call_overhead = (t_call1 - t_call0) - res.elapsed_time;
        if (call_overhead < 0.0) call_overhead = 0.0;
        double init_seconds = (t_init1 - t_init0) + call_overhead;

        if (!write_csv_row(csv_path, bc->exp_id, &cfg, algorithm, schedule,
                           total_candidates, threads_used, chunk_used,
                           run_id, &res, init_seconds, NULL, NULL)) {
            return 0;
        }
    }
    return 1;
}

int run_benchmark(const char *csv_path) {
    if (!csv_path || csv_path[0] == '\0') {
        fprintf(stderr, "[ERROR] csv_path is empty\n");
        return 0;
    }

    /* Always start a fresh CSV so repeated benchmark runs do not duplicate rows */
    remove(csv_path);

    BenchmarkCase cases[] = {
        {"EXP01", "0123456789", "000399",   6, 4, 64},
        {"EXP01", "0123456789", "0000399",  7, 4, 64},
        {"EXP01", "0123456789", "00003999", 8, 4, 64},

        {"EXP02", "0123456789", "00003999", 8, 1, 64},
        {"EXP02", "0123456789", "00003999", 8, 2, 64},
        {"EXP02", "0123456789", "00003999", 8, 4, 64},
        {"EXP02", "0123456789", "00003999", 8, 8, 64},
        {"EXP02", "0123456789", "00003999", 8, 16, 64},
        {"EXP02", "0123456789", "00003999", 8, 22, 64},

        {"EXP03", "0123456789", "00003999", 8, 4, 1},
        {"EXP03", "0123456789", "00003999", 8, 4, 16},
        {"EXP03", "0123456789", "00003999", 8, 4, 64},
        {"EXP03", "0123456789", "00003999", 8, 4, 256}
    };

    int exp02_seq_done = 0;
    int exp03_static_done = 0;
    size_t num_cases = sizeof(cases) / sizeof(cases[0]);
    for (size_t idx = 0; idx < num_cases; idx++) {
        if (strcmp(cases[idx].exp_id, "EXP01") == 0) {
            printf("[BENCH] EXP01 L=%d seq...\n", cases[idx].password_length);
            fflush(stdout);
            if (!execute_single_variant(csv_path, &cases[idx], "sequential", "none")) {
                return 0;
            }
            printf("[BENCH] EXP01 L=%d par static P=%d...\n",
                   cases[idx].password_length, cases[idx].num_threads);
            fflush(stdout);
            if (!execute_single_variant(csv_path, &cases[idx], "parallel", "static")) {
                return 0;
            }
        } else if (strcmp(cases[idx].exp_id, "EXP02") == 0) {
            if (!exp02_seq_done) {
                printf("[BENCH] EXP02 seq baseline (L=8)...\n");
                fflush(stdout);
                if (!execute_single_variant(csv_path, &cases[idx], "sequential", "none")) {
                    return 0;
                }
                exp02_seq_done = 1;
            }
            printf("[BENCH] EXP02 par static P=%d...\n", cases[idx].num_threads);
            fflush(stdout);
            if (!execute_single_variant(csv_path, &cases[idx], "parallel", "static")) {
                return 0;
            }
        } else if (strcmp(cases[idx].exp_id, "EXP03") == 0) {
            if (!exp03_static_done) {
                printf("[BENCH] EXP03 par static P=%d...\n", cases[idx].num_threads);
                fflush(stdout);
                if (!execute_single_variant(csv_path, &cases[idx], "parallel", "static")) {
                    return 0;
                }
                exp03_static_done = 1;
            }
            printf("[BENCH] EXP03 par dynamic chunk=%d...\n", cases[idx].chunk_size);
            fflush(stdout);
            if (!execute_single_variant(csv_path, &cases[idx], "parallel", "dynamic")) {
                return 0;
            }
        }
    }

    return 1;
}
