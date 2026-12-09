"""Loop fixtures and in-process entry points for the handoff component tests."""
import contextlib
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

from handoffcases import Sandbox, read
from handoff_runtime import HandoffError

MODELS = ["openai gpt-6.2-sol yes", "openai-codex gpt-6.2-sol yes", "openai-codex gpt-6.1-terra yes",
          "openai gpt-api-only yes", "anthropic claude-opus-4-7 yes", "openai-codex plain-1 no"]
PI_ENV = {"PI_CODING_AGENT": "true", "PI_PROVIDER": "openai-codex", "PI_MODEL": "gpt-6.2-sol",
          "PI_REASONING_LEVEL": "high", "PI_SESSION_ID": "pi-sess-1"}
IMPLEMENT_DONE = ("--role", "implement", "--status", "done", "--head", "HEAD")
REVIEW_PASS = ("--role", "review", "--status", "done", "--head", "HEAD", "--report", "r.md")


class Fixture(Sandbox):
    read = staticmethod(read)

    def values(self, *, home=None, **paths):
        values = {"STATE": str(self.state), "PROJECT": self.env["FAKE_PROJECT_PATH"], "HOME": str(home or self.home)}
        if "FAKE_PI_DIR" in self.env:
            values["FAKE_PI_DIR"] = self.env["FAKE_PI_DIR"]
        return {**values, **{key: str(value) for key, value in paths.items()}}

    @contextlib.contextmanager
    def entry_point(self, cwd, env):
        """Run the command in-process with the sandbox's HOME and fake CLIs."""
        saved_cwd, saved_env = os.getcwd(), dict(os.environ)
        os.chdir(cwd)
        try:
            os.environ.clear()
            os.environ.update({**self.env, "PATH": self.fake_path, **env})
            yield
        finally:
            os.chdir(saved_cwd)
            os.environ.clear()
            os.environ.update(saved_env)

    def pi_state(self, name):
        state = self.tmp / f"fakepi-{name}"
        if state.exists():
            shutil.rmtree(state)
        state.mkdir()
        (state / "models").write_text("\n".join(MODELS) + "\n", encoding="utf-8")
        for provider, auth in (("openai-codex", "oauth"), ("openai", "api_key"), ("anthropic", "api_key")):
            data = {"status": "ready", "provider": provider, "authType": auth, "token": "tok-SECRET-1"}
            (state / f"auth-{provider}.json").write_text(json.dumps(data) + "\n", encoding="utf-8")
        self.env["FAKE_PI_DIR"] = str(state)

    def pi_home(self, name, *trusted):
        home = self.tmp / f"home-pi-{name}"
        if home.exists():
            shutil.rmtree(home)
        extensions = home / ".pi" / "agent" / "extensions"
        extensions.mkdir(parents=True)
        (extensions / "wk-handoff.ts").touch()
        (home / ".pi" / "agent" / "trust.json").write_text(
            json.dumps({str(path): True for path in trusted}) + "\n", encoding="utf-8")
        self.hook_home(home)
        return home

    def pi_template(self, directory, section):
        path = Path(directory) / ".agent-handoff" / "add-export" / "loop.yaml"
        for key, value in (("harness", "pi"), ("provider", "openai-codex"), ("model", "gpt-6.2-sol"),
                           ("effort", "high"), ("billing", "subscription")):
            self.lset(path, f"{section}.{key}", value)

    def pi_review_pass(self, directory):
        self.hw(directory, *REVIEW_PASS, env={**PI_ENV, "PATH": self.fake_path}).check_returncode()

    def pi_finish_loop(self):
        directory = self.tmp / "pi-pf"
        self.new_loop(directory, trig="auto")
        self.use_project(directory)
        self.fresh_state("pipf")
        self.pi_state("pf")
        home = self.pi_home("pf", directory)
        self.pi_template(directory, "template_review")
        self.rpt(directory)
        self.hw(directory, *IMPLEMENT_DONE).check_returncode()
        self.pi_template(directory, "template_finish")
        self.lset(directory / ".agent-handoff/add-export/loop.yaml", "template_finish.worktree", "new")
        return directory, home

    def herdr_loop(self, project, state, *args):
        self.herdr_project(project)
        self.fresh_state(state)
        self.start_in(project, "add-export", *args, stderr=subprocess.STDOUT, check=True)
        worktree = f"{project}-add-export"
        self.wrpt(worktree)
        self.commit_in(worktree, "impl")
        self.hw(worktree, *IMPLEMENT_DONE).check_returncode()
        self.route_in(worktree, stderr=subprocess.STDOUT)
        return worktree


def run_main(cmd, main, args):
    """(exit code, stdout and stderr together) of a command's main, with cli.main's error line."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = main(args)
        except HandoffError as e:
            print("handoff-%s: %s" % (cmd, e), file=buf)
            rc = 1
    return rc, buf.getvalue()
