CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra -std=c11 -fopenmp -Iinclude
LDFLAGS ?= -fopenmp -lm

TARGET := parallel_password
SRCS := src/main.c src/generator.c src/sequential.c src/parallel.c src/benchmark.c
OBJS := $(SRCS:.c=.o)

.PHONY: all clean benchmark test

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

clean:
	rm -f $(OBJS) $(TARGET)
