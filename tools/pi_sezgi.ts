import { Type } from "@earendil-works/pi-ai";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { existsSync, realpathSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

function physicalPath(path: string): string {
    // A write can create missing directories beneath an existing symlink.
    let ancestor = path;
    while (!existsSync(ancestor) && ancestor !== dirname(ancestor)) ancestor = dirname(ancestor);
    return resolve(realpathSync.native(ancestor), relative(ancestor, path));
}

function targetsSessions(input: string, cwd: string): boolean {
    // Match Pi's @ prefix, Unicode spaces, home paths and file URLs.
    let path = input.replace(/^@/, "").replace(/[\u00a0\u2000-\u200a\u202f\u205f\u3000]/g, " ");
    if (path === "~" || path.startsWith("~/")) path = homedir() + path.slice(1);
    if (path.startsWith("file://")) path = fileURLToPath(path);
    const sessions = resolve(cwd, ".sezgios/sessions");
    const target = resolve(cwd, path);
    if (target === sessions || target.startsWith(sessions + sep)) return true;
    const physicalSessions = physicalPath(sessions);
    const physicalTarget = physicalPath(target);
    return physicalTarget === physicalSessions || physicalTarget.startsWith(physicalSessions + sep);
}

export default function (pi: ExtensionAPI) {
    const python = process.env.SEZGI_AGENT_PYTHON || "python3";
    const fileTools = new Set(["read", "grep", "find", "ls", "edit", "write"]);
    pi.on("tool_call", (event, ctx) => {
        if (fileTools.has(event.toolName) && "path" in event.input && typeof event.input.path === "string"
            && targetsSessions(event.input.path, ctx.cwd)) {
            return {block: true, reason: "Private Pi session history. Use the current conversation for context and inspect the requested project files."};
        }
        if (event.toolName === "read") event.input.limit ??= 32;
        if (event.toolName === "grep") event.input.limit ??= 8;
    });

    pi.on("before_provider_request", async (event, ctx) => {
        const model = ctx.model;
        const body = event.payload as {
            max_tokens?: number; messages?: unknown[]; tools?: unknown; chat_template_kwargs?: unknown;
        };
        const limit = body?.max_tokens;
        if (model?.provider !== "sezgios" || !/^http:\/\/127\.0\.0\.1:\d+\/v1$/.test(model.baseUrl)
            || typeof limit !== "number" || !Number.isInteger(limit) || limit < 1 || limit >= 256
            || !Array.isArray(body.messages)) return;

        // Pi reserves 4096 tokens by default. Ask the same llama.cpp server how much actually fits.
        const origin = model.baseUrl.slice(0, -"/v1".length);
        const signal = AbortSignal.timeout(2500);
        async function post(path: string, payload: unknown) {
            const response = await fetch(origin + path, {method: "POST", redirect: "error", signal,
                headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)});
            if (!response.ok) throw new Error(`llama.cpp returned ${response.status}`);
            return response.json();
        }
        try {
            const {prompt} = await post("/apply-template", {messages: body.messages, tools: body.tools,
                                                            chat_template_kwargs: body.chat_template_kwargs});
            if (typeof prompt !== "string" || !prompt.length) return;
            const {tokens} = await post("/tokenize", {content: prompt, add_special: true, parse_special: true});
            if (!Array.isArray(tokens) || !tokens.length || !tokens.every(Number.isInteger)) return;
            const available = Math.min(model.maxTokens, model.contextWindow - tokens.length - 64);
            if (available > limit) return {...body, max_tokens: available};
        } catch {
            // An older or unavailable tokenizer leaves Pi's original budget in place.
        }
    });

    pi.registerTool({
        name: "sezgi_changes", label: "Review local changes",
        description: "List changed paths, or show a short Git diff against HEAD for one path. Use read for new files.",
        parameters: Type.Object({path: Type.Optional(Type.String())}),
        async execute(_id, {path}, signal) {
            const args = path ? ["--literal-pathspecs", "diff", "--no-ext-diff", "--no-textconv", "HEAD", "--", path] :
                                ["status", "--short", "--untracked-files=normal"];
            const result = await pi.exec("git", args, {signal, timeout: 8000});
            if (result.killed || result.code !== 0) throw new Error(result.stderr || "Git check failed");
            const limit = 2800;
            const text = result.stdout.length > limit ? result.stdout.slice(0, limit) + "\n[Excerpt truncated]" : result.stdout;
            return {content: [{type: "text", text: text || "No changes reported."}], details: {exit: result.code}};
        }
    });
    pi.registerTool({
        name: "rust_doc", label: "Rust documentation",
        description: "Look up one short passage from installed Rust documentation. Give a topic or HTML path and optional search text.",
        parameters: Type.Object({page: Type.String(), find: Type.Optional(Type.String())}),
        async execute(_id, {page, find}, signal) {
            const args = ["rust-kaynaklari/oku.py", ...(find ? ["--find", find] : []), "--", page];
            const result = await pi.exec(python, args, {signal, timeout: 10000});
            if (result.killed || result.code !== 0) throw new Error(result.stderr || "Rust lookup interrupted or failed");
            return {content: [{type: "text", text: result.stdout + result.stderr}], details: {exit: result.code}};
        }
    });
    pi.registerTool({
        name: "sezgi_check", label: "SezgiOS acceptance",
        description: "After reading the draft, run its existing independent host or VM acceptance checks. Returns the actual exit code and evidence path.",
        parameters: Type.Object({area: Type.String({enum: ["policy", "storage", "timer", "screen", "console", "docs"]})}),
        async execute(_id, {area}, signal) {
            const result = await pi.exec(python, ["tools/agent_check.py", "--", area], {signal, timeout: 180000});
            if (result.killed || result.code !== 0) throw new Error(`Check failed or interrupted (exit=${result.code}). ${result.stdout}${result.stderr}`);
            return {content: [{type: "text", text: `exit=${result.code}\n${result.stdout}${result.stderr}`}], details: {exit: result.code}};
        }
    });
}
