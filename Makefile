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
ifeq ($(OS),Windows_NT)
	python build-windows.py
else
	python build-linux.py
endif

docker-run:
	docker compose --profile app run --rm syllabo

clean:
	rm -rf build dist release .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
