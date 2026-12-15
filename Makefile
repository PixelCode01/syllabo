.PHONY: help install test run build docker-run clean

help:
	@echo "make install     install dependencies"
	@echo "make test        run the test suite"
	@echo "make run         start the interactive app"
	@echo "make build       build a standalone binary for this OS"
	@echo "make docker-run  run the app in Docker"
	@echo "make clean       remove build output and caches"

install:
	pip install -r requirements.txt pytest

test:
	python -m pytest

run:
	python main.py

build:
	pip install pyinstaller
	python scripts/build_exe.py

docker-run:
	docker compose run --rm syllabo

clean:
	rm -rf build dist release .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
