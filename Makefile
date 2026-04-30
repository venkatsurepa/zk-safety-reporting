# Makefile for zk-safety-reporting (Unix/macOS).
# Windows users without make: see README.md "Quickstart (Windows or no make)".

PYTHON ?= python

.PHONY: install test sim sim-quick figures clean all

install:
	pip install -e .[dev]

test:
	pytest tests/ -v

sim:
	$(PYTHON) -m sim.validate_all

sim-quick:
	$(PYTHON) -m sim.validate_all --quick

figures:
	$(PYTHON) -m sim.figures

clean:
	rm -rf sim/results/*.json sim/figures/*.png

all: install test sim figures
