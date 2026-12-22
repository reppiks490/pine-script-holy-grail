# Workshop tools and continuation

Updated 22 December 2026. This supersedes the initial directory-only search. The ChatGPT plugin directory and project-local Codex skills are separate distribution channels.

| Request | What ran here | What a new workspace needs |
|---|---|---|
| Superpowers | Used the installed parallel work, debugging, test-driven development and verification guidance. | Check the host's installed skills. |
| UltraGoal | The [Oh My Codex](https://github.com/Yeachan-Heo/oh-my-codex) 0.27.7 CLI created the local goal list from the validation contract, completed planning and began executing G001. | Restore the work from the latest Git revision and its evidence. Local state is excluded from Git. |
| UltraQA | The same CLI recorded an eight-case matrix covering regression, malformed inputs, causal history, orders, calendar, restart, execution costs and portability. | Re-run the visible checks. A passing implementation test says nothing about trading edge. |
| Ultrawork | Used the archived OMC 4.15.10 instructions with Codex parallel agents. The current OMX entry is a removal stub. | Use independent work assignments and reconcile each ledger against the primary source. |
| DeepInit | Applied the [OMC](https://github.com/Yeachan-Heo/oh-my-claudecode) 5.29.0 instructions for root and directory AGENTS.md guidance. | Read parent guidance as well as the directory being changed. |
| Deep Dive | Used the earlier 4.15.10 skill for tracing input, signal, order and measurement assumptions. | Follow the chain through the input file, timing, fill model and measured outcome. |
| Deep Interview | Both packages contain interview guidance. The detailed validation contract makes a new interview unnecessary. | Ask only about unresolved decisions that materially change the research. |
| Deep review | Code-review instructions are available through OMX. The repository includes independent Stage B, execution and risk reviews. | Distinguish findings from changes and require a regression check for corrections. |

The project setup command was `omx setup --scope project --plugin --no-mcp --verbose`. The doctor reported 21 passes, one warning because the running thread predates the launcher, and zero failures. The CLI can maintain local state here. It cannot add host tools to an already-running conversation. Claude Code was not launched. No account-wide installation, guaranteed cross-session activation or transfer to another session is implied.

## Recreate on a separate research machine

Use a separate tools directory and a clean copy of the repository. Inspect package releases before running setup. The project setup writes local configuration and may generate AGENTS.md. Preserve the repository's manual project guidance.

```sh
npm install --prefix ../.pine-tools --ignore-scripts --no-audit --no-fund --save-exact oh-my-codex@0.27.7 oh-my-claude-sisyphus@5.29.0
../.pine-tools/node_modules/.bin/omx version
../.pine-tools/node_modules/.bin/omc --version
npm pack --ignore-scripts oh-my-claude-sisyphus@4.15.10 --pack-destination ../.pine-tools
```

The no-scripts install omits the native OMX runtime download. If required, inspect the pinned package's `dist/scripts/postinstall.js` and call its `hydrateOmxRuntime` function before using its state commands. Use the package's release integrity checks. The historical OMC package is used for text and its license only. Its registry SHA-512 base64 is `BNfJTKl83wbLAqxgFGmOZ6rPpOeGRBCOoMnW5LEQ5lJYmjVeP/ug43c5jCthv0N3LoQSxJ4w4SQlhDXa9d/qSw==`. The local skills are in `.codex/skills` and intentionally excluded from version control.

GitHub supplies the shared workshop. Supermemory stores the user's continuation preference. The Google Drive and Supermetrics checks did not supply additional price history. No paid feed was enabled. The public source review distinguishes written captions, still images, audio and continuous video playback.
