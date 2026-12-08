#include "dot_product.hpp"
#include "timer.hpp"
#include "vector_io.hpp"

#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

struct CliOptions {
    std::string mode        = "scaling"; // "scaling", "phases", "file", "info"
    std::string sizes_csv   = "100000,1000000,10000000,100000000";
    std::string threads_csv = "1,2,4,6,8,12,16,22";
    std::string kernels_csv = "all";
    std::string input_file;
    std::string format      = "text";    // "text" or "binary" for --mode file
    std::string csv_out;
    std::string tag         = "O3_native";
    std::string temp_dir    = "data";
    int warmup              = 1;
    int runs                = 7;
    std::uint64_t seed      = 20261208ULL;
    bool append_csv         = false;
    bool force_slow         = false;
};

std::vector<std::string> split_csv(const std::string& s) {
    std::vector<std::string> tokens;
    std::stringstream ss(s);
    std::string item;
    while (std::getline(ss, item, ',')) {
        const auto first = item.find_first_not_of(" \t\r\n");
        if (first != std::string::npos) {
            const auto last = item.find_last_not_of(" \t\r\n");
            tokens.push_back(item.substr(first, last - first + 1));
        }
    }
    return tokens;
}

std::vector<std::size_t> parse_sizes(const std::string& s) {
    std::vector<std::size_t> out;
    for (const auto& tok : split_csv(s)) {
        out.push_back(static_cast<std::size_t>(std::stoull(tok)));
    }
    return out;
}

std::vector<int> parse_ints(const std::string& s) {
    std::vector<int> out;
    for (const auto& tok : split_csv(s)) {
        out.push_back(std::stoi(tok));
    }
    return out;
}

void print_usage(const char* prog) {
    std::cout
        << "Usage: " << prog << " [options]\n"
        << "  --mode <scaling|phases|file|info>  Execution mode (default: scaling)\n"
        << "  --sizes <N1,N2,...>                Comma-separated vector sizes\n"
        << "  --threads <P1,P2,...>              Comma-separated OpenMP thread counts\n"
        << "  --kernels <all|k1,k2,...>          Kernels to benchmark (default: all)\n"
        << "  --warmup <W>                       Warm-up iterations per config (default: 1)\n"
        << "  --runs <R>                         Measured iterations per config (default: 7)\n"
        << "  --csv <path>                       Output CSV file path\n"
        << "  --append                           Append rows to existing CSV without header\n"
        << "  --tag <label>                      Scenario/compiler tag stored in CSV\n"
        << "  --input <path>                     Input file path for --mode file\n"
        << "  --format <text|binary>             Input file format for --mode file\n"
        << "  --temp-dir <dir>                   Directory for temporary binary I/O test file\n"
        << "  --seed <uint64>                    Deterministic RNG seed\n"
        << "  --force-slow                       Run slow anti-patterns even above max_recommended_n\n";
}

CliOptions parse_args(int argc, char** argv) {
    CliOptions opt;
    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        auto next_val = [&]() -> std::string {
            if (i + 1 >= argc) {
                throw std::invalid_argument("Missing value after " + arg);
            }
            return argv[++i];
        };

        if (arg == "--help" || arg == "-h") {
            print_usage(argv[0]);
            std::exit(0);
        } else if (arg == "--mode") {
            opt.mode = next_val();
        } else if (arg == "--sizes") {
            opt.sizes_csv = next_val();
        } else if (arg == "--threads") {
            opt.threads_csv = next_val();
        } else if (arg == "--kernels") {
            opt.kernels_csv = next_val();
        } else if (arg == "--warmup") {
            opt.warmup = std::stoi(next_val());
        } else if (arg == "--runs") {
            opt.runs = std::stoi(next_val());
        } else if (arg == "--csv") {
            opt.csv_out = next_val();
        } else if (arg == "--append") {
            opt.append_csv = true;
        } else if (arg == "--tag") {
            opt.tag = next_val();
        } else if (arg == "--input") {
            opt.input_file = next_val();
        } else if (arg == "--format") {
            opt.format = next_val();
        } else if (arg == "--temp-dir") {
            opt.temp_dir = next_val();
        } else if (arg == "--seed") {
            opt.seed = std::stoull(next_val());
        } else if (arg == "--force-slow") {
            opt.force_slow = true;
        } else {
            throw std::invalid_argument("Unknown option: " + arg);
        }
    }
    return opt;
}

void write_csv_header(std::ostream& os) {
    os << "tag,mode,kernel,n,threads,run_idx,alloc_ms,init_ms,io_ms,compute_ms,total_ms,"
       << "dot_result,ref_kahan,abs_error,rel_error\n";
}

void write_csv_row(std::ostream& os,
                   const std::string& tag,
                   const std::string& mode,
                   const std::string& kernel,
                   std::size_t n,
                   int threads,
                   int run_idx,
                   const dotprod::PhaseTimings& t,
                   double result,
                   double ref_kahan) {
    const double abs_err = std::fabs(result - ref_kahan);
    const double denom   = (std::fabs(ref_kahan) > 1e-30) ? std::fabs(ref_kahan) : 1.0;
    const double rel_err = abs_err / denom;

    os << tag << ","
       << mode << ","
       << kernel << ","
       << n << ","
       << threads << ","
       << run_idx << ","
       << std::fixed << std::setprecision(6)
       << t.alloc_ms << ","
       << t.init_ms << ","
       << t.io_ms << ","
       << t.compute_ms << ","
       << t.total_ms << ","
       << std::scientific << std::setprecision(15)
       << result << ","
       << ref_kahan << ","
       << abs_err << ","
       << rel_err << "\n";
}

int run_info_mode() {
    std::cout << "{\n"
              << "  \"compiler_version\": \"" << __VERSION__ << "\",\n"
              << "  \"cplusplus_std\": " << __cplusplus << ",\n"
              << "  \"openmp_version\": " << dotprod::get_omp_version() << ",\n"
              << "  \"omp_max_threads\": " << dotprod::get_omp_max_threads() << ",\n"
              << "  \"alignment_bytes\": " << dotprod::AlignedVector::kAlignment << ",\n"
              << "  \"sizeof_double\": " << sizeof(double) << "\n"
              << "}\n";
    return 0;
}

int run_file_mode(const CliOptions& opt) {
    if (opt.input_file.empty()) {
        std::cerr << "Error: --input <path> is required for --mode file\n";
        return 1;
    }

    const auto thread_list = parse_ints(opt.threads_csv);
    const int threads = thread_list.empty() ? dotprod::get_omp_max_threads() : thread_list.front();
    const std::string kernel = (opt.kernels_csv == "all") ? "omp_simd_static" : split_csv(opt.kernels_csv).front();

    dotprod::PhaseTimings timings;
    dotprod::Stopwatch total_sw;

    dotprod::AlignedVector a, b;
    double header_expected = 0.0;
    bool has_expected = false;

    dotprod::Stopwatch io_sw;
    bool ok = false;
    if (opt.format == "binary") {
        ok = dotprod::load_vectors_binary(opt.input_file, a, b);
    } else {
        ok = dotprod::load_vectors_text(opt.input_file, a, b, &header_expected, &has_expected);
    }
    timings.io_ms = io_sw.elapsed_ms();
    if (!ok) {
        std::cerr << "Error: failed to read input file: " << opt.input_file << "\n";
        return 1;
    }

    dotprod::Stopwatch comp_sw;
    const double result = dotprod::execute_kernel(kernel, a.data(), b.data(), a.size(), threads);
    timings.compute_ms = comp_sw.elapsed_ms();
    timings.total_ms   = total_sw.elapsed_ms();

    const double ref_kahan = has_expected
        ? header_expected
        : dotprod::dot_seq_kahan(a.data(), b.data(), a.size());
    const double abs_err = std::fabs(result - ref_kahan);
    const double rel_err = abs_err / ((std::fabs(ref_kahan) > 1e-30) ? std::fabs(ref_kahan) : 1.0);

    std::cout << std::fixed << std::setprecision(6)
              << "File      : " << opt.input_file << " (" << opt.format << ", N=" << a.size() << ")\n"
              << "Kernel    : " << kernel << " (threads=" << threads << ")\n"
              << "I/O Time  : " << timings.io_ms << " ms\n"
              << "Compute   : " << timings.compute_ms << " ms\n"
              << "Total     : " << timings.total_ms << " ms\n"
              << std::scientific << std::setprecision(15)
              << "Result    : " << result << "\n"
              << "Reference : " << ref_kahan << "\n"
              << "Rel Error : " << rel_err << "\n";
    return 0;
}

int run_scaling_mode(const CliOptions& opt, std::ostream& csv_os) {
    const auto sizes   = parse_sizes(opt.sizes_csv);
    const auto threads = parse_ints(opt.threads_csv);

    std::vector<dotprod::KernelSpec> selected_kernels;
    if (opt.kernels_csv == "all") {
        selected_kernels = dotprod::get_all_kernels();
    } else {
        const auto names = split_csv(opt.kernels_csv);
        for (const auto& name : names) {
            bool found = false;
            for (const auto& spec : dotprod::get_all_kernels()) {
                if (spec.name == name) {
                    selected_kernels.push_back(spec);
                    found = true;
                    break;
                }
            }
            if (!found) {
                throw std::invalid_argument("Unknown kernel in --kernels: " + name);
            }
        }
    }

    volatile double anti_dce_sink = 0.0;

    for (std::size_t n : sizes) {
        std::cout << "[Scaling] N = " << n << " ("
                  << std::fixed << std::setprecision(2)
                  << (2.0 * static_cast<double>(n) * sizeof(double)) / (1024.0 * 1024.0)
                  << " MiB for 2 vectors)...\n";

        // Allocate once per N, re-initialize with target thread count for realistic page/cache state
        dotprod::Stopwatch alloc_sw;
        dotprod::AlignedVector a(n), b(n);
        const double base_alloc_ms = alloc_sw.elapsed_ms();

        dotprod::Stopwatch seq_init_sw;
        dotprod::init_vectors_sequential(a, b, opt.seed);
        const double seq_init_ms = seq_init_sw.elapsed_ms();

        const double ref_kahan = dotprod::dot_seq_kahan(a.data(), b.data(), n);

        for (const auto& spec : selected_kernels) {
            if (!opt.force_slow && spec.max_recommended_n > 0 && n > spec.max_recommended_n) {
                continue;
            }

            if (!spec.is_parallel) {
                for (int w = 0; w < opt.warmup; ++w) {
                    anti_dce_sink = dotprod::execute_kernel(spec.name, a.data(), b.data(), n, 1);
                }
                for (int r = 1; r <= opt.runs; ++r) {
                    dotprod::PhaseTimings pt;
                    pt.alloc_ms = base_alloc_ms;
                    pt.init_ms  = seq_init_ms;
                    pt.io_ms    = 0.0;

                    dotprod::Stopwatch comp_sw;
                    const double val = dotprod::execute_kernel(spec.name, a.data(), b.data(), n, 1);
                    pt.compute_ms = comp_sw.elapsed_ms();
                    pt.total_ms   = pt.alloc_ms + pt.init_ms + pt.io_ms + pt.compute_ms;

                    anti_dce_sink = val;
                    write_csv_row(csv_os, opt.tag, "scaling", spec.name, n, 1, r, pt, val, ref_kahan);
                }
            } else {
                for (int p : threads) {
                    // First-touch parallel init matching thread count p
                    dotprod::Stopwatch par_init_sw;
                    dotprod::init_vectors_parallel(a, b, p, opt.seed);
                    const double par_init_ms = par_init_sw.elapsed_ms();

                    for (int w = 0; w < opt.warmup; ++w) {
                        anti_dce_sink = dotprod::execute_kernel(spec.name, a.data(), b.data(), n, p);
                    }
                    for (int r = 1; r <= opt.runs; ++r) {
                        dotprod::PhaseTimings pt;
                        pt.alloc_ms = base_alloc_ms;
                        pt.init_ms  = par_init_ms;
                        pt.io_ms    = 0.0;

                        dotprod::Stopwatch comp_sw;
                        const double val = dotprod::execute_kernel(spec.name, a.data(), b.data(), n, p);
                        pt.compute_ms = comp_sw.elapsed_ms();
                        pt.total_ms   = pt.alloc_ms + pt.init_ms + pt.io_ms + pt.compute_ms;

                        anti_dce_sink = val;
                        write_csv_row(csv_os, opt.tag, "scaling", spec.name, n, p, r, pt, val, ref_kahan);
                    }
                }
            }
        }
    }

    (void)anti_dce_sink;
    return 0;
}

int run_phases_mode(const CliOptions& opt, std::ostream& csv_os) {
    const auto sizes   = parse_sizes(opt.sizes_csv);
    const auto threads = parse_ints(opt.threads_csv);
    volatile double anti_dce_sink = 0.0;

    for (std::size_t n : sizes) {
        std::cout << "[Phases] Measuring end-to-end Init / Disk I/O / Compute scopes for N = " << n << "...\n";

        // Prepare binary input file on disk once so we can measure realistic disk read + result write I/O
        const std::string bin_path = opt.temp_dir + "/bench_tmp_" + std::to_string(n) + ".bin";
        const std::string out_path = opt.temp_dir + "/bench_out_" + std::to_string(n) + ".txt";
        double ref_kahan = 0.0;
        {
            dotprod::AlignedVector prep_a(n), prep_b(n);
            dotprod::init_vectors_parallel(prep_a, prep_b, dotprod::get_omp_max_threads(), opt.seed);
            ref_kahan = dotprod::dot_seq_kahan(prep_a.data(), prep_b.data(), n);
            if (!dotprod::save_vectors_binary(bin_path, prep_a, prep_b)) {
                std::cerr << "Error: failed to create temporary binary dataset at " << bin_path << "\n";
                return 1;
            }
        }

        for (int p : threads) {
            // Sub-scenario 1: End-to-end with Sequential Initialization + Parallel SIMD Compute
            for (int r = 1; r <= opt.runs; ++r) {
                dotprod::PhaseTimings pt;
                dotprod::Stopwatch total_sw;

                dotprod::Stopwatch alloc_sw;
                dotprod::AlignedVector a(n), b(n);
                pt.alloc_ms = alloc_sw.elapsed_ms();

                dotprod::Stopwatch init_sw;
                dotprod::init_vectors_sequential(a, b, opt.seed);
                pt.init_ms = init_sw.elapsed_ms();

                dotprod::Stopwatch comp_sw;
                const double val = dotprod::dot_omp_simd_static(a.data(), b.data(), n, p);
                pt.compute_ms = comp_sw.elapsed_ms();

                dotprod::Stopwatch io_sw;
                {
                    std::ofstream out(out_path);
                    out << std::setprecision(17) << val << "\n";
                }
                pt.io_ms    = io_sw.elapsed_ms();
                pt.total_ms = total_sw.elapsed_ms();

                anti_dce_sink = val;
                write_csv_row(csv_os, opt.tag, "phase_seq_init", "omp_simd_static", n, p, r, pt, val, ref_kahan);
            }

            // Sub-scenario 2: End-to-end with Parallel First-Touch Initialization + Parallel SIMD Compute
            for (int r = 1; r <= opt.runs; ++r) {
                dotprod::PhaseTimings pt;
                dotprod::Stopwatch total_sw;

                dotprod::Stopwatch alloc_sw;
                dotprod::AlignedVector a(n), b(n);
                pt.alloc_ms = alloc_sw.elapsed_ms();

                dotprod::Stopwatch init_sw;
                dotprod::init_vectors_parallel(a, b, p, opt.seed);
                pt.init_ms = init_sw.elapsed_ms();

                dotprod::Stopwatch comp_sw;
                const double val = dotprod::dot_omp_simd_static(a.data(), b.data(), n, p);
                pt.compute_ms = comp_sw.elapsed_ms();

                dotprod::Stopwatch io_sw;
                {
                    std::ofstream out(out_path);
                    out << std::setprecision(17) << val << "\n";
                }
                pt.io_ms    = io_sw.elapsed_ms();
                pt.total_ms = total_sw.elapsed_ms();

                anti_dce_sink = val;
                write_csv_row(csv_os, opt.tag, "phase_par_init", "omp_simd_static", n, p, r, pt, val, ref_kahan);
            }

            // Sub-scenario 3: End-to-end with Binary File Disk Read + Parallel SIMD Compute + File Write
            for (int r = 1; r <= opt.runs; ++r) {
                dotprod::PhaseTimings pt;
                dotprod::Stopwatch total_sw;

                dotprod::AlignedVector a, b;
                dotprod::Stopwatch io_read_sw;
                if (!dotprod::load_vectors_binary(bin_path, a, b)) {
                    std::cerr << "Error: failed reading binary dataset " << bin_path << "\n";
                    return 1;
                }
                const double read_ms = io_read_sw.elapsed_ms();

                dotprod::Stopwatch comp_sw;
                const double val = dotprod::dot_omp_simd_static(a.data(), b.data(), n, p);
                pt.compute_ms = comp_sw.elapsed_ms();

                dotprod::Stopwatch io_write_sw;
                {
                    std::ofstream out(out_path);
                    out << std::setprecision(17) << val << "\n";
                }
                pt.io_ms    = read_ms + io_write_sw.elapsed_ms();
                pt.total_ms = total_sw.elapsed_ms();

                anti_dce_sink = val;
                write_csv_row(csv_os, opt.tag, "phase_disk_io", "omp_simd_static", n, p, r, pt, val, ref_kahan);
            }
        }

        std::remove(bin_path.c_str());
        std::remove(out_path.c_str());
    }

    (void)anti_dce_sink;
    return 0;
}

} // namespace

int main(int argc, char** argv) {
    try {
        const CliOptions opt = parse_args(argc, argv);

        if (opt.mode == "info") {
            return run_info_mode();
        }
        if (opt.mode == "file") {
            return run_file_mode(opt);
        }

        std::ofstream file_stream;
        std::ostream* out_ptr = &std::cout;
        if (!opt.csv_out.empty()) {
            const auto flags = opt.append_csv ? (std::ios::out | std::ios::app)
                                              : (std::ios::out | std::ios::trunc);
            file_stream.open(opt.csv_out, flags);
            if (!file_stream.is_open()) {
                std::cerr << "Error: cannot open CSV output path: " << opt.csv_out << "\n";
                return 1;
            }
            out_ptr = &file_stream;
        }

        if (!opt.append_csv) {
            write_csv_header(*out_ptr);
        }

        if (opt.mode == "scaling") {
            return run_scaling_mode(opt, *out_ptr);
        }
        if (opt.mode == "phases") {
            return run_phases_mode(opt, *out_ptr);
        }

        std::cerr << "Error: unknown --mode '" << opt.mode << "'\n";
        return 1;
    } catch (const std::exception& ex) {
        std::cerr << "Fatal error: " << ex.what() << "\n";
        return 1;
    }
}
