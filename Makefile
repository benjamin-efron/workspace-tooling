# Entry point only: each tool's logic lives in its install.py.
# Tools are installed in this order; hammerspoon comes before the tools that call it.
TOOLS := hammerspoon aerospace tmux neovim claude

# On a new machine Homebrew may not be on PATH yet. Appended so it doesn't shadow nvm.
export PATH := $(PATH):/opt/homebrew/bin

.DEFAULT_GOAL := help
.NOTPARALLEL:
.PHONY: help all deps githooks checklist $(TOOLS)

help:
	@echo "make all        install missing dependencies, then every tool"
	@echo "make <tool>     reinstall one tool: $(TOOLS)"
	@echo "make deps       install missing Homebrew packages (never upgrades)"
	@echo "make githooks   enable this repo's secret-scanning git hooks"
	@echo "make checklist  show the setup steps that can't be automated"

all: deps githooks $(TOOLS) checklist

deps:
	@command -v brew >/dev/null || { echo "ERROR: Homebrew is not installed. See https://brew.sh"; exit 1; }
	@echo "==> deps"
	@brew bundle install --no-upgrade --file=Brewfile

githooks:
	@echo "==> githooks"
	@git config core.hooksPath .githooks

$(TOOLS):
	@echo "==> $@"
	@python3 $@/install.py

checklist:
	@python3 checklist.py
