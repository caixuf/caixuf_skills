---
name: visual-craft
description: "美术精致感打磨：图标、插画与空状态美术、动效、质感（玻璃/光影/材质）、排版细节与视觉层级的专业走查与量表评分。用户说「精致感不够」「美术不行」「图标太丑」「空状态太空」「动效生硬」「质感差」「高级感」时使用。若是色彩系统与整体打磨流程，改用 ui-polish-loop；若只审版式对齐层级，改用 layout-review；若要生成一张新图，改用 visual-brief-to-image。"
version: 1.2.0
author: caixuf
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [设计, 美术, 精致感, 图标, 动效, 质感]
---

# visual-craft — 美术精致感走查与打磨

## 技能定位

补 ui-polish-loop 的美术纵深：它管组织与色彩流程，本技能管「看起来贵不贵」——图标语言、空状态美术、动效曲线、材质光影、排版微细节。产出是带量表分数的问题清单与改法，落代码交工程侧。

核心判断：精致感来自一致性与克制，不来自堆效果。每个效果都要回答「它在帮用户理解什么」，答不上就删。

## 触发条件

- 用户说精致感、高级感、美术、质感、图标、空状态、动效相关问题。
- 界面功能已通、要做交付前美术走查。

分流判据：

- 色彩系统、密度、整体打磨迭代，改用 ui-polish-loop。
- 单张图版式问题清单，改用 layout-review。
- 生成海报或社交图，改用 visual-brief-to-image。

## 工作流

1. 先看真实截图（深浅主题、空状态、有数据状态各一张），不看图不评分。
2. 先判表面模式（Operate/Persuade/Read/Experience，见 absorbed-methods），再按 references/craft-checklist.md 七维走查；评审走双路独立评估，交付前补五维审计。：图标、插画空状态、动效、质感、排版、层级、色彩执行。
3. 按 references/scoring-rubric.md 量表打分，每维 0-5 分带证据，低于 3 分给改法与优先级。
4. 改法只给方法与参数（尺寸、曲线、透明度、间距数值），不复制任何受版权保护素材；图标插画优先开源许可证库或自绘 SVG。
5. 截图评审专项：头像统一构造、纵向节奏、中性灰去蓝偏、隐藏零计数与空分组、建议 chip 克制，逐项过 references/screenshot-review.md。
6. 复查：改后同角度截图对比，量表复评，分数不升不算完成；移动端分辨率同查。

## 边界

- 只做美术判断与参数建议，不直接改代码、不部署。
- 不引入未经安全审查的开源技能或脚本；候选先报告审查结果，等确认再装。
- 不用 emoji 当图标，不用外部图片冒充自绘资产。
- 动效必须尊重 prefers-reduced-motion，装饰动效不挡操作。

## 详细参考

- `references/craft-checklist.md`：七维精致感检查清单，走查时逐项过。
- `references/scoring-rubric.md`：截图批判量表与定级标准。
- `references/icon-illustration.md`：图标语言与空状态美术方法。
- `references/motion-material.md`：动效曲线与玻璃光影材质参数。
- `references/open-resources.md`：可吸收开源资源清单与许可证纪律。
- `references/absorbed-methods.md`：Impeccable、Anthropic frontend-design、Vercel Guidelines 方法增量与本地裁决。
- `references/screenshot-review.md`：拿到真实截图做评审时读，含统一头像构造、纵向节奏、中性灰、空与零克制清单。

## Changelog

- 2026-12-12：初始版本，补美术纵深：图标、空状态、动效、质感、量表走查
- 2026-12-12：吸收 Impeccable、Anthropic frontend-design、Vercel Guidelines 方法增量，新增 absorbed-methods，升 1.1.0
- 2026-12-12：新增 screenshot-review 截图评审清单（统一头像、纵向节奏、中性灰、空与零克制），升 1.2.0
