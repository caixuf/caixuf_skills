---
name: frontend-design-quality
description: "为商业产品建立或审查前端视觉规范：行业风格、配色、字体、间距、圆角、组件、状态与浏览器验收。整合 UI UX Pro Max、Taste、Impeccable、shadcn/ui、Tailwind、Radix、Lucide、Motion、Storybook、Playwright 等工具；先定 token 再排页面，最后用真实浏览器截图验收。用户提到审美、设计规范、UI 评审、组件库、配色字体、页面精修时使用。"
version: 1.0.0
author: caixuf
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Frontend, Design, UI, UX, DesignSystem, Accessibility]
---

# 前端设计质量 — 商业级审美与设计规范

## 技能定位

为商业产品建立或审查前端视觉规范：先定 token 再排页面，最后用真实浏览器截图验收。

## 触发条件

- 新建页面、后台、仪表盘、官网首屏或数据可视化。
- 现有页面「能用但不好看」：层级混乱、间距不齐、字体随意、颜色过多、状态缺失。
- 选择组件库、图标、动效、图表、拖拽、通知、浮层方案。
- 做 UI 评审、设计走查、浏览器截图验收。
- 需要把审美要求落成可复用的 token、组件规范与检查清单。

不适用：页面转场与连续动效（走 `frontend-continuity-motion`）、后端接口与业务逻辑。

## 核心原则

1. **先规范后页面**：先定行业风格、色彩、字体、间距、圆角、阴影、动效 token，再写组件与页面。
2. **少即是多**：一个页面只保留一个视觉焦点；颜色、字号、圆角、阴影的层级数量受控。
3. **真实内容**：禁止假数据、占位图、演示场景；用真实长文本/短文本/缺图/空列表验证。
4. **状态完整**：每个组件必须有 default / hover / active / focus-visible / disabled / loading / empty / error 状态。
5. **可访问性不是可选项**：对比度、焦点可见、键盘可达、语义标签、reduced motion。
6. **复用现有系统**：工作区已有设计系统或官方 skill 时，以其 token 与组件为准，不另起一套。
7. **不擅自加依赖**：新增组件库/动画库/图标库前先询问；优先用现有技术栈能实现的最小方案。

## 工作流

### 第 1 步：定义产品气质

用 3–5 个词描述行业与气质（例如：汽车工程 / 精密 / 克制 / 高密度 / 可信），并给出反例（不要什么）。输出：

- 目标用户与使用场景。
- 视觉关键词与反例。
- 参考产品（只借鉴结构，不复制品牌）。
- 亮/暗色策略。

### 第 2 步：建立 token

至少覆盖：

| 类别 | 内容 |
|---|---|
| 色彩 | 背景、表面、边框、文字主/次/弱、品牌色、语义色（成功/警告/危险/信息） |
| 字体 | 字族、字号阶梯、行高、字重、字距 |
| 间距 | 4/8 基准网格；页面边距、卡片内边距、组件间距 |
| 圆角 | 小/中/大/胶囊；嵌套同心圆角 |
| 阴影 | 1–3 级；暗色模式用边框/发光替代重阴影 |
| 动效 | 时长、曲线、减弱动态效果（见 `frontend-continuity-motion`） |

落地为 CSS variables / Tailwind theme / 设计变量文件。参考 `references/design-tokens.md`。

### 第 3 步：选组件与工具

按需选型，不堆库。完整清单与适用场景见 `references/tooling-catalog.md`。默认优先级：

1. 现有组件与样式。
2. 无样式、可访问的底层组件（Radix UI 风格）。
3. 可拷源码进项目的组件（shadcn/ui 风格）。
4. 图标（Lucide 风格）。
5. 动效（Motion 或平台原生）。
6. 图表（Recharts 或现有图表库）。
7. 浮层定位（Floating UI 或现有能力）。
8. 拖拽（dnd-kit 或现有能力）。
9. 通知（Sonner 或现有 toast）。
10. Storybook / Playwright 做状态预览与浏览器验收。

### 第 4 步：页面与组件实现

- 先搭布局骨架与信息层级，再填内容，最后加微交互。
- 一个页面只保留一个主行动按钮（primary），其余为 secondary/ghost。
- 表格/列表：固定表头、合理列宽、空态、加载态、错误态、分页/虚拟滚动。
- 表单：标签、帮助文本、错误信息、必填标识、键盘提交。
- 图表：标题、单位、图例、空态、加载态、颜色不超过 5 类。
- 暗色模式：不要简单反色；表面层级用亮度差与边框区分。

### 第 5 步：审美评审

用 `references/design-review-checklist.md` 逐项评审。若环境安装了 Impeccable 等评审 skill，以其规则为准；本清单是离线兜底。

重点抓：

- 视觉层级是否一眼可读。
- 间距是否落在同一网格。
- 字体是否超过 3 个字号层级/2 个字重。
- 颜色是否超过 1 个品牌色 + 语义色。
- 圆角/阴影是否过度。
- 状态是否完整。
- 长文本/短文本/缺图/空列表是否仍然稳定。
- 亮/暗色是否都成立。

### 第 6 步：浏览器验收

用 Playwright 或现有 headless 浏览器：

1. 打开真实页面，设定期望视口（桌面 1440/1600，移动 390）。
2. 截图首屏、长列表、空态、错误态、暗色模式。
3. 检查控制台错误、布局溢出、横向滚动、文字截断、点击热区。
4. 用键盘 Tab 走一遍焦点顺序。
5. 用 reduced motion 模拟再走一遍。
6. 截图与改造前对比，静止画面不得漂移。

## 边界

- 禁止紫色渐变 + 圆角卡片 + 发光阴影的模板化组合，除非品牌明确要求。
- 禁止超过 3 种字体家族、超过 3 个字号层级、超过 2 个字重。
- 禁止用纯黑 `#000` 做正文、用纯白 `#fff` 做大面积背景而不检查对比度。
- 禁止所有卡片同一圆角/同一阴影/同一间距的「全平」页面；需要层级差异。
- 禁止只做 hover 不做 focus-visible；禁止移除 outline 而不给替代焦点样式。
- 禁止用颜色作为唯一状态标识。
- 禁止假数据、假头像、假图表；用真实或明确标注的示例数据。
- 禁止未经询问新增第三方依赖或修改路由架构。

## 详细参考

- `references/tooling-catalog.md` — 17 个设计/组件/动效/验收工具与适用场景。
- `references/design-tokens.md` — token 分组、命名与 CSS 变量示例。
- `references/design-review-checklist.md` — 视觉、组件、状态、响应式、无障碍检查清单。

## Changelog

- 2026-12-02: 初始版本。整合 UI UX Pro Max、Taste、Impeccable、Emil Kowalski、Penpot、shadcn/ui、Tailwind、Radix、Lucide、Motion、Magic UI、Floating UI、Sonner、dnd-kit、Recharts、Storybook、Playwright 的工具矩阵与商业级设计评审流程。
- 2026-12-13：自业务技能库同步通用版，业务案例与标识已脱敏泛化。
