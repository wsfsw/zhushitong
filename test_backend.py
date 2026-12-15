"""本机回环集成测试。使用独立临时数据库和模拟模型服务。"""
import json
import os
import secrets
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import server
from fastapi.testclient import TestClient
import httpx
import uvicorn

calls = []


class FakeModel(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert self.path=="/v1/chat/completions"
        assert self.headers["Authorization"]=="Bearer local-test"
        assert payload["model"]=="mock"
        calls.append(payload)
        text=payload["messages"][-1]["content"]
        output=dict(kind="guide",question="在读证明去哪办" if text=="接着说" else text,answer="编造窗口" if self.server.corrupt else self.server.location)
        reply={"choices":[{"message":{"content":json.dumps(output)}}]}
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.end_headers()
        self.wfile.write(json.dumps(reply).encode())


def exercise(c,model):
    def ask(text,**extra):
        return c.post("/ask",json=dict(text=text,**extra)).raise_for_status().json()

    data=c.get("/home").json()
    assert [len(data[k]) for k in ["activities","notices","todos"]]==[5,4,3]
    assert c.get("/search",params={"q":"在"}).json()["groups"][0]["total"]==1
    assert len(c.get("/search",params={"q":"缓考"}).json()["suggest"])==4
    cases="在读证明怎么开 在读证明去哪办 办在读证明要什么材料 我想开证明 在校证明 学籍证明怎么办 就读证明在哪里 在读证书 在校生证明怎么开 在学证明 在读凭证 证明我在上学 证明我在读 证明我还在学校 证明我是学生 证明在校 证明在读 学生身份证明 在读的证明 证明我在校".split()
    for text in cases:
        reply=ask(text)
        assert reply["status"]=="有效" and len(reply["sections"])==4,(text,reply)
    assert len(cases)==20
    print("口语检索 20/20")
    history=reply["history"]
    assert c.get("/notices").json()==data["notices"]
    for notice in data["notices"]:
        assert c.get("/notices/"+notice["id"]).json()["body"]
    assert c.get("/notices/unknown").status_code==404
    services=c.get("/services").json()
    assert len(services["categories"])==5 and services["hot"]==c.get("/services/hot").json()["items"]
    detail=c.get("/guides/"+services["hot"][0]["id"]).json()
    assert c.get("/sources/"+detail["source_id"]).json()["content"]==detail["sections"][3]["content"]
    assert c.get("/sources/enrollment?version=77").status_code==409
    assert [ask(**a)["status"] for a in data["quick_actions"]]==["有效","待核验","有效","待咨询"]
    refusal=ask("帮我查一下我这学期的绩点",history=history)
    assert refusal["history"]==history and refusal["contact"]
    assert ask("那要带照片吗",history=refusal["history"])["status"]=="待核验"
    assert ask("怎么申请交换生")["contact"]
    print("通知、服务、指南、来源、快捷提问和拒答续问通过")
    for text in "图书馆周六开门吗 缓考申请 奖学金怎么拿 宿舍报修 校园卡补办 选课时间 学校几点开门".split():
        prompt=ask(text,history=history)
        assert prompt["needs_college"] and "哪个学院" in prompt["answer"],text
    for name,info in server.CONTACTS.items():
        assert info in ask(name,history=prompt["history"])["answer"],name
    assert "0756-7626277" in ask("我是计算机学院的，缓考怎么办")["answer"]
    assert "0756-7626205" in ask("创新创业学院")["answer"]
    for text in ["查成绩","我的学籍状态"]:
        assert ask(text,history=history)["status"]=="拒答"
    assert ask("写诗")["status"]=="暂不可用"
    print("学院追问、17 个学院咨询、隐私拒答及模型离线降级通过")
    assert ask("在读证")["status"]=="请选择事项"
    for text in ["那要带照片吗","能用电子学生证吗"]:
        follow=ask(text,history=history)
        assert follow["status"]=="待核验" and follow["sections"]==reply["sections"]
    assert ask("多久能拿到",history=history)["status"]=="有效"
    assert not calls
    os.environ["ZST_LLM"]="1"
    assert ask("查成绩")["status"]=="拒答" and not calls
    general=dict(kind="general",question="Python",answer="列表可以修改。",topic="")
    with patch.object(server.review,"draft",return_value=general) as model_call:
        with patch.object(server,"select",side_effect=AssertionError("通用回答不应查询指南")):
            assert ask("Python列表在哪里创建",history=history)["status"]=="通用回答"
            assert ask("如何设计校园管理系统")["answer"]==general["answer"]
        assert model_call.call_count==2
        assert ask("帮我查成绩")["status"]=="拒答" and model_call.call_count==2
        general["answer"]="珠科教务处在虚构窗口"
        assert "虚构窗口" not in ask("随便说点什么")["reply"]
    model.location=detail["sections"][1]["content"][0]
    turns=[dict(question=f"第{i}轮",response=f"回复{i}") for i in range(30)]
    turns[2]["question"]="我的学号是12345678"
    assert ask("接着说",conversation=turns)["answer"]==detail["sections"][1]["content"][0]
    sent=calls.pop()["messages"]
    assert sent[1]["content"]=="第0轮" and sent[-2]["content"]=="回复29"
    assert "12345678" not in str(sent)
    good=ask("在读证明在哪办")
    assert good["model"]=="审核通过",(good,len(calls))
    model.corrupt=True
    result=ask("在读证明在哪办")
    assert len(calls)==2 and "编造窗口" not in str(result) and result["answer"]==model.location and result["model"]=="知识库核对"
    print("本地 OpenAI 兼容 HTTP 通过，模型一致与冲突核对通过")
    os.environ["ZST_LLM"]="0"
    assert c.get("/admin/history").status_code==401
    c.headers["Authorization"]="Bearer "+os.environ["ZST_ADMIN_TOKEN"]
    g=c.get("/admin/guide").json()["body"]
    g["location"]="示例楼 202"
    g["source"]["quote"]=g["source"]["quote"].replace("一层 101 室 1 号窗口","202")
    draft=dict(base=1,guide=g,confirmed=True)
    assert "location" in c.post("/admin/preview",json=draft).json()
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda _:c.post("/admin/publish",json=draft).status_code,range(2)))==[200,409]
    assert ask("要带照片吗",history=history)["status"]=="请确认新版指南"
    assert c.post("/changes",json={"version":1,"done":["student_card"]}).json()["changed"]["location"][1]=="示例楼 202"
    assert c.post("/admin/rollback/1",json=dict(base=2,confirmed=True)).json()["revision"]==3
    assert c.post("/admin/withdraw",json=dict(base=3,confirmed=True)).status_code==200
    assert c.post("/admin/rollback/1",json=dict(base=4,confirmed=True)).status_code==409
    assert c.get("/guide").json()["status"]=="待核验"
    print("维护鉴权、差异预览、并发发布、旧版复核、回退及撤销通过")


def run():
    server.app.state.path="memory://"
    server.app.state.demo=False
    with TestClient(server.app) as c:
        assert c.get("/home").json()["activities"]==[]
        assert c.post("/ask",json={"text":"在读证明"}).json()["status"]=="待核验"
        assert c.get("/search",params={"q":"在"}).json()["groups"]==[]
        print("正式模式空库降级通过")
    with tempfile.TemporaryDirectory(dir=server.ROOT) as folder, ThreadingHTTPServer(("127.0.0.1",0),FakeModel) as model:
        model.corrupt=False
        threading.Thread(target=model.serve_forever,daemon=True).start()
        server.app.state.path=str(Path(folder)/"testdb")
        server.app.state.demo=True
        api=uvicorn.Server(uvicorn.Config(server.app,host="127.0.0.1",port=0,log_level="error",access_log=False))
        thread=threading.Thread(target=api.run,daemon=True)
        with patch.dict(os.environ,NO_PROXY="127.0.0.1",ZST_ADMIN_TOKEN=secrets.token_hex(24),ZST_LLM="0",DEEPSEEK_API_KEY="local-test",
                        DEEPSEEK_MODEL="mock",DEEPSEEK_BASE_URL=f"http://127.0.0.1:{model.server_port}/v1"):
            thread.start()
            try:
                for _ in range(200):
                    if api.started:
                        break
                    time.sleep(.05)
                assert api.started
                port=api.servers[0].sockets[0].getsockname()[1]
                with httpx.Client(base_url=f"http://127.0.0.1:{port}",trust_env=False) as c:
                    exercise(c,model)
            finally:
                api.should_exit=True
                thread.join(10)
                model.shutdown()
        db=server.Store(server.app.state.path)
        try:
            assert db.query(action="get",scope="通用")["revoked"]
            print("数据库重启后撤销状态保留")
        finally:
            db.close()


if __name__=="__main__":
    run()
