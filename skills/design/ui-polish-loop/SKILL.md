---
name: ui-polish-loop
description: "把已有界面打磨到精致可用：先定色彩与设计系统，再截图批判迭代，逐轮收密度、层级、空状态与动效，并用对比度与无障碍检查验收。用户说「界面太丑」「色彩好好设计一下」「继续打磨细节」「截图看看效果」「参考某个产品界面」「引入开源 UI 组件」「写一份 DESIGN.md」时使用。若只是审一张成品图的版式问题清单，改用 layout-review；若要落代码改动，改用 change-with-evidence。"
version: 1.1.0
author: caixuf
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [设计, 界面, 色彩, 打磨]
---

# ui-polish-loop — 用截图批判迭代把界面打磨到精致

## 技能定位

把一个已有界面从「能用但粗糙」打磨到「精致可交付」：先定组织方式与色彩系统，再用截图逐轮批判修正，最后用可量化的检查验收。产出是设计判断、色板与规范、逐轮问题清单；落代码由工程侧执行。

核心判断：界面差通常是信息架构与视觉设计问题，不是框架问题。先分清组织（单焦点、密度、层级）与视觉（字号、间距、色阶、边框）两类，再动手。

## 触发条件

- 用户说界面丑、质感差、色彩差、密度太高，要求继续打磨细节。
- 用户要求参考某个成熟产品的界面组织方式，或引入开源 UI 组件提升质感。
- 用户要求沉淀设计规范，例如 DESIGN.md、色板、设计 token。

分流判据：

- 只审一张成品图的对齐层级留白，改用 layout-review。
- 已经定稿、只剩落代码与跑测试，改用 change-with-evidence。
- 还没有界面、只要一张新图，改用 visual-brief-to-image。

## 工作流

1. 先看现状截图：亲眼看图再下判断，不看图不批判。记录密度、焦点、层级、空状态、系统味泄漏五类问题。
2. 定组织方式：主界面只留核心任务，系统型界面降级到设置或二级入口；一屏一个主角、一个下一步。
3. 定色彩系统：按 references/starry-palette.md 的方法先出色板再落样式，语义 token 成套定义，组件不写裸色值。
4. 截图批判迭代：按 references/screenshot-critique.md 每轮截图、逐项批判、只改清单内问题、再截图，至少两轮。
5. 评估开源组件：需要命令面板、菜单、通知、动效时按 references/open-source-ui-eval.md 评估，只引入真正提升质感的。
6. 沉淀规范：把定稿的 token 与规则写成 DESIGN.md，方法见 references/design-md-spec.md，并加防漂移校验。
7. 验收：对比度实测达标、触控目标够大、键盘可达、深浅两主题与移动端都截图核对，结论带数值不带感觉。

## 边界

- 我只做视觉与设计判断，不改代码、不部署；落代码交工程侧，验收标准由本技能给出。
- 我不复制参考产品的代码、图标与品牌资产，只借布局比例与组织方法。
- 我不盲套现成配色推荐：借 token 结构与对比方法，色相按产品主题自创。
- 看不到截图就没有批判结论，缺图时如实说明。

## 详细参考

- `references/starry-palette.md`：定色彩系统时读，含深空主题色板方法、语义 token 与对比硬指标。
- `references/screenshot-critique.md`：每轮截图批判时读，含批判清单与迭代纪律。
- `references/open-source-ui-eval.md`：评估开源 UI 组件时读，含选型判据与引入方式。
- `references/design-md-spec.md`：沉淀设计规范时读，含 DESIGN.md 结构与防漂移办法。
- `references/spec-based-review.md`：审查定级时读，含问题—依据—改法—涉及文件格式与 Web 版审查清单。

## Changelog

- 2026-12-12：初始版本，沉淀界面打磨、星空色彩与截图批判迭代方法
- 2026-12-12：吸收 apple-design-skill 规范依据审查方法，新增 Web 版审查清单 references
