"""隔离端到端测试，所有资料为虚构样本。"""
import io
from copy import deepcopy
import os
import secrets
from unittest.mock import patch
import server
import retrieval
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont


def exercise(c):
    def call(path,**body):
        response=c.post(path,json=body)
        assert response.status_code==200,(path,response.text)
        return response.json()

    def upload(name,raw):
        r=c.post("/admin/documents/upload",files={"file":(name,raw)})
        url="/admin/documents/"+r.json()["id"]
        parsed=call(url+"/parse")
        assert parsed["status"]=="待核对",parsed
        return url,parsed

    if os.name=="nt" or os.getenv("ZST_TEST_FONT"):
        image=Image.new("RGB",(1200,300),"white")
        font=ImageFont.truetype(os.getenv("ZST_TEST_FONT","C:/Windows/Fonts/msyh.ttc"),54)
        ImageDraw.Draw(image).text((40,90),"在读证明办理地点：教务处",font=font,fill="black")
        buf=io.BytesIO()
        image.save(buf,"PDF")
        _,parsed=upload("scan.pdf",buf.getvalue())
        print("OCR",parsed["text"],flush=True)
        assert "在读证明" in parsed["text"] and parsed["ocr_pages"]==[1]
    g=c.get("/admin/guide").json()["body"]
    names=[m["name"] for m in g["materials"].values()]
    material_sentence="学生需提供"+"、".join(reversed(names))+"。"
    assert not server.matches_materials(server.Guide(**g),"、".join(names[:-1]))
    for number,room in enumerate(["示例楼一层","示例楼二层"],1):
        sentence="在读证明办理地点为"+room+"。"
        text="教务处在读证明办理指南\n"+sentence+"\n"+material_sentence
        url,parsed=upload("guide.txt",text.encode())
        indexed=call(url+"/index",text=parsed["text"],confirmed=True)
        print(indexed,flush=True)
        assert indexed["encoded"]==(3 if number==1 else 1)
        assert call(url+"/index",text=text,confirmed=True)["reused"]==3
        hits=c.get(url+"/search",params={"q":"在校证明办理地点"}).json()
        print("rank",hits[0],flush=True)
        assert hits[0]["passage"]==sentence and hits[0]["keyword_rank"] and hits[0]["vector_rank"]
        if retrieval.semantic:
            semantic=c.get(url+"/search",params={"q":"去哪里办手续"}).json()[0]
            assert semantic["keyword_rank"] is None and semantic["passage"]==sentence
            print("semantic-only",semantic["passage"])
        g["source"].update(document_id=indexed["id"],quote=sentence,evidence={"地点":sentence,"材料":material_sentence})
        g["location"]=room
        wrong=deepcopy(g)
        wrong["location"]="虚构窗口"
        assert c.post("/admin/publish",json=dict(base=number,guide=wrong,confirmed=True)).status_code==422
        wrong["source"]["evidence"]["地点"]="虚构窗口"
        assert c.post("/admin/publish",json=dict(base=number,guide=wrong,confirmed=True)).status_code==409
        assert call("/ask",text="在读证明去哪办")["answer"]!=room
        call("/admin/publish",base=number,guide=g,confirmed=True)
        answer=call("/ask",text="在读证明去哪办")
        assert answer["answer"]==room and answer["citation"]["quote"]==sentence,answer
        assert call("/ask",text="在读证明要带什么材料")["citation"]["chunk"]==2
        assert call("/ask",text="在读证明几点去")["status"]=="待核验"
        assert c.delete(url).status_code==409
    call("/admin/rollback/2",base=3,confirmed=True)
    assert call("/ask",text="在读证明去哪办")["answer"]=="示例楼一层"
    call("/admin/withdraw",base=4,confirmed=True)
    assert "answer" not in call("/ask",text="在读证明去哪办")
    print("RAG publish, incremental reuse, rollback and withdrawal passed",retrieval.model_id)


if __name__=="__main__":
    server.app.state.path="memory://"
    server.app.state.demo=True
    with patch.dict(os.environ,ZST_ADMIN_TOKEN=secrets.token_hex(24),ZST_LLM="0"):
        with TestClient(server.app) as client:
            client.headers["Authorization"]="Bearer "+os.environ["ZST_ADMIN_TOKEN"]
            exercise(client)
