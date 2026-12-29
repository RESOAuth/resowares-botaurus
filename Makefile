PYTHON ?= python3
.PHONY: setup open check previews review pcbway
setup open check previews review pcbway:
	$(MAKE) -C "XQ - XIAO and QT Py" $@

.PHONY: family-check
family-check:
	$(PYTHON) panel/check.py
	$(PYTHON) panel/dfm.py
