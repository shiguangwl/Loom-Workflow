#!/bin/sh
# Optional user-level installer & detector for Git Worktree CoW cache reuse.
set -eu

SRC_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
CONF_ROOT="${XDG_CONFIG_HOME:-$HOME/.config}"
CONF_DIR="$CONF_ROOT/git-worktree-cow"
BIN_DIR="$HOME/.local/bin"
LIBEXEC_DIR="$HOME/.local/libexec"
OS="${GIT_WORKTREE_COW_OS_OVERRIDE:-$(uname -s)}"

check_cow_fs() {
  target_dir="${1:-$PWD}"
  if ! command -v python3 >/dev/null 2>&1; then
    echo "no"
    return 0
  fi
  case "$OS" in
    Darwin)
      python3 - "$target_dir" "$HOME" <<'PY'
import ctypes, os, struct, sys

class AttrList(ctypes.Structure):
    _fields_ = [
        ("bitmapcount", ctypes.c_ushort),
        ("reserved", ctypes.c_ushort),
        ("commonattr", ctypes.c_uint32),
        ("volattr", ctypes.c_uint32),
        ("dirattr", ctypes.c_uint32),
        ("fileattr", ctypes.c_uint32),
        ("forkattr", ctypes.c_uint32),
    ]

libc = ctypes.CDLL("libc.dylib")
def ok(path):
    if not path or not os.path.exists(path):
        return False
    al = AttrList(5, 0, 0, 0x80020000, 0, 0, 0)
    buf = ctypes.create_string_buffer(128)
    if libc.getattrlist(os.fsencode(path), ctypes.byref(al), buf, len(buf), 0) != 0:
        return False
    _, _, cap1, _, _, _, val1, _, _ = struct.unpack("=9I", buf.raw[:36])
    return bool((cap1 & 0x00010000) and (val1 & 0x00010000))

print("yes" if (ok(sys.argv[1]) or ok(sys.argv[2])) else "no")
PY
      ;;
    Linux)
      probe_base=""
      if [ -d "$target_dir" ] && [ -w "$target_dir" ]; then
        probe_base="$target_dir"
      elif [ -d "$HOME" ] && [ -w "$HOME" ]; then
        probe_base="$HOME"
      fi
      if [ -z "$probe_base" ]; then
        echo "no"
        return 0
      fi
      probe_tmp=$(mktemp -d "$probe_base/.cow-check.XXXXXX" 2>/dev/null || true)
      if [ -z "$probe_tmp" ]; then
        echo "no"
        return 0
      fi
      printf 'x' > "$probe_tmp/a"
      if cp --reflink=always "$probe_tmp/a" "$probe_tmp/b" >/dev/null 2>&1; then
        rm -rf "$probe_tmp"
        echo "yes"
      else
        rm -rf "$probe_tmp"
        echo "no"
      fi
      ;;
    *)
      echo "no"
      ;;
  esac
}

path_has_local_first() {
  path_str="$1"
  old_ifs=$IFS
  IFS=:
  for dir in $path_str; do
    [ -z "$dir" ] && dir="."
    if [ "$dir" = "$BIN_DIR" ] || [ "$dir" -ef "$BIN_DIR" ] 2>/dev/null; then
      IFS=$old_ifs
      return 0
    fi
    if [ -x "$dir/git" ] && [ ! -d "$dir/git" ]; then
      IFS=$old_ifs
      return 1
    fi
  done
  IFS=$old_ifs
  return 1
}

is_zsh_env() {
  command -v zsh >/dev/null 2>&1 || return 1
  if [ "$OS" = "Darwin" ]; then
    return 0
  fi
  case "${SHELL:-}" in
    */zsh) return 0 ;;
    *) return 1 ;;
  esac
}

is_path_ready() {
  if is_zsh_env; then
    zsh_c_path=$(zsh -c 'printf "%s" "$PATH"' 2>/dev/null || printf '%s' "$PATH")
    path_has_local_first "$zsh_c_path" || return 1
    zsh_lc_path=$(zsh -lc 'printf "%s" "$PATH"' 2>/dev/null || printf '%s' "$PATH")
    path_has_local_first "$zsh_lc_path"
    return $?
  fi
  path_has_local_first "$PATH"
}

ensure_rc_path() {
  rc_file="$1"
  if [ -f "$rc_file" ] && grep -q '# >>> git-worktree-cow >>>' "$rc_file" 2>/dev/null; then
    return 0
  fi
  mkdir -p "$(dirname -- "$rc_file")"
  cat >> "$rc_file" <<'EOF'

# >>> git-worktree-cow >>>
case "$PATH:" in
  "$HOME/.local/bin:"*) ;;
  *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
# <<< git-worktree-cow <<<
EOF
}

cmd_check() {
  target_dir="${1:-$PWD}"
  cow_fs=$(check_cow_fs "$target_dir")
  if is_path_ready; then
    path_ready="yes"
  else
    path_ready="no"
  fi

  if [ -f "$CONF_DIR/declined" ]; then
    status="declined"
  elif [ -x "$LIBEXEC_DIR/git-worktree-cow" ] || [ -e "$BIN_DIR/git" ]; then
    status="already_configured"
  elif [ "$cow_fs" = "yes" ]; then
    status="eligible"
  else
    status="unsupported"
  fi

  printf 'status=%s\nos=%s\ncow_fs=%s\npath_ready=%s\n' "$status" "$OS" "$cow_fs" "$path_ready"
}

cmd_install() {
  target_dir="${1:-$PWD}"
  cow_fs=$(check_cow_fs "$target_dir")
  if [ "$cow_fs" != "yes" ]; then
    echo "install.sh: current OS/filesystem ($OS) does not support CoW cloning" >&2
    exit 1
  fi
  if [ -e "$BIN_DIR/git" ] && ! grep -q 'git-worktree-cow' "$BIN_DIR/git" 2>/dev/null; then
    echo "install.sh: $BIN_DIR/git already exists and is not managed by git-worktree-cow" >&2
    exit 1
  fi

  mkdir -p "$BIN_DIR" "$LIBEXEC_DIR" "$CONF_DIR"
  cp "$SRC_DIR/git" "$BIN_DIR/git"
  chmod +x "$BIN_DIR/git"
  cp "$SRC_DIR/git-worktree-cow" "$LIBEXEC_DIR/git-worktree-cow"
  chmod +x "$LIBEXEC_DIR/git-worktree-cow"

  if [ ! -f "$CONF_DIR/config.json" ] && [ ! -f "$CONF_DIR/config.toml" ]; then
    cp "$SRC_DIR/config.json" "$CONF_DIR/config.json"
  fi
  rm -f "$CONF_DIR/declined"

  if ! is_path_ready; then
    if is_zsh_env; then
      ensure_rc_path "$HOME/.zshenv"
      ensure_rc_path "$HOME/.zprofile"
    fi
    if [ "$OS" = "Linux" ]; then
      if [ -f "$HOME/.bash_profile" ]; then
        ensure_rc_path "$HOME/.bash_profile"
      else
        ensure_rc_path "$HOME/.profile"
      fi
    fi
  fi

  PATH="$BIN_DIR:$PATH" "$BIN_DIR/git" --version >/dev/null
  echo "installed git-worktree-cow to $BIN_DIR/git"
}

cmd_decline() {
  mkdir -p "$CONF_DIR"
  printf 'declined\n' > "$CONF_DIR/declined"
  echo "recorded opt-out in $CONF_DIR/declined"
}

case "${1:-}" in
  --check)
    cmd_check "${2:-$PWD}"
    ;;
  --install)
    cmd_install "${2:-$PWD}"
    ;;
  --decline)
    cmd_decline
    ;;
  *)
    echo "usage: install.sh [--check [dir] | --install [dir] | --decline]" >&2
    exit 2
    ;;
esac
