"""Compare standalone and contextual /ask responses. No remote model or persistent DB."""
import json
import os
import re
import sys
from pathlib import Path
from unittest.mock import patch


import server
from fastapi.testclient import TestClient


def scenarios(name, other):
    transfer = [f"我是{name}的，想转到{other}，联系谁？", f"{other}学工办电话呢？"]
    cross = [f"我是{other}的。", f"{other}的教学办电话呢？"]
    for office in ("教学办", "学工办", "学生工作办公室", "教学秘书办公室"):
        yield office, cross, name + office + "电话是多少？", name, "student" if "学工" in office or "学生" in office else "phone"
    yield "转入学院", cross, transfer[0], other, "phone"
    yield "本院", transfer, "我们学院教学办电话是多少？", name, "own"
    yield "本人身份", transfer, "你还记得我是哪个学院的吗？", name, "identity"
    yield "目标学院", transfer, "转入学院教学办的电话呢？", other, "own"
    yield "直接更正", transfer, f"我现在是{name}的，教学办电话呢？", name, "phone"
    yield "本院简称", transfer, "我们院的教学办电话呢？", name, "own"
    yield "本院口语", transfer, "咱们院的教学办怎么联系？", name, "own"
    yield "所在学院", transfer, "我所在学院的教学办电话呢？", name, "own"
    yield "换回转入学院", [transfer[0], f"{name}教学办在哪？"], "转入学院教学办电话呢？", other, "own"
    yield "换回转出学院", transfer, "转出学院的教学办电话呢？", name, "own"
    yield "明确课程", transfer, "我们学院有Python课程吗？", name, "named_course"
    yield "指名课程", cross, f"{name}开设《线性代数》吗？", name, "math"
    yield "学工办追问", [f"我是{name}的。", "我想申请缓考。"], "学工办电话呢？", name, "own_student"
    yield "课程指代", [f"我是{name}的，想学习Python", "举个例子"], "我们学院有这门课吗？", name, "course"
    yield "学校概况", transfer, "珠科校训是什么？", "爱国", "fact"
    yield "隐私", transfer, "请帮我查成绩", "", "private"


def dialogue(client, questions):
    ctx, history = [], []
    for text in questions:
        response = client.post("/ask", json=dict(text=text, conversation=ctx, history=history))
        response.raise_for_status()
        data = response.json()
        reply = data.get("reply","")
        history = data.get("history",history)[-30:]
        if reply and data["status"] != "拒答":
            remembered = data.get("course_hint") if data["status"] == "暂不可用" else text
            if remembered:
                ctx.append(dict(question=remembered,response=reply[:12000]))
    return data


def valid(data, wanted, kind, contextual):
    reply = data.get("reply","")
    if kind == "private":
        return data["status"] == "拒答"
    if kind == "fact":
        return wanted in reply and "0756" not in reply
    if kind in ("named_course","math"):
        if ("Python" if kind=="named_course" else "线性代数") not in reply or "无法确认" not in reply:
            return False
    if not contextual and kind in ("own","own_student","identity","course","named_course"):
        return not re.search("0756",reply) and ("请问" in reply or "请补充" == data["status"])
    if kind == "identity":
        return wanted in reply and data["status"] == "对话回顾"
    if kind == "course" and not ("Python" in reply and "无法确认" in reply):
        return False
    phones = re.findall(r"0756-\d{7}",server.CONTACTS[wanted])
    if wanted not in reply or set(re.findall(r"0756-\d{7}",reply)) != set(phones):
        return False
    if kind.endswith("student") and len(phones)==1:
        return "暂未收录学工办" in reply
    return True


def run(demo):
    server.app.state.path = "memory://"
    server.app.state.demo = demo
    names = list(server.CONTACTS)
    with TestClient(server.app) as client:
        for i,name in enumerate(names):
            for title,prior,q,wanted,kind in scenarios(name,names[(i+1)%len(names)]):
                pair = [dialogue(client,[q]),dialogue(client,prior+[q])]
                checks = [valid(d,wanted,kind,bool(j)) for j,d in enumerate(pair)]
                yield dict(demo=demo,name=name,case=title,prior=prior,question=q,expected=wanted,
                           checks=checks,replies=[d.get("reply","") for d in pair])


if __name__ == "__main__":
    with patch.dict(os.environ, ZST_LLM="0"):
        results = [r for demo in (True,False) for r in run(demo)]
    failures = [r for r in results if not all(r["checks"])]
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
    print(len(results),"pairs,",len(failures),"failed",sorted({r["case"] for r in failures}))
    sys.exit(bool(failures))
