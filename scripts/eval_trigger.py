#!/usr/bin/env python3
"""caixuf_skills 触发评测：确定性 lexical 打分器 + 可选 LLM 裁判。

用法:
    python3 scripts/eval_trigger.py --runs 3 --split train
    python3 scripts/eval_trigger.py --runs 3 --split validation
    python3 scripts/eval_trigger.py --mode llm --judge-cmd "python3 judge.py"

三项指标:
    1. 正例召回率：正例 top-1 命中 skill 列表任一 id 的比例
    2. 反例误触发率：反例被判「触发了某个技能」的比例（越低越好）
    3. 误路由表：正例没命中时实际是哪个技能抢走了（目标 -> 实际 聚合计数）

退出码: 0 = 达标，1 = 召回率/误触发率不达标，2 = 无法评测（缺输入或 judge 不可用）
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from validators.common import EVALS_FILE, ROUTER_ID, discover_skills  # noqa: E402
from validators.yamlio import load_frontmatter  # noqa: E402

RE_EN = re.compile(r"[a-z0-9]+")
RE_CJK = re.compile(r"[\u4e00-\u9fff]+")
DEFAULT_MIN_SCORE = 0.10


class JudgeError(Exception):
    """judge 不可用或输出不合法。"""


def tokenize(text: str):
    """英文按词（小写），中文按字符 bigram。"""
    low = (text or "").lower()
    tokens = set(RE_EN.findall(low))
    for segment in RE_CJK.findall(low):
        if len(segment) == 1:
            tokens.add(segment)
            continue
        for i in range(len(segment) - 1):
            tokens.add(segment[i:i + 2])
    return tokens


def load_candidates():
    """从各技能 SKILL.md 的 name + description 抽特征。"""
    candidates = []
    missing = []
    for sid, skill_dir in sorted(discover_skills().items()):
        data, _, errors = load_frontmatter(skill_dir / "SKILL.md")
        if data is None or errors:
            missing.append(sid)
            continue
        name = data.get("name")
        description = data.get("description")
        if not isinstance(description, str) or not description.strip():
            missing.append(sid)
            continue
        tokens = tokenize("%s %s" % (name or sid, description))
        candidates.append({"id": sid, "description": description, "tokens": tokens})
    return candidates, missing


class LexicalIndex:
    """idf 加权的余弦相似度索引。"""

    def __init__(self, candidates):
        self.candidates = candidates
        total = len(candidates)
        df = Counter()
        for cand in candidates:
            for token in cand["tokens"]:
                df[token] += 1
        self.idf = {t: math.log((total + 1) / (v + 1)) + 1.0 for t, v in df.items()}
        # 语料外 token（df=0）用同一条平滑公式取 idf：它不会给任何技能加分，
        # 但会稀释查询向量，让"泛词撞词"的查询自然掉到阈值以下。
        self.default_idf = math.log(total + 1) + 1.0
        self.vectors = {}
        for cand in candidates:
            vec = {t: self.idf[t] for t in cand["tokens"]}
            norm = math.sqrt(sum(v * v for v in vec.values()))
            self.vectors[cand["id"]] = (vec, norm or 1.0)

    def score(self, query_tokens):
        """返回按 (分数降序, id 升序) 排好的 (score, skill_id) 列表。"""
        qvec = {t: self.idf.get(t, self.default_idf) for t in query_tokens}
        qnorm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
        scored = []
        for cand in self.candidates:
            dvec, dnorm = self.vectors[cand["id"]]
            dot = sum(w * dvec.get(t, 0.0) for t, w in qvec.items())
            scored.append((dot / (qnorm * dnorm), cand["id"]))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return scored


def predict_lexical(index, query, min_score):
    """确定性打分：top-1 低于阈值判不触发。返回 (skill | None, 分数, 排行)。"""
    scored = index.score(tokenize(query))
    if not scored:
        return None, 0.0, []
    best, best_id = scored[0]
    return (best_id if best >= min_score else None), best, scored


def majority(votes):
    """多数票；并列则没有明确多数，判不触发。"""
    counts = Counter(votes)
    top = max(counts.values())
    winners = [key for key, value in counts.items() if value == top]
    if len(winners) > 1:
        return None
    return winners[0]


def run_judge(cmd, payload, known_ids):
    """调用 judge 命令，期望它输出一行 JSON {"skill": "<id>" 或 null}。"""
    try:
        proc = subprocess.run(
            cmd, shell=True, input=json.dumps(payload, ensure_ascii=False),
            capture_output=True, text=True, timeout=180,
        )
    except Exception as exc:  # noqa: BLE001 - 命令不存在/超时等
        raise JudgeError("judge 命令无法执行: %s" % exc)
    if proc.returncode != 0:
        detail = (proc.stderr or "").strip()[:300]
        raise JudgeError("judge 退出码 %d: %s" % (proc.returncode, detail))
    for line in reversed((proc.stdout or "").strip().splitlines()):
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and "skill" in data:
            skill = data["skill"]
            if skill is None:
                return None
            if isinstance(skill, str):
                if skill not in known_ids:
                    raise JudgeError("judge 返回了未知技能 id: %s" % skill)
                return skill
            raise JudgeError("judge 返回的 skill 字段类型非法: %r" % (skill,))
    raise JudgeError('judge 未输出预期的一行 JSON（形如 {"skill": "id"} 或 {"skill": null}）')


def load_queries(split):
    """读取评测集并按 split 过滤。"""
    if not EVALS_FILE.is_file():
        raise SystemExit("缺少评测集: %s" % EVALS_FILE)
    try:
        data = json.loads(EVALS_FILE.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        raise SystemExit("评测集解析失败: %s" % exc)
    queries = data.get("queries") or []
    if split:
        queries = [q for q in queries if q.get("split") == split]
    if not queries:
        raise SystemExit("评测集为空（split=%s）" % (split or "all"))
    return queries


def predict_all(queries, candidates, args):
    """给每条 query 产出预测，返回 {query id: (skill | None, 分数, 备注)}。"""
    ids = {c["id"] for c in candidates}
    index = LexicalIndex(candidates)
    out = {}
    for query in queries:
        text = query.get("query", "")
        if args.mode == "lexical":
            skill, score, _ = predict_lexical(index, text, args.min_score)
            out[query["id"]] = (skill, score, "lexical")
            continue
        payload = {
            "query": text,
            "skills": [{"id": c["id"], "description": c["description"]} for c in candidates],
        }
        votes = [run_judge(args.judge_cmd, payload, ids) for _ in range(max(1, args.runs))]
        out[query["id"]] = (majority(votes), 0.0, "llm votes=%d" % len(votes))
    return out


def compute_metrics(queries, preds):
    """三项指标：召回率、误触发率、误路由表。"""
    positives = [q for q in queries if q.get("should_trigger") is True]
    negatives = [q for q in queries if q.get("should_trigger") is False]
    hits = sum(1 for q in positives if preds.get(q["id"], (None,))[0] in (q.get("skill") or []))
    trigged = sum(1 for q in negatives if preds.get(q["id"], (None,))[0] is not None)
    recall = hits / len(positives) if positives else 0.0
    false_trigger = trigged / len(negatives) if negatives else 0.0
    misroute = Counter()
    for query in positives:
        actual = preds.get(query["id"], (None,))[0]
        if actual in (query.get("skill") or []):
            continue
        targets = [s for s in (query.get("skill") or []) if s != ROUTER_ID]
        label = "+".join(targets) if targets else ROUTER_ID
        misroute["%s -> %s" % (label, actual or "none")] += 1
    return {
        "total": len(queries),
        "positive": len(positives),
        "negative": len(negatives),
        "recall": recall,
        "recall_hit": hits,
        "false_trigger": false_trigger,
        "false_trigger_count": trigged,
        "misroute": dict(misroute),
    }


def report(queries, preds, metrics, args, missing):
    """打印人读结果。"""
    print("[EVAL] mode=%s split=%s runs=%d total=%d positive=%d negative=%d"
          % (args.mode, args.split or "all", args.runs, metrics["total"],
             metrics["positive"], metrics["negative"]))
    if args.mode == "lexical":
        print("[EVAL] lexical 模式为确定性打分器，runs 不改变结果")
    if missing:
        print("[EVAL] 警告：以下技能描述缺失，已排除出候选: %s" % ", ".join(missing))
    print("[EVAL] 正例召回率 recall = %.3f (%d/%d)"
          % (metrics["recall"], metrics["recall_hit"], metrics["positive"]))
    print("[EVAL] 反例误触发率 false_trigger = %.3f (%d/%d)"
          % (metrics["false_trigger"], metrics["false_trigger_count"], metrics["negative"]))
    print("[EVAL] 误路由表 misroute:")
    if metrics["misroute"]:
        for key, count in sorted(metrics["misroute"].items(), key=lambda kv: (-kv[1], kv[0])):
            print("[EVAL]   %s: %d" % (key, count))
    else:
        print("[EVAL]   (空)")
    if args.verbose:
        for query in queries:
            skill, score, note = preds.get(query["id"], (None, 0.0, ""))
            hit = skill in (query.get("skill") or []) if skill else False
            print("[EVAL]   id=%s split=%s should_trigger=%s pred=%s score=%.4f hit=%s | %s"
                  % (query["id"], query.get("split"), query.get("should_trigger"),
                     skill or "none", score, hit, query.get("query", "")))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="评测 caixuf_skills 的触发可路由性")
    parser.add_argument("--mode", choices=("lexical", "llm"), default="lexical")
    parser.add_argument("--split", choices=("train", "validation"), default="")
    parser.add_argument("--runs", type=int, default=1, help="每个 query 的判定次数（llm 模式投票）")
    parser.add_argument("--min-score", type=float, default=DEFAULT_MIN_SCORE,
                        help="lexical 模式下的触发阈值")
    parser.add_argument("--min-recall", type=float, default=0.8, help="正例召回率下限")
    parser.add_argument("--max-false-trigger", type=float, default=0.2, help="反例误触发率上限")
    parser.add_argument("--judge-cmd", default=os.environ.get("CAIXUF_SKILLS_JUDGE_CMD", ""),
                        help="llm 模式裁判命令（默认读环境变量 CAIXUF_SKILLS_JUDGE_CMD）")
    parser.add_argument("--verbose", action="store_true", help="打印逐条明细")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = parser.parse_args(argv)
    if args.mode == "llm" and not args.judge_cmd:
        print("[EVAL] llm 模式需要 judge 命令：请用 --judge-cmd 或设置 CAIXUF_SKILLS_JUDGE_CMD",
              file=sys.stderr)
        return 2
    queries = load_queries(args.split)
    candidates, missing = load_candidates()
    if not candidates:
        print("[EVAL] 没有可用技能描述，无法评测（技能描述缺失）", file=sys.stderr)
        return 2
    try:
        preds = predict_all(queries, candidates, args)
    except JudgeError as exc:
        print("[EVAL] judge 不可用：%s" % exc, file=sys.stderr)
        print("[EVAL] 请检查 --judge-cmd / CAIXUF_SKILLS_JUDGE_CMD；不做静默降级。",
              file=sys.stderr)
        return 2
    metrics = compute_metrics(queries, preds)
    if args.json:
        print(json.dumps({
            "mode": args.mode,
            "split": args.split or "all",
            "runs": args.runs,
            "min_score": args.min_score,
            "missing_descriptions": missing,
            "metrics": metrics,
            "predictions": {q["id"]: {"skill": preds[q["id"]][0], "score": preds[q["id"]][1]}
                            for q in queries if q["id"] in preds},
        }, ensure_ascii=False, indent=2))
    else:
        report(queries, preds, metrics, args, missing)
    if metrics["recall"] < args.min_recall:
        print("[EVAL] 不达标：召回率 %.3f < %.3f" % (metrics["recall"], args.min_recall),
              file=sys.stderr)
        return 1
    if metrics["false_trigger"] > args.max_false_trigger:
        print("[EVAL] 不达标：误触发率 %.3f > %.3f"
              % (metrics["false_trigger"], args.max_false_trigger), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
