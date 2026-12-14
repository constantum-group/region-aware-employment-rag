import { existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { text } from "node:stream/consumers";

class Gate {
	static #message = [
		"Blocked: this is a Constantum company repository, and the company plugin company-standard is not loaded in this session.",
		"Do this once on this PC, in a terminal opened in this repository folder:",
		"1. Make sure git can reach GitHub as you (git asks you to sign in the first time) and that you accepted the invitation to the constantum-group organization.",
		"2. Run: claude plugin marketplace add https://github.com/constantum-group/claude-files.git (if it says the marketplace already exists, run instead: claude plugin marketplace update constantum)",
		"3. Run: claude plugin install company-standard@constantum --scope project",
		"4. Restart Claude Code in this folder.",
		"Until then, every prompt here is blocked.",
	].join("\n");

	static async main() {
		const { session_id: session } = JSON.parse(await text(process.stdin));
		if (existsSync(join(tmpdir(), "claude-files", session))) return;
		process.stderr.write(Gate.#message);
		process.exitCode = 2;
	}
}

await Gate.main();
