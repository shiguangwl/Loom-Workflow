# Loom Workflow

面向强模型时代的极简 AI 协作规范与核心技能集：把执行与编排交给模型和 harness，只守住最稀缺的长期资产——**全局设计文档**与**干净的提交历史**。

## 包含内容

- **[AGENTS.md](AGENTS.md)**：常驻协作约定——`docs/` 文档规范与 Git 提交约束。
- **3 个按需技能**（`.agents/skills/`，软链至 `.claude/skills/`）：
  - `grilling`：方向或方案未定时，按决策树逐轮追问厘清思路。
  - `design-doc`：讨论收敛后，提炼全局设计文档至 `docs/01.<主题>.md` 并同步 `docs/README.md`（手动触发）。
  - `review-changes`：按需评审当前会话提交或指定范围的变更（手动触发）。
- **本机 Worktree CoW 加速**（`extras/worktree-cow/`，可选）：在 macOS APFS / Linux reflink 上为 `git worktree add` 透明复用依赖与构建缓存，仅装入用户目录 `~/.local/`，不侵入宿主项目。

## 典型用法

1. **讨论收敛**：方向未定时用 `/grilling`（Codex 用 `$grilling`）多轮深挖。
2. **沉淀文档**：方向敲定后用 `/design-doc` 落盘到 `docs/`，维护 `docs/README.md` 作为全局导读；文档站稳全局架构与产品层，不写偏实施面的代码细节。
3. **交付与评审**：日常直接对齐 `docs/` 开发并按规范提交（复杂需求如需实施文档，在独立会话基于 `docs/` 临时产出至 `docs/plan`）；按需用 `/review-changes` 集中评审。

## 安装或更新

在目标项目中将下面这句发给编码 Agent（Claude Code / Codex / Cursor / Antigravity）：

```text
安装或更新工作流：读取 https://github.com/shiguangwl/Loom-Workflow 的 INSTALL.md 并照做。
```
