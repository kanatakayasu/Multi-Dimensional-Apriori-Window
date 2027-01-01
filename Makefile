PYTHON ?= python3

.PHONY: test test-rust test-python

# Run from the repository root. These targets do not run research benchmarks.
test: test-rust test-python

test-rust:
	cargo test --manifest-path apriori_window/Cargo.toml --locked
	cargo test --manifest-path apriori_window/Cargo.toml --locked --all-features --lib --test oned_pruning_metrics

test-python:
	$(PYTHON) -m pytest apriori_window/python experiments/thesis/tests experiments/iccde/tests experiments/taimma/tests experiments/preprocess/tests -q
