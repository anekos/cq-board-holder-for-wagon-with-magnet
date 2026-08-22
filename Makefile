.PHONY: interactive
interactive:
	uv run board-holder -- interactive

.PHONY: build
build:
	axe src/**/*.py -- uv run board-holder -- build

.PHONY: watch
watch:
	axe src/**/*.py -- uv run board-holder -- build --show

.PHONY: setup
setup:
	uv sync
	uv run pre-commit install
