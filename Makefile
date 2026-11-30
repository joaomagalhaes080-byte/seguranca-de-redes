CC = cc
PYTHON ?= python3
CPPFLAGS ?=
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -Werror -O0
LDFLAGS ?=
PROGRAMS = ContadorVogais NumPrim SomaDigts fatorialate20 fibonacci
BIN_DIR = build/baseline
SAN_DIR = build/sanitized
SAN_FLAGS = -fsanitize=undefined -fno-sanitize-recover=undefined

.PHONY: all test test-sanitize test-harness clean

all: $(PROGRAMS:%=$(BIN_DIR)/%)

$(BIN_DIR)/%: %.c Makefile
	@mkdir -p $(BIN_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $< $(LDFLAGS) -o $@

$(SAN_DIR)/%: %.c Makefile
	@mkdir -p $(SAN_DIR)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(SAN_FLAGS) $< $(LDFLAGS) -o $@

test: all
	$(PYTHON) tests/test_baselines.py --bin-dir $(BIN_DIR)

test-sanitize: $(PROGRAMS:%=$(SAN_DIR)/%)
	$(PYTHON) tests/test_baselines.py --bin-dir $(SAN_DIR)

test-harness:
	$(PYTHON) -m unittest discover -s tests -p 'test_harness.py' -v

clean:
	rm -rf $(BIN_DIR) $(SAN_DIR)
