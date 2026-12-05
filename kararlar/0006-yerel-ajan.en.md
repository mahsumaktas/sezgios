# 0006 · Local agent sessions and independent review

[Türkçe](0006-yerel-ajan.md)

**Date** 5 December 2026 · **Status** Trial

Pi runs on the development host. Each session receives the project rules and a role packet in the selected language. All roles can read and search files and consult the installed Rust manuals with `rust_doc`. Only `gelistirici` gets `edit` and `write`. Only `inceleyen` gets `sezgi_check`, which runs a predefined check. The role limits which tools Pi exposes. Host file permissions still apply, and review can execute code from the checkout. The agent gains project knowledge through documents, source and retrieved excerpts. Updating these inputs requires no weight training. [Role packet](../ajanlar/sezgios-rust/SKILL.en.md) · [Tools](../tools/pi_sezgi.ts)

## Model service

Inkling uses the running `inkling-unbound` service at `127.0.0.1:8088`. For Qwen the launcher waits for Inkling to sleep or stop, starts an offline `llama-server` on a temporary loopback port and stops it when the session ends. The default GGUF is `~/Models/obliterated/Qwen3.8-27B-OBLITERATED-Q4_K_M.gguf`. Set `SEZGI_QWEN_GGUF` or `SEZGI_LLAMA_SERVER` to override the weights or executable. [Backend](../tools/local_backend.py)

For the default GGUF, save the pinned Qwen tool-call template at `~/.local/share/ozgur/qwen-tools.jinja` or specify its path with `SEZGI_QWEN_TEMPLATE`. Check it with `shasum -a 256`. The verified SHA-256 is `c3cf9e34abf4f9e36c2d72165aa9c132d3e2a725b6c2586aaa3a8af9d7a81041`. Other GGUF paths use their embedded template unless you set the override. [Qwen template at the verified revision](https://huggingface.co/Qwen/Qwen3.8-27B/blob/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0/chat_template.jinja)

Pi 1.8.0 reserves 4,096 tokens in the local 8,192-token window. Reading a long file could leave a single token for the answer. By default the agent reads 32 lines and returns eight search matches. It can explicitly request more. When the output budget falls below 256 tokens, the extension applies the chat template and counts the real prompt including tool declarations on the same local server. The response stays within the model limit with 64 tokens to spare. [llama.cpp server API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#post-apply-template-apply-chat-template-to-a-conversation) · [Pi wire tests](../tests/test_yerel_ajan.py)

## Acceptance and records

Ask a separate reviewer to read the draft, choose an independent test input and cite the observed result. Available checks are `policy`, `storage`, `timer`, `screen`, `console` and `docs`. Pi stores the request, model identity, visible responses, tool calls and results in `.sezgios/sessions/<model>/<role>/`. Each check writes its command lines, working directories, exit codes and status to `.sezgios/checks/<run>/report.json`, with stdout and stderr alongside it. Both directories are local and Git-ignored. Preserve the relevant evidence and corrections in the journal. If a model or tool changes, repeat the role’s task and check both the tool calls and independent report. [Run instructions](../README.en.md) · [Acceptance runner](../tools/agent_check.py) · [Journal](../GUNLUK.en.md)
