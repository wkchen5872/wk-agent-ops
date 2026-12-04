// Pi trigger for the wk-agent-ops agent handoff loop.
// Installed by scripts/handoff/install.sh as ~/.pi/agent/extensions/wk-handoff.ts.
// - agent_settled: when a main session will not continue on its own, run handoff-route
//   (the same hook Claude Code and Codex call on Stop). Subagents are skipped.
// - project_trust: trust a handoff worktree for this process only when handoff-pi-trust says so;
//   otherwise leave the decision to Pi. Nothing is saved.
// Handoff decisions live in the Python runtime. Failures leave Pi's own flow in control.
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { homedir } from "node:os";
import { join } from "node:path";

const HANDOFF_DIR = join(homedir(), ".config", "wk-workflow", "handoff");

export default function (pi: ExtensionAPI) {
  pi.on("project_trust", async (event) => {
    try {
      const result = await pi.exec("python3", [join(HANDOFF_DIR, "handoff-pi-trust"), event.cwd], { timeout: 10000 });
      if (result.code === 0) return { trusted: "yes" };
    } catch {
      // fall through to Pi's own trust flow
    }
    return { trusted: "undecided" };
  });

  pi.on("agent_settled", async (_event, ctx) => {
    if (process.env.PI_SUBAGENT_PARENT_SESSION) return;
    try {
      const payload = JSON.stringify({
        hook_event_name: "Stop",
        cwd: ctx.cwd,
        session_id: ctx.sessionManager.getSessionId(),
      });
      // pi.exec has no stdin input option, so the shell pipes the payload to the Python entry.
      await pi.exec("bash", ["-c", 'printf "%s" "$1" | python3 "$2"', "wk-handoff", payload, join(HANDOFF_DIR, "handoff-route")], {
        timeout: 10000,
      });
    } catch {
      // routing failures never reach the Pi session
    }
  });
}
