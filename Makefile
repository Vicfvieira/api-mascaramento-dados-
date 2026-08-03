.PHONY: install lint format typecheck test check

install:
	pip install -r requirements-dev.txt

lint:
	ruff check app tests

format:
	black app tests
	ruff check --fix app tests

typecheck:
	mypy app tests

test:
	pytest -v

check: lint typecheck test
