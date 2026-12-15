"""Verify grounded profile answers and separation from guide and personal queries."""
from unittest.mock import patch
import os
import server
from fastapi.testclient import TestClient

cases = {
    "珠科几几年办的？":"2004年5月18日",
    "ZCST原名叫什么":"吉林大学珠海学院",
    "吉珠什么时候转设的":"2021",
    "珠海科技学院校训是啥？":"爱国、勤奋、和谐、创新",
    "珠科是公办还是民办的":"民办",
    "学校归谁管":"广东省教育厅",
    "学校标识码是什么":"4144013684",
    "报考代码多少":"13684",
    "珠科在哪儿":"安基东路8号",
    "学校邮编":"519041",
    "学校官网":"www.zcst.edu.cn",
    "珠科招生官网":"zsb.zcst.edu.cn",
    "珠科有几个二级学院":"18个",
    "学校本科专业有多少":"71个",
    "珠海科技学院有几大学科":"9个",
    "学校有多少学生":"31000",
    "珠科有多少教职工":"两千余人",
    "学校占地多大":"2421",
    "咱学校临海吗":"临海",
    "学校定位":"应用型",
    "今年珠科软科排名":"2026",
    "学校获得过哪些荣誉":"全国文明校园",
    "珠科学士学位":"2011",
    "珠科有硕士点吗":"立项建设",
    "珠科有什么特色专业":"12个",
    "简单介绍一下珠科":"ZCST",
}
if __name__=="__main__":
    server.app.state.path="memory://"
    server.app.state.demo=True
    with patch.dict(os.environ,ZST_LLM="0"), TestClient(server.app) as c:
        def ask(text,history=None):
            r=c.post("/ask",json={"text":text,"history":history or []})
            assert r.status_code==200,r.text
            result=r.json()
            assert result["reply"].startswith(("您好","请问您","抱歉","不客气")),text
            return result
        for text,expected in cases.items():
            data=ask(text)
            assert data["status"]=="学校信息" and expected in data["reply"] and data["sources"],(text,data)
        history=data["history"]
        assert "安基东路" in ask("地址呢",history)["reply"]
        assert "31000" not in ask("地址呢",history)["reply"]
        for q in ("珠科专业和学院各有多少","学校代码是多少","珠科的地址和邮编"):
            reply=ask(q)["reply"]
            assert any(a in reply and b in reply for a,b in [("18个","71个"),("13684","4144013684"),("安基东路","519041")]),q
        assert ask("地址呢")["status"]=="请补充"
        assert ask("珠科2025年排名")["status"]=="请补充"
        assert ask("清华大学的校训是什么")["status"]!="学校信息"
        assert ask("在校生证明怎么开",history)["status"]=="有效"
        assert ask("珠科在读证明去哪办")["status"]=="有效"
        assert ask("帮我查成绩")["status"]=="拒答"
        assert ask("学校选课时间")["needs_college"]
        assert "0756-7626277" in ask("计算机学院")["reply"]
        assert ask("谢谢")["status"]=="问候"
        print(len(cases),"profile cases + follow-ups, routing and polite replies passed")
