"""珠事通问答：检索分流、证据核验与受限生成。"""
from datetime import date
import json
import math
import os
from time import monotonic

import httpx
import school_profile

MIN_SCORE = float(os.getenv("ZST_MIN_SCORE", "0.65"))
ANSWER_SCORE = float(os.getenv("ZST_ANSWER_SCORE", "0.85"))
if not 0 < MIN_SCORE < ANSWER_SCORE <= 1:
    raise ValueError("检索阈值须满足 0 < ZST_MIN_SCORE < ZST_ANSWER_SCORE <= 1")

CONTACT = "请向主管部门办事窗口核实。"


def route(hits, text):
    scores = {}
    for hit in hits:
        score = hit.get("score")
        if isinstance(score, (int, float)) and math.isfinite(score) and 0 <= score <= 1.000001:
            name = hit["item"]
            scores[name] = max(scores.get(name, 0), min(1.0, score))
    exact = [name for name in scores if name in text]
    candidates = sorted(exact or scores, key=scores.get, reverse=True)
    score = scores[candidates[0]] if candidates else 0.0
    if score < MIN_SCORE:
        return {"status": "无依据", "score": score, "提示": "无法可靠定位事项。" + CONTACT}
    if len(exact) != 1 or score < ANSWER_SCORE:
        return {"status": "请选择事项", "score": score, "候选": candidates[:3],
                "提示": "请确认要办理的具体事项，再查询指南。"}
    return {"item": exact[0], "score": score}


def current(body):
    if not isinstance(body.get("source"), str) or not body["source"].strip():
        return False
    if body.get("withdrawn") or body.get("conflict"):
        return False
    try:
        today = date.today()
        for key in ("valid_from", "valid_until"):
            if key in body:
                value = date.fromisoformat(body[key])
                if (key == "valid_from" and value > today) or (key == "valid_until" and value < today):
                    return False
    except (ValueError, TypeError):
        return False
    return True


def facts_for(body):
    fields = {"submit": "学生提交", "report": "学院上报", "place": "办理地点"}
    facts = {label: body[k] for k, label in fields.items() if body.get(k)}
    if body.get("materials"):
        facts["所需材料"] = "、".join(sorted(body["materials"].values()))
    return facts


def generate(question, evidence, retry, timeout):
    instruction = (
        "仅返回 JSON 对象，包含来源、事项、学院、版本、事实。"
        "原样复制前四项。事实是非空对象，只选与提问有关的字段，逐字复制键和值。"
        "涉及时间时保留学生提交和学院上报两个字段。禁止补写推断或其他字段。"
    )
    if retry:
        instruction += "上次输出未通过审核。请重新对照原始证据，无法回答时返回空对象。"
    res = httpx.post(os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/") + "/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["DEEPSEEK_API_KEY"]},
        timeout=timeout, json={
            "model": os.getenv("DEEPSEEK_MODEL", "deepseek-flash"),
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": json.dumps({"问题": question, "证据": evidence}, ensure_ascii=False)}
            ],
            "response_format": {"type": "json_object"}
        })
    res.raise_for_status()
    return json.loads(res.json()["choices"][0]["message"]["content"])


def verified(data, evidence):
    if not isinstance(data, dict) or data.keys() != evidence.keys():
        return False
    for key in ("来源", "事项", "学院", "版本"):
        if type(data[key]) is not type(evidence[key]) or data[key] != evidence[key]:
            return False
    facts = data["事实"]
    if not isinstance(facts, dict) or not facts:
        return False
    if any(k not in evidence["事实"] or v != evidence["事实"][k] for k, v in facts.items()):
        return False
    dates = {"学生提交", "学院上报"}
    if dates.intersection(facts) and not dates.intersection(evidence["事实"]).issubset(facts):
        return False
    return True


def explain(text, body, *, item="", school="", version=0):
    if not current(body):
        return {"model": "来源待核验", "提示": CONTACT}
    if not os.getenv("DEEPSEEK_API_KEY"):
        return {"model": "未配置密钥", "提示": "仅显示知识库记录。"}
    evidence = {"来源": body["source"], "事项": item, "学院": school,
                "版本": version, "事实": facts_for(body)}
    deadline = monotonic() + 12
    for attempt in range(2):
        remaining = deadline - monotonic()
        if remaining <= 0:
            break
        try:
            data = generate(text, evidence, bool(attempt), remaining)
        except (ValueError, KeyError, IndexError, TypeError):
            continue
        except httpx.HTTPError:
            return {"model": "模型异常", "提示": "仅显示知识库记录。" + CONTACT}
        if monotonic() <= deadline and verified(data, evidence):
            # 只使用校验过的字段名，从本地证据重建文本，不透传模型自由文本。
            summary = [f"{k}：{v}" for k, v in evidence["事实"].items() if k in data["事实"]]
            return {"model": os.getenv("DEEPSEEK_MODEL", "deepseek-flash"), "审核": "通过", "核验摘要": "；".join(summary)}
    return {"model": "审核未通过", "提示": "已拦截模型输出，仅显示知识库记录。" + CONTACT}



def draft(question, conversation, previous_item=""):
    """One model request. Only the current question and bounded dialogue are sent."""
    prompt = (
        "你是珠海科技学院的珠事通，请礼貌自然地使用中文，称用户为您。"
        "理解指代、连续追问和话题切换，历史仅作语境，不能作为校方依据。"
        "只输出 JSON 对象，包含 kind、question、answer 和 topic 字段。"
        "question 是结合上下文补全的独立问句，不得添加未提及的前提。"
        "与本校无关（包括学习、编程、写作、其他学校、一般大学生活）kind=general，"
        "学院名称仅作自我介绍时仍按general回答学习规划，勿重复学院名称、校内规定或联系方式。answer 直接完整回答用户的问题，保留代码和换行，不提本校。"
        "本校即珠科或ZCST。仅本校概况 kind=profile，topic 选自："
        + "、".join(school_profile.FACTS) +
        "。本校在读证明 kind=guide，其他本校具体业务及联系信息 kind=campus。"
        "校内事实只在您有把握时给出候选简答，不确定则 answer 留空，禁止编造。"
        "指代不清时 kind=clarify，answer 简短追问。"
    )
    if previous_item:
        prompt += "最近的已知事项是" + previous_item + "，仅用于理解追问。"
    messages = [{"role":"system", "content":prompt}]
    for turn in conversation:
        messages.extend([{"role":"user","content":turn.question},
                         {"role":"assistant","content":turn.response}])
    messages.append({"role":"user","content":question})
    try:
        r = httpx.post(os.getenv("DEEPSEEK_BASE_URL","https://api.deepseek.com").rstrip("/")+"/chat/completions",
            headers={"Authorization":"Bearer "+os.environ["DEEPSEEK_API_KEY"]}, timeout=45,
            json={"model":os.getenv("DEEPSEEK_MODEL") or "deepseek-flash", "messages":messages,
                  "response_format":{"type":"json_object"},"max_tokens":4096})
        r.raise_for_status()
        obj=json.loads(r.json()["choices"][0]["message"]["content"])
        if isinstance(obj,dict) and isinstance(obj.get("kind"),str) and obj["kind"] in (
                "general","profile","guide","campus","clarify"):
            return {k:obj[k].strip() if isinstance(obj.get(k),str) else ""
                    for k in ("kind","answer","question","topic")}
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError):
        pass
    return None
