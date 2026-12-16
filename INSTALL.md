# 安装与更新

本文件交由编码 Agent 在目标项目中执行。若源目录就是当前项目根目录，立即停止。

1. **取源**：git URL 浅克隆到临时目录（结束后删除）；本地路径直接读取且不删除。
2. **安装技能**：复制源仓库 `.agents/skills/` 下的 `grilling`、`design-doc`、`review-changes` 到宿主 `.agents/skills/`，并在 `.claude/skills/` 下建立指向 `../../.agents/skills/<skill>` 的符号链接；不动宿主其它已有技能。
3. **合并 `AGENTS.md`**：宿主没有则直接复制；已有则用源仓库的 `# 协作约定` 替换已有的 Loom 模板章节（含旧版章节），原样保留宿主自有的其它章节；若原文件不含 Loom 节，源内容在前、原内容保留在后。
4. **同步入口**：确保根 `CLAUDE.md` 首行为 `@AGENTS.md`、`.claude/CLAUDE.md` 首行为 `@../AGENTS.md`，保留宿主已有其它内容。
5. **本机 Worktree CoW 缓存复用（可选）**：删除临时源目录前执行 `sh <源目录>/extras/worktree-cow/install.sh --check <宿主根目录>`。仅当输出 `status=eligible` 且可交互时，询问是否启用本机 `git worktree add` 无感知 CoW 缓存复用（仅装入 `~/.local/` 与 `~/.config/git-worktree-cow/`，不动宿主文件）：确认则执行 `--install <宿主根目录>`，拒绝则执行 `--decline`；其它状态或非交互环境静默跳过。
6. **收尾**：删除临时克隆目录；不复制 `INSTALL.md`、`README.md`、`extras/`、`tests/`，不改动宿主业务代码、`docs/` 或 git remote；未经要求不提交。完成后简述更新的文件及 CoW 配置结果。
