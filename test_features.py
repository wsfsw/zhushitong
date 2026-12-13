import io
import json
import os
import secrets
import zipfile
from unittest.mock import patch
import server
from fastapi.testclient import TestClient


def exercise(c):
    headers={"Authorization":"Bearer "+os.environ["ZST_ADMIN_TOKEN"]}
    def call(method,path,**kwargs):
        if path.startswith("/admin/"):
            kwargs["headers"]=headers
        r=c.request(method,path,**kwargs)
        assert r.status_code==200,(path,r.text)
        return r.json()

    assert c.get("/admin/documents").status_code==401
    assert c.get("/todos").status_code==401
    a,b=[{"X-Session":c.get("/profile").json()["session"]} for _ in range(2)]
    todo=call("POST","/todos",headers=a,json={"title":"核对指南","deadline":"2027-01-01"})
    path="/todos/"+todo["id"]
    assert c.patch(path,headers=b,json={"done":True}).status_code==404
    assert call("PATCH",path,headers=a,json={"done":True})["done"]
    agenda=call("GET","/todos",headers=a)
    assert any(t["id"]==todo["id"] and t["done"] for t in agenda)
    assert all(t["id"]!=todo["id"] for t in call("GET","/todos",headers=b))
    assert call("GET","/home",headers=a)["todos"]==agenda
    fav=call("POST","/favorites",headers=a,json={"guide_id":"enrollment"})
    assert len(call("GET","/favorites",headers=a))==1
    assert c.delete("/favorites/"+fav["id"],headers=b).status_code==404
    call("DELETE","/favorites/"+fav["id"],headers=a)
    call("POST","/ask",headers=a,json={"text":"在读证明怎么办"})
    assert len(call("GET","/history",headers=a))==1
    assert not call("GET","/history",headers=b)
    assert call("DELETE","/history",headers=a)["deleted"]==1
    assert not call("GET","/history",headers=a)
    print("personal isolation passed")
    call("POST","/ask",json={"text":"图书馆几点开门"})
    assert call("GET","/admin/unanswered")
    call("POST","/feedback",json={"message":"地点变更 13800000000"})
    assert "13800000000" not in str(call("GET","/admin/feedback"))
    assert call("GET","/admin/statistics")["total"]==2
    assert call("GET","/admin/model/status")["status"]=="未配置密钥"
    print("operations passed")
    doc=io.BytesIO()
    with zipfile.ZipFile(doc,"w") as z:
        z.writestr("word/document.xml",'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>测试段落</w:t></w:r></w:p></w:document>')
    samples=[("demo.txt","测试段落".encode()),("demo.docx",doc.getvalue()),("bad.pdf",b"broken")]
    for name,raw in samples:
        def upload():
            return call("POST","/admin/documents/upload",files={"file":(name,raw)})["id"]
        id=upload()
        assert upload()==id
        assert len(call("GET","/admin/documents"))==1
        url="/admin/documents/"+id
        parsed=call("POST",url+"/parse")
        if name=="bad.pdf":
            assert parsed["status"]=="解析失败"
        else:
            assert parsed["text"]=="测试段落"
            call("POST",url+"/index",json={"confirmed":True,"text":parsed["text"]})
            assert call("GET",url+"/status")["count"]==1
        call("DELETE",url)
        assert c.get(url+"/status",headers=headers).status_code==404
    assert call("GET","/admin/logs")
    print("documents passed")
    spec=c.get("/openapi.json").json()
    print(sum(len(m) for m in spec["paths"].values()))
    assert sum(len(m) for m in spec["paths"].values())==39
    (server.ROOT/"openapi.json").write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    server.app.state.path="memory://"
    server.app.state.demo=True
    with patch.dict(os.environ,ZST_ADMIN_TOKEN=secrets.token_hex(24),DEEPSEEK_API_KEY="",ZST_LLM="0"):
        with TestClient(server.app) as c:
            exercise(c)
