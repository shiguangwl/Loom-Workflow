---
name: review-changes
description: 评审当前会话的提交或用户指定的变更范围。
disable-model-invocation: true
---

- 默认评审当前会话的提交，除非用户指定了其它范围；范围不明确时先询问。
- 除非用户另有指定，优先调用当前环境已有的评审技能。
- 仅汇报评审发现，未经要求不直接修改代码。
