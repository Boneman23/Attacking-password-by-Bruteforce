#include "benchmark.h"
#include "generator.h"
#include "parallel.h"
#include "sequential.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void print_usage(const char *prog) {
    fprintf(stderr,
            "Usage:\n"
            "  %s benchmark [csv_path]\n"
            "  %s run <seq|static|dynamic> <charset> <target> <threads> <chunk_size>\n",
            prog, prog);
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

        SearchConfig cfg = {
            .charset = charset,
            .target = target,
            .password_length = length,
            .num_threads = threads,
            .chunk_size = chunk
        };

        Result res;
        if (strcmp(mode, "seq") == 0) {
            res = run_sequential(&cfg);
        } else if (strcmp(mode, "static") == 0) {
            res = run_parallel(&cfg, SCHEDULE_STATIC);
        } else if (strcmp(mode, "dynamic") == 0) {
            res = run_parallel(&cfg, SCHEDULE_DYNAMIC);
        } else {
            print_usage(argv[0]);
            return 1;
        }

        printf("found=%d found_index=%llu attempts=%llu elapsed=%.9fs\n",
               res.found,
               (unsigned long long)res.found_index,
               (unsigned long long)res.attempts,
               res.elapsed_time);
        return 0;
    }

    print_usage(argv[0]);
    return 1;
}
