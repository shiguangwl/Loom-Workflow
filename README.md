# Loom Workflow

Loom 是一套精简的 AI 协作约定和技能集。项目文档与提交历史保留设计依据，工程工具与可重复的检查帮助后续会话验证改动。

## 包含内容

- **[AGENTS.md](AGENTS.md)** 约定自主决策范围、工程验证、文档维护与 Git 提交方式。
- **4 个技能**存放在 `.agents/skills/`，Claude 通过 `.claude/skills/` 下的软链共用。
  - [`grilling`](.agents/skills/grilling/SKILL.md) 逐轮推敲方案，明确关键取舍。
  - [`project-docs`](.agents/skills/project-docs/SKILL.md) 记录决策与经验，让文档随项目演进。
  - [`code-optimize`](.agents/skills/code-optimize/SKILL.md) 优化代码、架构、性能与工程环境。
  - [`review-changes`](.agents/skills/review-changes/SKILL.md) 只读评审变更，核对需求、实际行为、验证覆盖和文档说明。
- **本机 Worktree CoW 加速**（`extras/worktree-cow/`，可选）：在 macOS APFS / Linux reflink 上为 `git worktree add` 透明复用依赖与构建缓存，仅装入用户目录 `~/.local/`，不侵入宿主项目。

## 典型用法

1. 用 `/grilling`（Codex 用 `$grilling`）逐项推敲方案。纯讨论以总结共识收尾。若已约定「定下来就做」，关键取舍明确后直接实施。
2. 用 `/project-docs`（Codex 用 `$project-docs`）把结论融入已有文档，标明哪些设计尚未落地。仍在探索的方案可单独保留为预案。
3. 开发前从项目导读查阅相关设计。复杂任务可在当前会话或新会话中编写临时实施计划。交付时核对相关文档，按需更新并保留长期有效的经验。
4. 普通低风险改动默认只做定向验证。高风险改动和复杂重构会在交付前主动评审，例如调整公共接口或变更旧数据的读取方式。

随时可以说「帮我看看这次改动有没有问题」，或直接调用 `/review-changes`（Codex 用 `$review-changes`）。默认评审本次任务的已提交和未提交改动，包括未跟踪的新文件。也可指定范围，例如「只评审暂存区」。

## 代码与工程优化

描述症状即可，例如「这块越改越乱」或「每次验收都要手动跑一遍」。Agent 在开发中遇到同类问题也会主动使用 `code-optimize`。咨询和评审保持只读，实施时只改当前任务涉及的范围。

也可以直接调用 `/code-optimize`（Codex 用 `$code-optimize`）。

- 「全面优化这个项目，重点看同步模块的职责划分和大批量写入性能，保持现有对外行为。」
- 「把备份恢复做成可重复的验收场景，能单独运行，也能纳入全量检查。」

根因和影响明确时，单个 Agent 即可跨模块处理。存在多种可能原因或多个风险点时，按需让只读子代理并行调查，由主 Agent 核实证据、统一修改并验证。也可以指定由单个 Agent 完成。

## 安装或更新

在目标项目中将下面这句发给编码 Agent（Claude Code / Codex / Cursor / Antigravity）：

```text
安装或更新工作流：读取 https://github.com/shiguangwl/Loom-Workflow 的 INSTALL.md 并照做。
```
