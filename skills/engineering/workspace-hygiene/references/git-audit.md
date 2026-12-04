# Git 仓未推送与分叉盘点

本文件只做只读盘点，除 `git fetch` 外不改仓库状态。开始前先确认远程名，以下用 `origin` 举例；远程不叫 origin 时替换成实际名称。

## 1. 工作区与 worktree

- `git status --short --branch`：看当前分支、ahead/behind、已修改、已暂存、未跟踪。只报告，不清理。
- `git worktree list --porcelain`：列出主工作区与所有 linked worktree。同时看 `.git/worktrees/` 是否存在，确认没有隐藏的 worktree 元数据。
- 工作区干净不代表没有未推送提交；两者要分开报。

## 2. 本地分支与上游

- `git branch -vv --all`：看每个本地分支的 upstream、ahead/behind 与 `gone` 状态。
- 没有 upstream 的分支要单独列出；`gone` 表示远端分支已删除，本地提交可能只剩这一份。
- 不要只看 `git status` 的当前分支，其它本地分支也可能有未推送提交。

## 3. 未推送提交的正确计数

- 只看远程分支：`git rev-list --count <branch> --not --remotes=origin`。
- 这个数会把「已被推送 tag 覆盖的旧历史」也算进去，因为 `--remotes` 不包含 tag。判断是否真的没有远程副本时，要同时排除 tag：
  `git rev-list --count <branch> --not --remotes=origin --tags`。
- 报告时把两个数都写出来，并说明差异来自 tag 覆盖，不要直接说「有 N 个提交没推送」。
- 历史分叉时先看 `git merge-base <branch> origin/main`；没有共同祖先就明确写「无共同祖先」，不要按普通 ahead/behind 解释。

## 4. tag 与远端副本

- 本地 tag 名字都在远端，不代表指向同一个提交。分别取本地与远端的 peeled commit 比对：
  `git rev-parse refs/tags/<tag>^{}` 与 `git ls-remote --tags origin refs/tags/<tag>^{}`。
- 同名 tag 指向不同提交时，说明本地 tag 属于旧历史，不能当作远端发布 tag 的备份。
- 不要为了「对齐」强推 tag；先确认哪套历史是权威。

## 5. 远端未合并分支

- 列出远端分支相对主线独有的提交：
  `git rev-list --count origin/<branch> --not origin/main`。
- 这些分支已经推送，只是没合并；报告时与「未推送」分开写，避免混淆。
- 用 `git branch -r --contains <commit>` 判断某个本地提交是否已经包含在任一远端分支里。

## 6. 悬空 stash 与不可达提交

- `git stash list` 为空不代表没有 stash 残留；被 drop 的 stash 可能只剩不可达提交。
- `git fsck --unreachable --no-reflogs` 列出不可达对象；筛 `commit`，看提交说明里是否出现 `WIP on` 或 `On <branch>`。
- 对可疑提交用 `git show --stat <commit>` 看改动范围，再用 `git diff <commit>^1 <commit> --name-only` 取出触达文件，逐个比较文件 blob 与当前 HEAD 是否一致：
  `git rev-parse HEAD:<path>` 与 `git rev-parse <commit>:<path>`。
- 多数文件 blob 相同只能说明「大概率已被后续提交覆盖」，不能证明全部内容都已保留；残余文件要单独列给用户。
- 不可达提交随时可能被 GC；需要保留时先建 ref 或导出 patch，再谈清理。

## 7. 报告口径

按下面四组分开写，不要混成一句「没有未推送内容」：

1. 未提交：已修改、已暂存、未跟踪、被忽略。
2. worktree：主工作区路径、linked worktree、缺失的元数据。
3. 本地分支：ahead/behind、upstream 状态、未推送提交数（排除 tag 后的真实数）。
4. 远端与残留：远端未合并分支、同名 tag 指向差异、悬空 stash 与不可达提交。

每组都给命令与关键输出，状态类结论注明观测日期。未经用户确认不删除分支、不 drop stash、不 push、不强推 tag。
