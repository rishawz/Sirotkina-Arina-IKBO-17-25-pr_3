PYTHON ?= python3
INPUT ?= examples/server.cfg
OUTPUT ?= out.xml

.PHONY: install test run examples

install:
	$(PYTHON) -m pip install -r requirements.txt

test:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v

run:
	PYTHONPATH=src $(PYTHON) -m confconv --input $(INPUT) --output $(OUTPUT)

examples:
	for name in server course warehouse; do \
	    PYTHONPATH=src $(PYTHON) -m confconv \
	        --input examples/$$name.cfg --output examples/$$name.xml; \
	done
