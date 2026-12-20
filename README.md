# Loom Workflow

Loom 是一套精简的 AI 协作约定和技能集。项目文档与提交历史保留设计依据。

## 包含内容

- **[AGENTS.md](AGENTS.md)** 约定自主决策范围、文档维护与 Git 提交方式。
- **3 个技能**存放在 `.agents/skills/`，Claude 通过 `.claude/skills/` 下的软链共用。
  - [`grilling`](.agents/skills/grilling/SKILL.md) 逐轮推敲方案，明确关键取舍。
  - [`project-docs`](.agents/skills/project-docs/SKILL.md) 记录决策与经验，让文档随项目演进。
  - [`review-changes`](.agents/skills/review-changes/SKILL.md) 手动评审本次会话的提交或指定范围。
- **本机 Worktree CoW 加速**（`extras/worktree-cow/`，可选）：在 macOS APFS / Linux reflink 上为 `git worktree add` 透明复用依赖与构建缓存，仅装入用户目录 `~/.local/`，不侵入宿主项目。

## 典型用法

1. 用 `/grilling`（Codex 用 `$grilling`）逐项推敲方案。纯讨论以总结共识收尾。若已约定「定下来就做」，关键取舍明确后直接实施。
2. 用 `/project-docs`（Codex 用 `$project-docs`）把结论融入已有文档，标明哪些设计尚未落地。仍在探索的方案可单独保留为预案。
3. 开发前从项目导读查阅相关设计。复杂任务可在当前会话或新会话中编写临时实施计划。交付时核对相关文档，按需更新并保留长期有效的经验。
4. 用 `/review-changes`（Codex 用 `$review-changes`）手动评审本次会话的提交，也可指定其他范围。

## 安装或更新

在目标项目中将下面这句发给编码 Agent（Claude Code / Codex / Cursor / Antigravity）：

```text
安装或更新工作流：读取 https://github.com/shiguangwl/Loom-Workflow 的 INSTALL.md 并照做。
```
