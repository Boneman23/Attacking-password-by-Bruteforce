#ifndef BENCHMARK_H
#define BENCHMARK_H

#include "common.h"

int run_benchmark(const char *csv_path);

int export_result(const char *csv_path,
                  const SearchConfig *config,
                  const char *algorithm,
                  const char *schedule,
                  const Result *result);

#endif
