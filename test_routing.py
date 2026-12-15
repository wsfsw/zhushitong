"""Regression checks for misclassification and cross-turn failures."""
import os
from unittest.mock import patch
import server
from fastapi.testclient import TestClient

CASES = ["珠科校训是什么", "在读证明在哪里办", "计算机学院电话是多少",
         "帮我查成绩", "校训是什么", "教务处电话是多少",
         "填报高考志愿应该用哪个代码", "申请缓考需要医院证明吗"]


def exercise(demo):
    server.app.state.demo = demo
    server.app.state.path = "memory://"
    draft = dict(kind="general", answer="虚构内容", question="随便聊聊", topic="")
    with TestClient(server.app) as c, patch.object(server.review,"draft",return_value=draft):
        def ask(text, previous=None, history=None):
            ctx=[dict(question=x,response="测试回复") for x in previous or []]
            r=c.post("/ask",json=dict(text=text,conversation=ctx,history=history or []))
            r.raise_for_status()
            return r.json()
        for text in CASES:
            r=ask(text)
            assert "虚构内容" not in str(r) and r["status"]!="通用回答", (text,r)
        print("demo" if demo else "empty", "8/8 injected answers blocked")
        assert "13684" in ask("填报高考志愿应该用哪个？")["reply"]
        assert ask("如果电话打不通怎么办？")["needs_college"]
        assert "7626277" in ask("联系不上教务处",["我是计算机学院的"])["reply"]
        previous=["我想申请缓考","我是商学院的。"]
        assert "7626115" in ask("需要医院证明吗？",previous)["reply"]
        assert "老师您好" in ask("帮我组织一下怎么跟老师说。",previous)["reply"]
        assert "7629018" in ask("那学工办的电话呢？",["电子信息工程学院。"])["reply"]
        assert "7626277" in ask("转到计算机学院应该联系谁",previous)["reply"]
        transfer=["我是商学院的。","我想转到计算机学院，应该联系谁？"]
        assert "商学院" in ask("你还记得我是哪个学院的吗？",transfer)["reply"]
        assert "7626115" in ask("我们学院的教学办电话呢？",transfer)["reply"]
        assert "教学办地点" in ask("我们学院的教学办电话呢？",transfer)["reply"]
        assert "我是商学院" in ask("帮我组织一下怎么跟老师说。",["转专业"]+transfer)["reply"]
        both = "我是电子信息工程学院的，想转到计算机学院，联系谁？"
        first = ask(both)
        assert "7626277" in first["reply"] and not first.get("needs_college")
        assert "7629605" in ask("那我们学院的教学办电话呢？",[both])["reply"]
        assert "电子信息工程学院" in ask("你还记得我是哪个学院的吗？",[both])["reply"]
        missing = ask("创新创业学院学工办电话是多少？")["reply"]
        assert "暂未收录学工办电话" in missing and "教学办 0756-7626205" in missing
        assert "暂未收录" not in ask("计算机学院学生工作办公室电话呢？")["reply"]
        course = "我们学校有这门课吗？"
        prior = ["我想学 Python，什么是列表？","举一个简单的例子。"]
        result = ask(course,prior)
        assert "Python" in result["reply"] and "无法确认" in result["reply"] and result["needs_college"]
        assert "课程名称" in ask(course)["reply"]
        assert "7626376" in ask(course,["我是大数据学院的学生，想学习人工智能"])["reply"]
        assert "线性代数" in ask(course,prior+["请介绍《线性代数》"])["reply"]
        draft["answer"]="从 Python 编程开始学习。"
        assert ask("我是大数据学院的学生，想学习人工智能，应该从哪里开始？")["answer"]==draft["answer"]
        draft["answer"]="请拨打0756-0000000"
        assert "0000000" not in ask("请问如何学习人工智能")["reply"]
        with patch.dict(os.environ,ZST_LLM="0"):
            assert "民办" in ask("珠海科技学院是公办大学吧？")["reply"]
            if demo:
                d=ask("在读证明怎么办")
                assert "209室" not in str(d) and "身份证" not in str(d)
                material=ask("那我需要准备什么？",history=d["history"])
                assert "学号" in material["answer"] and "确认" in material["answer"]
                assert all(v["required"]!="必需" and v["required"] is not True
                           for v in d["sections"][0]["content"].values())


if __name__=="__main__":
    with patch.dict(os.environ,ZST_LLM="1",DEEPSEEK_API_KEY="mock"):
        for demo in (True,False):
            exercise(demo)
