VENV := venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

all: install run

install:
	@echo "Creating venv and installing packages..."
	@test -d $(VENV) || python3 -m venv $(VENV)
	@$(PIP) install --upgrade pip
	@$(PIP) install pymssql

run:
	@echo "Running the project..."
	@$(PY) main.py

clean:
	@echo "Cleaning up..."
	rm -rf __pycache__ *.pyc $(VENV)
