CC ?= gcc
CFLAGS ?= -O3 -fPIC -std=c11 -Wall -Wextra
LDFLAGS ?= -shared
OMPFLAGS ?= -fopenmp

LIBS = libgap_filter.so libscan_window.so

.PHONY: all clean

all: $(LIBS)

libgap_filter.so: gap_filter.c
	$(CC) $(CFLAGS) $(OMPFLAGS) $(LDFLAGS) -o $@ $< -lm

libscan_window.so: scan_window.c
	$(CC) $(CFLAGS) $(OMPFLAGS) $(LDFLAGS) -o $@ $< -lm

clean:
	rm -f $(LIBS)
