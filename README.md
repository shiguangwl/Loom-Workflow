# Loom Workflow

Loom 是一套精简的 AI 协作约定和技能集。项目文档与提交历史保留设计依据，工程工具与可重复的检查帮助后续会话验证改动。

## 包含内容

- **[AGENTS.md](AGENTS.md)** 约定自主决策范围、工程验证、文档维护与 Git 提交方式。
- **4 个技能**存放在 `.agents/skills/`，Claude 通过 `.claude/skills/` 下的软链共用。
  - [`grilling`](.agents/skills/grilling/SKILL.md) 逐轮推敲方案，明确关键取舍。
  - [`project-docs`](.agents/skills/project-docs/SKILL.md) 梳理项目架构与核心业务逻辑，记录关键设计、决策和工程经验，让文档随项目演进。
  - [`code-optimize`](.agents/skills/code-optimize/SKILL.md) 优化代码、架构、性能与工程环境。
  - [`review-changes`](.agents/skills/review-changes/SKILL.md) 只读评审变更，核对需求、实际行为、验证覆盖和文档说明。
- **[Worktree CoW 加速](extras/worktree-cow/)**（可选）让 `git worktree add` 在支持写时复制的文件系统上复用依赖和构建缓存。启用后对当前用户的多个仓库生效，默认也会复用匹配的 `.env` 等环境文件。

## 典型用法

1. 接手或整理已有项目时，可用 `/project-docs`（Codex 用 `$project-docs`）先将整体架构与核心业务逻辑沉淀为文档，建立全局认知。
2. 规划新方案时，用 `/grilling`（Codex 用 `$grilling`）逐项推敲关键取舍。纯讨论以总结共识收尾；若已约定「定下来就做」，关键取舍明确后直接实施。
3. 用 `/project-docs` 把确定的设计与决策融入项目文档，标明尚未落地的部分，仍在探索的方案可单独保留为预案；开发前从项目导读查阅设计，复杂任务可编写临时实施计划，交付时核对并更新相关文档。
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
