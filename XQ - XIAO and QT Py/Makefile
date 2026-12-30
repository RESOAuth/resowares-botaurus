PYTHON ?= python3
PY = $(if $(wildcard .venv/bin/python),.venv/bin/python,$(PYTHON))
PROJECT = design/RESOWares-Botaurus-XQ.kicad_pro

.PHONY: setup open check previews review pcbway
setup:
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -r scripts/requirements.txt
	kicad-cli version

open:
	@if [ "$$(uname)" = Darwin ]; then open "$(PROJECT)"; else kicad "$(PROJECT)"; fi

check:
	$(PY) scripts/botaurus.py check

previews:
	$(PY) ../tools/sma/gallery.py

review pcbway: check
	$(PY) ../tools/sma/packages.py XQ
	cp build/verification/checks.json verification/
	$(PY) scripts/expander.py
