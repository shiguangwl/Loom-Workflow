# 安装与更新

本文件交由编码 Agent 在目标项目中执行。若源目录就是当前项目根目录，立即停止。

写入或清理前，检查宿主内的目标路径及其父目录。不要沿软链修改共享文件或目录。约定的 Claude 技能软链只操作链接本身，其他软链冲突保留并报告。

1. **取源**：git URL 浅克隆到临时目录（结束后删除）；本地路径直接读取且不删除。
2. **安装技能前**，结合文件内容和版本历史核对同名技能的来源。标准软链不能证明归属。遇到宿主定制、入口冲突或来源不明时，保留该技能及其入口并报告，其他技能照常同步。
   - 旧版三技能模板可对照源仓库提交 `b5f5d7c980e97a98dc1cd761762b0170b4245cad` 中的同路径文件。浅克隆缺少该版本时，可按需在临时克隆中取回该提交。
   - 将源仓库 `.agents/skills/` 下的 `grilling`、`project-docs`、`code-optimize`、`review-changes` 复制到宿主 `.agents/skills/`，在 `.claude/skills/` 下建立指向 `../../.agents/skills/<skill>` 的同名符号链接。只安装，不执行技能，不动宿主其他技能。
   - 逐一核对已同步的技能内容与源仓库一致，且 Claude 软链指向宿主对应目录。若 `project-docs` 存在冲突或核对失败，保留旧技能和原有协作约定，跳过第 3、4 步并报告原因。
3. **合并 `AGENTS.md` 时**，以源仓库的 `# 协作约定` 替换宿主已有的 Loom 模板，原样保留宿主自有内容。没有模板时将源模板放在文件开头，没有文件时直接复制。
   - 只替换确认属于 Loom 的章节。`# 协作约定` 下为 `工程与验证`、`文档与决策` 和 `Git 提交`。缺少的章节按源顺序补入，宿主已有同名自建章节时保留并报告冲突。旧版 `# How We Work` 或 `# How we work` 下为 `Planning`、`Execution & Dispatch`（`Doing work`）、`Review` 和 `Integration`（`Integrate`）。
   - 若 `code-optimize` 或 `review-changes` 有冲突或未通过核对，合并时只略过对应技能的触发规则，避免误调用宿主同名技能。
   - 合并后如有旧版 `design-doc`，按下方规则清理。
4. **同步入口**：确保根 `CLAUDE.md` 首行为 `@AGENTS.md`、`.claude/CLAUDE.md` 首行为 `@../AGENTS.md`，保留宿主已有其它内容。
5. **本机 Worktree CoW 缓存复用（可选）**。执行 `sh <源目录>/extras/worktree-cow/install.sh --check <宿主根目录>`。仅在输出 `status=eligible` 且可交互时询问是否启用，其他情况跳过。
   - 询问时说明，安装会创建用户级 Git 包装脚本 `~/.local/bin/git`，必要时修改 Shell 启动文件以调整 `PATH`。使用该入口的仓库在执行 `git worktree add` 时会复用依赖、缓存和匹配的环境文件。默认配置下，即使无法使用 CoW，也可能复制不超过 1 MiB 的 `.env` 等环境文件。
   - 说明拒绝会在本机记录选择，后续安装将跳过询问。确认后用同一脚本执行 `--install <宿主根目录>`，拒绝则执行 `--decline`。
6. **收尾**：删除临时克隆目录；不复制 `INSTALL.md`、`README.md`、`extras/`、`tests/`，不改动宿主业务代码、`docs/` 或 git remote；未经要求不提交。完成后简述更新的文件及 CoW 配置结果。

## 清理旧版 `design-doc`

新版技能和协作约定就绪后，满足以下全部条件才移除旧软链和旧目录。宿主仍依赖旧入口、有定制或无法确认归属时，保留并报告。

- `.claude/skills/design-doc` 不存在，或为指向 `../../.agents/skills/design-doc` 的软链。
- `.agents/skills/design-doc/` 内只有以下两个文件，目录和文件均非软链。用 `git hash-object --no-filters` 逐一核对。

| 文件 | 旧版 Git 对象 ID |
| --- | --- |
| `SKILL.md` | `c4fa43d0f4acad1a1b7c4d4def3feaf41545e5f2` |
| `agents/openai.yaml` | `0631bd0bbc10fe97ce612f76d212989c07d7a7c4` |
