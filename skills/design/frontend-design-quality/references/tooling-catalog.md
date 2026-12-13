# 前端设计工具矩阵

> 选型原则：先用现有技术栈与设计系统；新增依赖前必须询问用户。下表只说明「什么场景用什么」，不要求全部安装。

## 1. 规范与审美

| 工具 | 定位 | 适用场景 | 使用方式 |
|---|---|---|---|
| UI UX Pro Max | 按行业/产品风格生成配色、字体、界面规范 | 从零建 Landing Page、后台、仪表盘 | 先输入行业、用户、气质，产出 token 草案，再由人收敛 |
| Taste Skill | 约束 Agent 按商业产品水准排版、选字体、配图 | 避免模板感、提升首屏与版式 | 作为生成/评审时的审美约束，不替代真实设计决策 |
| Impeccable | 62 条界面质量检查规则，可评审已有页面 | UI 走查、精修、上线前验收 | 对现有页面逐条评审；本仓 `design-review-checklist.md` 是离线兜底 |
| Emil Kowalski Skills | Vercel/Linear 背景的界面与动效经验 | 微交互、曲线、时长、细节手感 | 与 `frontend-continuity-motion` 配合使用 |

## 2. 原型与设计资产

| 工具 | 定位 | 适用场景 | 注意事项 |
|---|---|---|---|
| Penpot | 开源原型设计，可导出前端代码与设计变量 | 需要设计稿/变量交付 | 导出代码只作参考，最终仍按项目技术栈实现 |
| Figma（现有） | 团队设计协作 | 已有设计稿 | 以设计变量为 SSoT，不手抄颜色 |

## 3. 组件与样式

| 工具 | 定位 | 适用场景 | 注意事项 |
|---|---|---|---|
| shadcn/ui | 把组件源码拷进项目改 | 需要可控、可定制的 React 组件 | 不是运行时依赖；按项目设计 token 改样式 |
| Tailwind CSS | 原子类布局/间距/响应式 | 快速实现与统一间距 | 复杂组件抽 `cva`/组件层，不堆长类名 |
| Radix UI | 无样式、可访问的底层交互组件 | 弹窗、下拉、菜单、Tooltip、Tabs | 只提供行为与无障碍，样式需自己接 |
| Lucide | 线条统一的图标库 | 通用图标 | 图标尺寸/线宽统一；不要混用多套图标 |
| Floating UI | 浮层定位、翻转、偏移、边界碰撞 | Tooltip、Popover、Dropdown、Select | 优先用现有组件封装的定位能力，避免重复造轮子 |

## 4. 动效与微交互

| 工具 | 定位 | 适用场景 | 注意事项 |
|---|---|---|---|
| Motion | Web 动画库，弹簧、布局过渡、滚动动画 | 共享元素、布局重排、手势 | 优先复用现有 Motion；不新增依赖除非批准 |
| Magic UI | 带光效/动效的现成组件 | 官网首屏、展示卡片 | 容易模板化，必须按品牌收敛 |
| CSS View Transitions | 浏览器原生共享元素转场 | 页面导航、卡片展开 | 检查目标浏览器版本；不支持时降级为直接更新 |
| FLIP | 测量首末矩形 + transform 过渡 | 列表重排、网格切列表 | 不动画 width/height/top/margin |

## 5. 高频控件

| 工具 | 定位 | 适用场景 | 注意事项 |
|---|---|---|---|
| Sonner | 轻提示通知 | 保存成功、失败、撤销 | 不用于阻塞式确认；错误信息要可操作 |
| dnd-kit | 拖拽排序、看板 | 列表重排、看板换列 | 键盘拖拽与屏幕阅读器播报要可用 |
| Recharts | React 图表 | 后台、分析页 | 颜色不超过 5 类；空态/加载态/单位齐全 |

## 6. 预览与验收

| 工具 | 定位 | 适用场景 | 注意事项 |
|---|---|---|---|
| Storybook | 组件独立预览各种状态 | 调样式、回归、设计评审 | 每个组件至少覆盖 default/loading/empty/error/disabled |
| Playwright | 真实浏览器跑页面、截图、交互 | 响应式、暗色、键盘、reduced motion 验收 | 截图对比要固定视口与字体加载完成时机 |

## 7. 推荐组合

- **快速后台**：现有设计系统 + Tailwind + shadcn/ui 风格组件 + Radix 行为 + Lucide + Recharts。
- **品牌官网**：UI UX Pro Max/Taste 定气质 → 手写布局 → Motion/View Transitions 做首屏与转场 → Playwright 截图验收。
- **复杂交互**：Radix + Floating UI + dnd-kit + Sonner；动效遵循 `frontend-continuity-motion`。
- **上线前**：Impeccable/本仓 checklist 评审 + Storybook 状态预览 + Playwright 真实浏览器验收。
