PYTHON ?= python3

.PHONY: test test-rust test-python

# Run from the repository root. These targets do not run research benchmarks.
test: test-rust test-python

test-rust:
	cargo test --manifest-path apriori_window_1d/Cargo.toml --locked
	cargo test --manifest-path apriori_window_md/Cargo.toml --locked
	cargo test --manifest-path apriori_window_pair/Cargo.toml --locked

test-python:
	$(PYTHON) -m pytest apriori_window_md/python/tests experiments/thesis/tests apriori_window_pair/python/tests experiments/iccde/tests experiments/taimma/tests experiments/preprocess/tests -q
