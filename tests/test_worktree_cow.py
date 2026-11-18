"""Tests for extras/worktree-cow detector, installer, and CoW cache cloning."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(__file__).resolve().parents[1]
COW_DIR = SOURCE / "extras" / "worktree-cow"
INSTALL_SH = COW_DIR / "install.sh"


def parse_kv(output: str) -> dict[str, str]:
    result = {}
    for line in output.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            result[k.strip()] = v.strip()
    return result


class WorktreeCowInstallTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="loom-cow-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.base_path = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        self.env = {
            "HOME": str(self.home),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "PATH": self.base_path,
            "SHELL": "/bin/zsh",
            "LANG": os.environ.get("LANG", "C.UTF-8"),
        }

    def run_sh(self, *args, extra_env=None, check=True):
        env = dict(self.env)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            ["/bin/sh", str(INSTALL_SH), *args],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
            check=check,
        )

    def test_check_and_unsupported_os(self):
        res = self.run_sh("--check", str(self.repo))
        kv = parse_kv(res.stdout)
        self.assertEqual("eligible", kv["status"])
        self.assertEqual("yes", kv["cow_fs"])
        self.assertEqual("no", kv["path_ready"])

        unsup = self.run_sh("--check", str(self.repo), extra_env={"GIT_WORKTREE_COW_OS_OVERRIDE": "MINGW64_NT"})
        kv_u = parse_kv(unsup.stdout)
        self.assertEqual("unsupported", kv_u["status"])
        self.assertEqual("no", kv_u["cow_fs"])

    def test_decline_and_custom_git_protection(self):
        self.run_sh("--decline")
        kv = parse_kv(self.run_sh("--check", str(self.repo)).stdout)
        self.assertEqual("declined", kv["status"])

        # Remove decline marker, plant an unrelated ~/.local/bin/git
        (self.home / ".config" / "git-worktree-cow" / "declined").unlink()
        bin_dir = self.home / ".local" / "bin"
        bin_dir.mkdir(parents=True)
        custom_git = bin_dir / "git"
        custom_git.write_text("#!/bin/sh\necho custom\n")
        custom_git.chmod(0o755)

        kv2 = parse_kv(self.run_sh("--check", str(self.repo)).stdout)
        self.assertEqual("already_configured", kv2["status"])

        fail_res = self.run_sh("--install", str(self.repo), check=False)
        self.assertNotEqual(0, fail_res.returncode)
        self.assertIn("not managed by git-worktree-cow", fail_res.stderr)

    def test_install_configures_zsh_paths_and_is_idempotent(self):
        res = self.run_sh("--install", str(self.repo))
        self.assertEqual(0, res.returncode)

        shim = self.home / ".local" / "bin" / "git"
        worker = self.home / ".local" / "libexec" / "git-worktree-cow"
        cfg = self.home / ".config" / "git-worktree-cow" / "config.json"
        self.assertTrue(shim.is_file())
        self.assertTrue(worker.is_file())
        self.assertTrue(cfg.is_file())

        if shutil.which("zsh"):
            for flag in ("-c", "-lc"):
                which_git = subprocess.check_output(
                    ["zsh", flag, "command -v git"],
                    env=self.env,
                    text=True,
                ).strip()
                self.assertEqual(str(shim), which_git, f"zsh {flag} did not resolve shim")

        kv = parse_kv(self.run_sh("--check", str(self.repo)).stdout)
        self.assertEqual("already_configured", kv["status"])
        self.assertEqual("yes", kv["path_ready"])

        # Preserve customized config & avoid duplicate rc blocks on re-install
        cfg.write_text('{"behavior": {"quiet": false}}\n')
        self.run_sh("--install", str(self.repo))
        self.assertEqual('{"behavior": {"quiet": false}}\n', cfg.read_text())
        if (self.home / ".zshenv").exists():
            self.assertEqual(1, (self.home / ".zshenv").read_text().count("# >>> git-worktree-cow >>>"))
        if (self.home / ".zprofile").exists():
            self.assertEqual(1, (self.home / ".zprofile").read_text().count("# >>> git-worktree-cow >>>"))

    def test_install_skips_rc_edits_when_path_already_ready(self):
        env_ready = dict(self.env)
        env_ready["PATH"] = f"{self.home / '.local' / 'bin'}:{self.base_path}"
        zshenv = self.home / ".zshenv"
        zshenv.write_text('export PATH="$HOME/.local/bin:$PATH"\n')
        zprofile = self.home / ".zprofile"
        zprofile.write_text('export PATH="$HOME/.local/bin:$PATH"\n')

        kv = parse_kv(self.run_sh("--check", str(self.repo), extra_env=env_ready).stdout)
        self.assertEqual("eligible", kv["status"])
        self.assertEqual("yes", kv["path_ready"])

        self.run_sh("--install", str(self.repo), extra_env=env_ready)
        self.assertEqual('export PATH="$HOME/.local/bin:$PATH"\n', zshenv.read_text())
        self.assertEqual('export PATH="$HOME/.local/bin:$PATH"\n', zprofile.read_text())

    def test_cow_worktree_add_isolation_and_hooks(self):
        self.run_sh("--install", str(self.repo))
        shim_env = dict(self.env)
        shim_env["PATH"] = f"{self.home / '.local' / 'bin'}:{self.base_path}"

        def git(*args, cwd=None, check=True):
            return subprocess.run(
                ["git", *args],
                cwd=cwd or self.repo,
                env=shim_env,
                capture_output=True,
                text=True,
                check=check,
            )

        git("init", "-q", "-b", "main")
        git("config", "user.email", "test@example.invalid")
        git("config", "user.name", "Tester")
        git("config", "commit.gpgsign", "false")

        (self.repo / "packages" / "local").mkdir(parents=True)
        (self.repo / "packages" / "local" / "index.js").write_text("original\n")
        (self.repo / "apps" / "web").mkdir(parents=True)
        (self.repo / "apps" / "web" / "pkg.json").write_text("{}\n")
        (self.repo / "dist").mkdir()
        (self.repo / "dist" / ".gitkeep").write_text("")
        (self.repo / ".husky" / "_").mkdir(parents=True)
        hook = self.repo / ".husky" / "pre-commit"
        hook.write_text("#!/bin/sh\necho ok > .husky-ran\n")
        hook.chmod(0o755)
        (self.repo / ".gitignore").write_text(
            "node_modules/\ntarget/\nbuild/\ndist/*\n!dist/.gitkeep\n.venv/\n.env\n.husky/_/\n"
        )
        git("add", ".")
        git("commit", "-q", "-m", "init")
        git("config", "core.hooksPath", ".husky/_")

        husky_pre = self.repo / ".husky" / "_" / "pre-commit"
        husky_pre.write_text('#!/bin/sh\nexec "$(dirname "$0")/../pre-commit" "$@"\n')
        husky_pre.chmod(0o755)

        (self.repo / "node_modules").mkdir()
        (self.repo / "node_modules" / "dep.bin").write_bytes(b"A" * 65536)
        os.symlink(
            os.path.realpath(self.repo / "packages" / "local"),
            self.repo / "node_modules" / "linked-local",
        )
        (self.repo / "target" / "debug").mkdir(parents=True)
        (self.repo / "target" / "debug" / "lib.rlib").write_bytes(b"B" * 65536)
        (self.repo / "apps" / "web" / "build").mkdir()
        (self.repo / "apps" / "web" / "build" / "out.js").write_text("built\n")
        (self.repo / "dist" / "bundle.js").write_text("bundle\n")
        (self.repo / ".env").write_text("SECRET=main\n")

        # Unsafe directories to be skipped
        (self.repo / ".venv" / "bin").mkdir(parents=True)
        (self.repo / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n")
        (self.repo / "build" / "CMakeFiles").mkdir(parents=True)
        (self.repo / "build" / "CMakeCache.txt").write_text("CMAKE_HOME_DIRECTORY:INTERNAL=/tmp\n")

        res = git("worktree", "add", "../wt1", "-b", "feat/one")
        self.assertEqual(0, res.returncode, res.stderr)
        self.assertNotIn("[git-worktree-cow]", res.stdout)
        self.assertIn("CoW cloned", res.stderr)

        wt1 = self.root / "wt1"
        self.assertTrue((wt1 / "node_modules" / "dep.bin").is_file())
        self.assertTrue((wt1 / "target" / "debug" / "lib.rlib").is_file())
        self.assertTrue((wt1 / "apps" / "web" / "build" / "out.js").is_file())
        self.assertTrue((wt1 / "dist" / ".gitkeep").is_file())
        self.assertTrue((wt1 / "dist" / "bundle.js").is_file())
        self.assertTrue((wt1 / ".env").is_file())
        self.assertFalse((wt1 / ".venv").exists())
        self.assertFalse((wt1 / "build").exists())

        # Isolation check
        (wt1 / "node_modules" / "dep.bin").write_bytes(b"Z" * 16)
        self.assertEqual(b"A" * 16, (self.repo / "node_modules" / "dep.bin").read_bytes()[:16])
        (wt1 / ".env").write_text("SECRET=wt1\n")
        self.assertEqual("SECRET=main\n", (self.repo / ".env").read_text())

        # Escaping symlink remapped inside wt1
        self.assertEqual(
            os.path.realpath(wt1 / "packages" / "local"),
            os.path.realpath(wt1 / "node_modules" / "linked-local"),
        )
        (wt1 / "node_modules" / "linked-local" / "index.js").write_text("wt1-edit\n")
        self.assertEqual("original\n", (self.repo / "packages" / "local" / "index.js").read_text())

        # Husky hook works inside wt1 + commit message mentioning "worktree add" fast-paths safely
        (wt1 / "apps" / "web" / "pkg.json").write_text('{"v":1}\n')
        git("add", "apps/web/pkg.json", cwd=wt1)
        git("commit", "-q", "-m", "fix worktree add check", cwd=wt1)
        self.assertTrue((wt1 / ".husky-ran").is_file())

        # Nested worktree + quiet + no-checkout
        res_nested = git("worktree", "add", ".claude/worktrees/agent-1", "-b", "feat/nested")
        self.assertEqual(0, res_nested.returncode)
        wt_nested = self.repo / ".claude" / "worktrees" / "agent-1"
        self.assertEqual(
            os.path.realpath(wt_nested / "packages" / "local"),
            os.path.realpath(wt_nested / "node_modules" / "linked-local"),
        )

        res_q = git("worktree", "add", "-q", "../wt-q", "-b", "feat/q")
        self.assertEqual("", res_q.stderr)

        res_nc = git("worktree", "add", "--no-checkout", "../wt-nc", "-b", "feat/nc")
        self.assertEqual(0, res_nc.returncode)
        self.assertFalse((self.root / "wt-nc" / "node_modules").exists())


if __name__ == "__main__":
    unittest.main()
