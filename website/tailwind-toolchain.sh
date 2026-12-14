# The pinned Tailwind + daisyUI toolchain, sourced by fetch-tailwind.sh and
# build-tailwind.sh and read by core/tests/test_stylesheet_build.py.
# Change a version only together with every checksum and a rebuilt, committed
# style.tw.css. See docs/logbook.md.

TAILWIND_VERSION=4.3.5
DAISYUI_VERSION=5.8.3

# The standalone binary's release asset for this machine.
tw_asset() {
  case "$(uname -s)-$(uname -m)" in
    Linux-aarch64|Linux-arm64)  echo "tailwindcss-linux-arm64" ;;
    Linux-x86_64)               echo "tailwindcss-linux-x64" ;;
    Darwin-arm64)               echo "tailwindcss-macos-arm64" ;;
    Darwin-x86_64)              echo "tailwindcss-macos-x64" ;;
    *) return 1 ;;
  esac
}

# SHA-256 of each release asset (tailwind: the release's sha256sums.txt).
pinned_sha() {
  case "$1" in
    tailwindcss-linux-arm64)  echo "ffcd0d21dbd7c605dc12743ff0c0b47debc963c86b399674084c1c8f2c96ecad" ;;
    tailwindcss-linux-x64)    echo "e47695cee3f0d90623a91f3939b08bdee610eb5ad99340adff9d4145b284d6cc" ;;
    tailwindcss-macos-arm64)  echo "f3f4f5d1727e2b693b8f1c9a1492b5dd87008c86ea286bee1589cb458e6235fc" ;;
    tailwindcss-macos-x64)    echo "a63702686a3ed048b3135d84a73be49ea9d47f880c9b20e54b3ef60934ad8cdf" ;;
    daisyui.mjs)              echo "b1e758e7a719ca213ec51b2ebcc58678dd5b79a845b2853cb8a7426b53680762" ;;
    daisyui-theme.mjs)        echo "e3dc6a029c5e98dadb1eb108aa7559dfc6dbe35b0334677093ce044f93e3197c" ;;
    *) return 1 ;;
  esac
}

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | cut -d' ' -f1
  else
    shasum -a 256 "$1" | cut -d' ' -f1
  fi
}

# Print every local toolchain file that is missing or not the pinned one;
# fail if there is any.
check_toolchain() {
  local css_dir="$1" asset bad=0
  asset="$(tw_asset)" || { echo "unrecognised platform $(uname -s)-$(uname -m)"; return 1; }
  for pair in "tailwindcss:$asset" "daisyui.mjs:daisyui.mjs" "daisyui-theme.mjs:daisyui-theme.mjs"; do
    local file="$css_dir/${pair%%:*}" name="${pair#*:}"
    if [ ! -f "$file" ]; then
      echo "missing $file"; bad=1
    elif [ "$(sha256_of "$file")" != "$(pinned_sha "$name")" ]; then
      echo "$file is not the pinned $name"; bad=1
    fi
  done
  return $bad
}

# Drop daisyUI's `:root:has(input.theme-controller[...]:checked),` from each theme
# selector: theme.js sets data-theme, and the :has() makes every style pass re-scan
# the page. Run on every build, test included. See docs/logbook.md.
strip_theme_controller() {
  sed 's/:root:has(input\.theme-controller\[value=[^]]*\]:checked),//g' "$1" > "$1.tmp" && mv "$1.tmp" "$1"
}

# Drop daisyUI's five `:root:has(.modal...){--page-scroll-lock: }` rules: no page
# uses its `.modal` class (our dialogs are native), and they cost every style pass.
# Run on every build, test included. See docs/logbook.md.
strip_modal_scroll_lock() {
  sed 's/:root:has(\.modal[^{]*){--page-scroll-lock: }//g' "$1" > "$1.tmp" && mv "$1.tmp" "$1"
}
