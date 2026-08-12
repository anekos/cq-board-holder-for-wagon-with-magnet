.PHONY: watch
watch:
	axe src/**/*.py -- uv run board-holder -- build --show

.PHONY: build
build:
	axe src/**/*.py -- uv run board-holder -- build
