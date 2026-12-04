"""caixuf_skills 校验器子包：按门禁类别拆分，避免单文件膨胀。

模块划分:
    common    公共常量、正则、文件与 frontmatter 工具
    structure 技能结构门禁（frontmatter / 正文骨架 / 双向引用）
    routing   路由真相源门禁（决策树 / README 职责边界表）
    gates     引用门禁（裸行号 / 宿主绝对路径 / emoji / 仓内相对路径）
    roles     角色一致性门禁
    evals     评测集有效性门禁
"""
