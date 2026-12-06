CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude
LDFLAGS ?= -fopenmp -lm

TARGET := parallel_password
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
	$(CC) $(CFLAGS) src/generator.c tests/test_generator.c -o test_generator $(LDFLAGS)
	./test_generator
	$(CC) $(CFLAGS) src/generator.c src/sequential.c src/hash.c tests/test_sequential.c -o test_sequential $(LDFLAGS)
	./test_sequential
	$(CC) $(CFLAGS) src/generator.c src/hash.c src/parallel.c tests/test_parallel.c -o test_parallel $(LDFLAGS)
	./test_parallel

clean:
	rm -f $(OBJS) $(TARGET) test_generator test_sequential test_parallel
