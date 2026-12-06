
PY ?= python3
export PYTHONPATH := src

.PHONY: run test check bench

run:
	$(PY) -m vsafe run

test:
	$(PY) -m unittest discover -s tests -t . -v

check: test run

bench:
	$(PY) -m vsafe bench --n 100000 --workers 1
