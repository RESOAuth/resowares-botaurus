PYTHON ?= python3
XQ := XQ - XIAO and QT Py
PY = $(if $(wildcard .venv/bin/python),.venv/bin/python,$(PYTHON))

.PHONY: setup open check family-check previews sma-previews review pcbway
setup:
	$(PYTHON) -m venv .venv
	.venv/bin/python -m pip install -r "$(XQ)/scripts/requirements.txt"
	kicad-cli version

open:
	$(MAKE) -C "$(XQ)" open

check: family-check
family-check:
	$(PY) tools/sma/verify.py
	$(PY) "$(XQ)/scripts/botaurus.py" check
	$(PY) "PI - Raspberry Pi/verification/check.py"
	$(PY) "PI - Raspberry Pi/docs/sma/verify.py"
	$(PY) panel/check.py
	$(PY) panel/dfm.py --replot

previews: sma-previews
sma-previews:
	$(PY) tools/sma/gallery.py
	$(PY) "OL - Olimex ESP32-P4/docs/fit/render.py"
	$(PY) tools/sma/copper.py
	$(PY) tools/sma/family_copper.py
	$(PY) tools/sma/contacts.py
	$(PY) "PI - Raspberry Pi/verification/radio_contacts.py"

review: pcbway
pcbway:
	$(PY) tools/sma/verify.py
	$(PY) tools/sma/packages.py
	$(PY) "$(XQ)/scripts/botaurus.py" check
	cp "$(XQ)/build/verification/checks.json" "$(XQ)/verification/"
	$(PY) "$(XQ)/scripts/expander.py"
	$(PY) panel/dfm.py --replot
