# 设计 token 分组与命名

> 目标：让颜色、字体、间距、圆角、阴影、动效成为单一真相源。优先复用产品现有 token；下表是缺失时的最小集合。

## 1. 命名约定

- 语义优先，不用具体色值命名：`--color-surface` 而不是 `--color-gray-100`。
- 层级用 `surface-0/1/2`、`text-primary/secondary/muted`。
- 状态用 `success/warning/danger/info`，不要用 `green/red`。
- 组件 token 引用基础 token，不直接写死值。

## 2. 颜色

```css
:root {
  /* 背景与表面 */
  --color-bg: #f8f8f7;
  --color-surface-0: #ffffff;
  --color-surface-1: #f7f7f5;
  --color-surface-2: #efeeea;

  /* 边框与分隔 */
  --color-border: #e4e3de;
  --color-border-strong: #d4d3ce;

  /* 文字 */
  --color-text-primary: #17171a;
  --color-text-secondary: #57575c;
  --color-text-muted: #9a9a9e;
  --color-text-inverse: #ffffff;

  /* 品牌与语义 */
  --color-brand: #0f766e;
  --color-brand-strong: #0d655e;
  --color-success: #059669;
  --color-warning: #d97706;
  --color-danger: #be123c;
  --color-info: #2563eb;

  /* 焦点 */
  --color-focus-ring: #0f766e;
}

.dark {
  --color-bg: #090b0f;
  --color-surface-0: #0d1016;
  --color-surface-1: #11141b;
  --color-surface-2: #171b24;
  --color-border: #27272a;
  --color-border-strong: #3f3f46;
  --color-text-primary: #e8eaef;
  --color-text-secondary: #9aa1af;
  --color-text-muted: #5f6672;
  --color-text-inverse: #090b0f;
  --color-brand: #2dd4bf;
  --color-brand-strong: #5eead4;
  --color-success: #34d399;
  --color-warning: #fbbf24;
  --color-danger: #fb7185;
  --color-info: #60a5fa;
  --color-focus-ring: #2dd4bf;
}
```

要求：
- 正文对比度 ≥ 4.5:1；大字号 ≥ 3:1。
- 暗色模式不要简单反色；用表面亮度差 + 边框建立层级。
- 语义色只用于状态，不用于装饰。

## 3. 字体

```css
:root {
  --font-sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  --font-mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;

  --text-xs: 11px;
  --text-sm: 12px;
  --text-base: 14px;
  --text-lg: 16px;
  --text-xl: 20px;
  --text-2xl: 24px;
  --text-3xl: 32px;

  --leading-tight: 1.2;
  --leading-normal: 1.5;
  --leading-relaxed: 1.7;

  --weight-regular: 400;
  --weight-medium: 500;
  --weight-semibold: 600;
}
```

要求：
- 字体家族不超过 3 种；字号层级不超过 3 个主要层级（正文/标题/辅助）。
- 字重不超过 2 种（regular + medium/semibold）。
- 数字/ID/代码用等宽字体，避免对齐跳动。

## 4. 间距与网格

```css
:root {
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
  --space-10: 40px;
  --space-12: 48px;
}
```

要求：
- 4/8 基准网格；所有 margin/padding 落在网格上。
- 页面边距 > 卡片内边距 > 组件间距，层级清晰。
- 列表行高与表格单元格 padding 统一。

## 5. 圆角与阴影

```css
:root {
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --radius-xl: 18px;
  --radius-pill: 999px;

  --shadow-1: 0 1px 2px rgba(0, 0, 0, 0.04);
  --shadow-2: 0 2px 12px rgba(0, 0, 0, 0.06);
  --shadow-3: 0 8px 30px rgba(0, 0, 0, 0.10);
}
```

要求：
- 嵌套圆角 = 外圆角 - 内边距，保持同心。
- 阴影最多 3 级；暗色模式优先用边框与表面亮度差。

## 6. 动效

时长、曲线、缩放、交错与 reduced motion 参数见 `frontend-continuity-motion/references/motion-tokens.yaml`。本 skill 只定义 token 位置，不重复动效规范。

## 7. 组件 token 示例

```css
:root {
  --button-primary-bg: var(--color-brand);
  --button-primary-text: var(--color-text-inverse);
  --button-primary-hover: var(--color-brand-strong);
  --button-focus-ring: var(--color-focus-ring);

  --card-bg: var(--color-surface-0);
  --card-border: var(--color-border);
  --card-radius: var(--radius-lg);
  --card-padding: var(--space-4);
  --card-shadow: var(--shadow-1);
}
```

组件只消费组件 token，不直接写基础色值；换主题时只改 token 层。
