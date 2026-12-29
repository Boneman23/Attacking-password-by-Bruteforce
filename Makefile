CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude
LDFLAGS ?= -fopenmp -lm

ifeq ($(OS),Windows_NT)
    EXE := .exe
    RM := powershell -NoProfile -Command "Remove-Item -Force -ErrorAction SilentlyContinue
    RM_END := "
else
    EXE :=
    RM := rm -f
    RM_END :=
endif

TARGET := parallel_password$(EXE)
SRCS := src/main.c src/generator.c src/sequential.c src/parallel.c src/benchmark.c src/hash.c
OBJS := $(SRCS:.c=.o)

.PHONY: all clean benchmark test unit-test

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(CFLAGS) -o $@ $(OBJS) $(LDFLAGS)

src/%.o: src/%.c
	$(CC) $(CFLAGS) -c $< -o $@

benchmark: $(TARGET)
	./$(TARGET) benchmark results/benchmark.csv

test: $(TARGET)
	./$(TARGET) run seq 0123 0012 1 1
	./$(TARGET) run static 0123 0012 2 1
	./$(TARGET) run dynamic 0123 0012 2 1

unit-test:
	$(CC) $(CFLAGS) src/generator.c tests/test_generator.c -o test_generator$(EXE) $(LDFLAGS)
	./test_generator$(EXE)
	$(CC) $(CFLAGS) src/generator.c src/sequential.c src/hash.c tests/test_sequential.c -o test_sequential$(EXE) $(LDFLAGS)
	./test_sequential$(EXE)
	$(CC) $(CFLAGS) src/generator.c src/hash.c src/parallel.c tests/test_parallel.c -o test_parallel$(EXE) $(LDFLAGS)
	./test_parallel$(EXE)

clean:
ifeq ($(OS),Windows_NT)
	powershell -NoProfile -Command "Remove-Item -Force -ErrorAction SilentlyContinue src/*.o, parallel_password.exe, test_generator.exe, test_sequential.exe, test_parallel.exe; if (Test-Path build) { Remove-Item -Recurse -Force build }"
else
	rm -f $(OBJS) $(TARGET) test_generator test_sequential test_parallel
	rm -rf build
endif
