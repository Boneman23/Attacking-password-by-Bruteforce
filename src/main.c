#include "benchmark.h"
#include "generator.h"
#include "hash.h"
#include "parallel.h"
#include "sequential.h"

#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#  include <omp.h>
#else
#  include <time.h>
#endif

static double main_now_seconds(void) {
#ifdef _OPENMP
    return omp_get_wtime();
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
#endif
}

static void print_usage(const char *prog) {
    fprintf(stderr,
            "Usage:\n"
            "  %s benchmark [csv_path]\n"
            "  %s run <seq|static|dynamic> <charset> <target_password> <threads> <chunk_size>\n"
            "  %s run-hash <seq|static|dynamic> <charset> <md5_hex_32> <length> <threads> <chunk_size>\n",
            prog, prog, prog);
}

static int parse_md5_hex(const char *hex, unsigned char out[MD5_DIGEST_LEN]) {
    if (!hex || strlen(hex) != MD5_DIGEST_LEN * 2) {
        return 0;
    }
    for (int i = 0; i < MD5_DIGEST_LEN; i++) {
        unsigned char hi = (unsigned char)hex[i * 2];
        unsigned char lo = (unsigned char)hex[i * 2 + 1];
        if (!isxdigit(hi) || !isxdigit(lo)) {
            return 0;
        }
        unsigned int v_hi = isdigit(hi) ? (unsigned int)(hi - '0')
                                        : (unsigned int)(tolower(hi) - 'a' + 10);
        unsigned int v_lo = isdigit(lo) ? (unsigned int)(lo - '0')
                                        : (unsigned int)(tolower(lo) - 'a' + 10);
        out[i] = (unsigned char)((v_hi << 4) | v_lo);
    }
    return 1;
}

static int execute_mode(const char *mode, const SearchConfig *cfg, double init_prep_seconds) {
    double t_call0 = main_now_seconds();
    Result res;
    if (strcmp(mode, "seq") == 0) {
        res = run_sequential(cfg);
    } else if (strcmp(mode, "static") == 0) {
        res = run_parallel(cfg, SCHEDULE_STATIC);
    } else if (strcmp(mode, "dynamic") == 0) {
        res = run_parallel(cfg, SCHEDULE_DYNAMIC);
    } else {
        return 0;
    }
    double t_call1 = main_now_seconds();
    double call_overhead = (t_call1 - t_call0) - res.elapsed_time;
    if (call_overhead < 0.0) call_overhead = 0.0;
    double init_sec = init_prep_seconds + call_overhead;
    double compute_sec = (res.elapsed_time > 0.0) ? res.elapsed_time : 0.0;

    char hex[MD5_DIGEST_LEN * 2 + 1];
    md5_to_hex(cfg->target_hash, hex);

    double t_io0 = main_now_seconds();
    if (res.found) {
        char cracked[MAX_PASSWORD_LENGTH + 1];
        if (generate_password(res.found_index, cfg->charset, cfg->password_length, cracked)) {
            printf("found=%d found_index=%llu password=%s target_hash=%s attempts=%llu init=%.9fs compute=%.9fs\n",
                   res.found,
                   (unsigned long long)res.found_index,
                   cracked,
                   hex,
                   (unsigned long long)res.attempts,
                   init_sec,
                   compute_sec);
            fflush(stdout);
            double io_sec = main_now_seconds() - t_io0;
            if (io_sec < 0.0) io_sec = 0.0;
            printf("timing_scope: init=%.9fs compute=%.9fs io=%.9fs total=%.9fs\n",
                   init_sec, compute_sec, io_sec, init_sec + compute_sec + io_sec);
            return 1;
        }
    }

    printf("found=%d found_index=%llu target_hash=%s attempts=%llu init=%.9fs compute=%.9fs\n",
           res.found,
           (unsigned long long)res.found_index,
           hex,
           (unsigned long long)res.attempts,
           init_sec,
           compute_sec);
    fflush(stdout);
    double io_sec = main_now_seconds() - t_io0;
    if (io_sec < 0.0) io_sec = 0.0;
    printf("timing_scope: init=%.9fs compute=%.9fs io=%.9fs total=%.9fs\n",
           init_sec, compute_sec, io_sec, init_sec + compute_sec + io_sec);
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }

    if (strcmp(argv[1], "benchmark") == 0) {
        const char *csv_path = (argc >= 3) ? argv[2] : "results/benchmark.csv";
        printf("[INFO] Running benchmark suite -> %s\n", csv_path);
        if (!run_benchmark(csv_path)) {
            fprintf(stderr, "[ERROR] Benchmark failed\n");
            return 1;
        }
        printf("[OK] Benchmark completed.\n");
        return 0;
    }

    if (strcmp(argv[1], "run") == 0) {
        if (argc < 7) {
            print_usage(argv[0]);
            return 1;
        }
        const char *mode = argv[2];
        const char *charset = argv[3];
        const char *target = argv[4];
        int threads = atoi(argv[5]);
        int chunk = atoi(argv[6]);
        int length = (int)strlen(target);

        double t_init0 = main_now_seconds();
        SearchConfig cfg;
        cfg.charset = charset;
        password_hash(target, cfg.target_hash);
        cfg.password_length = length;
        cfg.num_threads = threads;
        cfg.chunk_size = chunk;
        double init_prep = main_now_seconds() - t_init0;

        if (!execute_mode(mode, &cfg, init_prep)) {
            print_usage(argv[0]);
            return 1;
        }
        return 0;
    }

    if (strcmp(argv[1], "run-hash") == 0) {
        if (argc < 8) {
            print_usage(argv[0]);
            return 1;
        }
        const char *mode = argv[2];
        const char *charset = argv[3];
        const char *hex_hash = argv[4];
        int length = atoi(argv[5]);
        int threads = atoi(argv[6]);
        int chunk = atoi(argv[7]);

        double t_init0 = main_now_seconds();
        SearchConfig cfg;
        cfg.charset = charset;
        if (!parse_md5_hex(hex_hash, cfg.target_hash)) {
            fprintf(stderr, "[ERROR] Invalid MD5 hex hash (expected 32 hex chars)\n");
            return 1;
        }
        cfg.password_length = length;
        cfg.num_threads = threads;
        cfg.chunk_size = chunk;
        double init_prep = main_now_seconds() - t_init0;

        if (!execute_mode(mode, &cfg, init_prep)) {
            print_usage(argv[0]);
            return 1;
        }
        return 0;
    }

    print_usage(argv[0]);
    return 1;
}
