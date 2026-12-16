# Apps and CLI tools the configs in this repo need. Installed by `make deps`, which
# installs whatever is missing but never upgrades what's already there.
tap "nikitabobko/tap"

cask "ghostty"
cask "hammerspoon"
cask "nikitabobko/tap/aerospace"

brew "gitleaks"
brew "neovim"
brew "ripgrep"
brew "tmux"
brew "tree-sitter-cli"

# Only when npm isn't already provided by something else, such as nvm.
brew "node" unless system({ "PATH" => ENV.fetch("HOMEBREW_PATH", ENV["PATH"]) }, "command -v npm >/dev/null 2>&1")
