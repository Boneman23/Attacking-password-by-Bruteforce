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
#ifdef _WIN32
#  include <direct.h>
#endif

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
                         const Result *result) {
    if (!csv_path || !exp_id || !config || !algorithm || !schedule || !result) {
        return 0;
    }
    if (!ensure_parent_dir(csv_path)) {
        return 0;
    }

    int need_header = !file_is_non_empty(csv_path);
    FILE *fp = fopen(csv_path, "a");
    if (!fp) {
        perror("fopen benchmark csv");
        return 0;
    }

    if (need_header) {
        fprintf(fp,
                "experiment,algorithm,schedule,charset_size,password_length,"
                "total_candidates,threads,chunk_size,run_id,attempts,"
                "elapsed_seconds,found,found_index,throughput\n");
    }

    double safe_time = (result->elapsed_time > 0.0) ? result->elapsed_time : 0.0;
    double throughput = (safe_time > 0.0) ? ((double)result->attempts / safe_time) : 0.0;
    size_t charset_size = strlen(config->charset);

    fprintf(fp,
            "%s,%s,%s,%zu,%d,%llu,%d,%d,%d,%llu,%.9f,%d,%llu,%.2f\n",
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
            safe_time,
            result->found,
            (unsigned long long)result->found_index,
            throughput);

    fclose(fp);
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
                         total, threads_used, chunk_used, 1, result);
}

static int execute_single_variant(const char *csv_path,
                                  const char *exp_id,
                                  const SearchConfig *cfg,
                                  const char *algorithm,
                                  const char *schedule,
                                  uint64_t total_candidates) {
    int is_seq = (strcmp(algorithm, "sequential") == 0);
    int is_static = (strcmp(schedule, "static") == 0);
    int threads_used = is_seq ? 1 : cfg->num_threads;
    int chunk_used = (!is_seq && !is_static) ? cfg->chunk_size : 0;

    for (int w = 0; w < BENCHMARK_WARMUP; w++) {
        Result warm = is_seq
            ? run_sequential(cfg)
            : run_parallel(cfg, is_static ? SCHEDULE_STATIC : SCHEDULE_DYNAMIC);
        (void)warm;
    }

    for (int run_id = 1; run_id <= BENCHMARK_RUNS; run_id++) {
        Result res = is_seq
            ? run_sequential(cfg)
            : run_parallel(cfg, is_static ? SCHEDULE_STATIC : SCHEDULE_DYNAMIC);

        if (res.elapsed_time < 0.0 || isnan(res.elapsed_time)) {
            fprintf(stderr, "[ERROR] Invalid elapsed_time in %s (%s/%s) run %d\n",
                    exp_id, algorithm, schedule, run_id);
            return 0;
        }
        if (res.attempts != total_candidates) {
            fprintf(stderr,
                    "[WARN] %s (%s/%s) run %d: attempts=%llu != total=%llu\n",
                    exp_id, algorithm, schedule, run_id,
                    (unsigned long long)res.attempts,
                    (unsigned long long)total_candidates);
        }

        if (!write_csv_row(csv_path, exp_id, cfg, algorithm, schedule,
                           total_candidates, threads_used, chunk_used,
                           run_id, &res)) {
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

    BenchmarkCase cases[] = {
        {"EXP01", "0123456789", "000399",   6, 4, 64},
        {"EXP01", "0123456789", "0000399",  7, 4, 64},
        {"EXP01", "0123456789", "00003999", 8, 4, 64},

        {"EXP02", "0123456789", "00003999", 8, 1, 64},
        {"EXP02", "0123456789", "00003999", 8, 2, 64},
        {"EXP02", "0123456789", "00003999", 8, 4, 64},
        {"EXP02", "0123456789", "00003999", 8, 8, 64},

        {"EXP03", "0123456789", "00003999", 8, 4, 1},
        {"EXP03", "0123456789", "00003999", 8, 4, 16},
        {"EXP03", "0123456789", "00003999", 8, 4, 64},
        {"EXP03", "0123456789", "00003999", 8, 4, 256}
    };

    size_t num_cases = sizeof(cases) / sizeof(cases[0]);
    for (size_t idx = 0; idx < num_cases; idx++) {
        SearchConfig cfg;
        cfg.charset = cases[idx].charset;
        password_hash(cases[idx].target_password, cfg.target_hash);
        cfg.password_length = cases[idx].password_length;
        cfg.num_threads = cases[idx].num_threads;
        cfg.chunk_size = cases[idx].chunk_size;

        uint64_t total = 0;
        if (!validate_benchmark_config(&cfg, &total)) {
            fprintf(stderr, "[ERROR] Invalid config at case %zu (%s)\n",
                    idx, cases[idx].exp_id);
            return 0;
        }

        if (strcmp(cases[idx].exp_id, "EXP01") == 0 || strcmp(cases[idx].exp_id, "EXP02") == 0) {
            if (!execute_single_variant(csv_path, cases[idx].exp_id,
                                        &cfg, "sequential", "none", total)) {
                return 0;
            }
            if (!execute_single_variant(csv_path, cases[idx].exp_id,
                                        &cfg, "parallel", "static", total)) {
                return 0;
            }
        }

        if (strcmp(cases[idx].exp_id, "EXP03") == 0) {
            if (!execute_single_variant(csv_path, cases[idx].exp_id,
                                        &cfg, "parallel", "static", total)) {
                return 0;
            }
            if (!execute_single_variant(csv_path, cases[idx].exp_id,
                                        &cfg, "parallel", "dynamic", total)) {
                return 0;
            }
        }
    }

    return 1;
}
