"""原件管理、匿名工作区与运行统计。"""
import base64
import hashlib
import io
import os
import re
import secrets
import zipfile
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Literal
from uuid import uuid4

import httpx
from defusedxml import ElementTree
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, UploadFile
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PdfReader
from database import encode
import retrieval


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Todo(Payload):
    guide_id: Literal["enrollment"] | None = None
    title: str = Field(min_length=1,max_length=100)
    deadline: date


class Edit(Payload):
    done: bool | None = None
    deadline: date | None = None


class Favorite(Payload):
    guide_id: Literal["enrollment"]
    school: str = Field(default="",max_length=48)


class Feedback(Payload):
    message: str = Field(min_length=1,max_length=800)
    guide_id: Literal["enrollment"] | None = None
    version: int | None = Field(default=None,gt=0)


class Confirm(Payload):
    confirmed: Literal[True]
    text: str = Field(min_length=1,max_length=100000)


def db(request:Request):
    return request.app.state.db


def token_owner(store,token):
    digest=hashlib.sha256(token.encode()).hexdigest()
    if not store.query(op="read",kind="session",id=digest):
        raise HTTPException(401,"请先通过 /profile 创建匿名会话")
    return digest


def user(request:Request,x_session:str=Header(default="")):
    return token_owner(db(request),x_session)


def flatten(row):
    if not row:
        raise HTTPException(404,"记录不存在")
    return {**row["body"],"id":row["id"],"created":row["created"]}


def add(store,kind,body,owner="",id=None,**kwargs):
    return flatten(store.query(op="add",kind=kind,owner=owner,id=id or uuid4().hex,body=body,**kwargs))


def page(store,kind,owner,offset,limit):
    if offset<0 or not 1<=limit<=200:
        raise HTTPException(422,"offset 应非负，limit 为 1–200")
    return [flatten(row) for row in store.query(op="list",kind=kind,owner=owner,offset=offset,limit=limit)]


def remove(store,kind,id,owner="",**kwargs):
    removed=store.query(op="remove",kind=kind,id=id,owner=owner,**kwargs)
    if removed==-1:
        raise HTTPException(409,"仍有可用版本引用该原件，请保留原件")
    if not removed:
        raise HTTPException(404,"记录不存在")
    return {"deleted":True}


def extract(raw,ext):
    if ext==".txt":
        return raw.decode("utf-8-sig")
    if ext==".pdf":
        pdf=PdfReader(io.BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages)>150:
            raise ValueError()
        return "\n".join(p.extract_text() or "" for p in pdf.pages)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        xml=z.getinfo("word/document.xml")
        if xml.file_size>10_000_000:
            raise ValueError()
        root=ElementTree.fromstring(z.read(xml))
        ns="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        return "\n".join("".join(t.text or "" for t in p.iter(ns+"t")) for p in root.iter(ns+"p"))


def document(store,id):
    return flatten(store.query(op="read",kind="document",id=id))


def public_meta(record):
    return {k:v for k,v in record.items() if k!="text"}


def track(store,result,owner,topic):
    status=result["status"]
    add(store,"metrics",{"status":status})
    if result.get("code")=="A" or status in ("待核验","请选择事项"):
        add(store,"missing",{"topic":topic,"status":status,"category":result.get("category")})
    if owner and result.get("sections"):
        add(store,"history",{"topic":topic,"status":status,"version":result["version"],
            "scope":result["scope"],"answer":result.get("answer",result.get("notice")),
            "source":result["sections"][-1]["content"]["title"]},owner)


def demo_todos(today):
    return [dict(id="demo-"+str(days),title=title,deadline=(today+timedelta(days=days)).isoformat(),
                 done=False,guide_id="enrollment" if days==1 else None)
            for days,title in [(1,"在读证明办理"),(2,"确认选课"),(4,"归还图书")]]


def agenda(store,owner,demo,offset=0,limit=50):
    today=datetime.now(timezone(timedelta(hours=8))).date()
    if offset<0 or not 1<=limit<=200:
        raise HTTPException(422,"分页范围无效")
    seeds=demo_todos(today) if demo else []
    if owner:
        result=store.query(op="agenda",owner=owner,seeds=seeds,offset=offset,limit=limit)
        items=[flatten(row) for row in result["items"]]
    else:
        items=seeds[offset:offset+limit]
        result={"pending":len(seeds),"total":len(seeds)}
    for item in items:
        item["urgent"]=not item["done"] and (date.fromisoformat(item["deadline"])-today).days<=2
    return {**result,"items":items}


def install(app,admin,guide):
    ops=APIRouter(prefix="/admin",dependencies=[Depends(admin)])

    @ops.post("/documents/upload")
    def upload(request:Request,file:UploadFile):
        name=Path(file.filename or "").name
        if Path(name).suffix.lower() not in (".pdf",".txt",".docx",".png",".jpg",".jpeg"):
            raise HTTPException(415,"支持 PDF、DOCX、UTF-8 TXT、PNG 和 JPEG")
        raw=file.file.read(5*1024*1024+1)
        if not raw or len(raw)>5*1024*1024:
            raise HTTPException(413,"请上传 1 字节至 5 MB 的文件")
        digest=hashlib.sha256(raw).hexdigest()
        return public_meta(add(db(request),"document",dict(name=name,size=len(raw),status="已上传"),
            id=digest,content=base64.b64encode(raw).decode(),audit="上传原件"))

    @ops.get("/documents")
    def documents(request:Request,offset:int=0,limit:int=20):
        return [public_meta(r) for r in page(db(request),"document","",offset,limit)]

    @ops.get("/documents/{id}/status")
    def status(request:Request,id:str):
        return document(db(request),id)

    @ops.post("/documents/{id}/parse")
    def parse(request:Request,id:str):
        store=db(request)
        record=document(store,id)
        if record["status"] in ("已建索引","待核对"):
            return record
        raw=store.query(op="raw",id=id)
        if not raw:
            raise HTTPException(404,"文件不存在")
        try:
            pages,scans=retrieval.pages(base64.b64decode(raw),Path(record["name"]).suffix.lower(),extract)
            text="\f".join(pages).strip()
            if not text or len(text)>100000 or "\0" in text:
                raise ValueError()
            body={"status":"待核对","text":text,"ocr_pages":scans,"pages":len(pages)}
        except Exception:
            body={"status":"解析失败","error":"请检查格式、加密或扫描件，或提供十万字以内的 UTF-8 文本。"}
        return flatten(store.query(op="patch",kind="document",id=id,body=body,audit="解析原件"))

    @ops.post("/documents/{id}/index")
    def index(request:Request,id:str,data:Confirm):
        store=db(request)
        record=document(store,id)
        if record["status"] not in ("待核对","已建索引"):
            raise HTTPException(409,"请先解析并核对原文")
        text=data.text
        if "\0" in text:
            raise HTTPException(422,"请移除空字符")
        if text.count("\f")!=record.get("pages",1)-1:
            raise HTTPException(422,"核对时请保留分页符")
        saved=retrieval.build(store,id,text)
        if saved and saved.get("conflict"):
            raise HTTPException(409,"已建索引的原件不可改写，请上传新版")
        return public_meta(flatten(saved))

    @ops.get("/documents/{id}/search")
    def lookup(request:Request,id:str,q:str):
        store=db(request)
        record=document(store,id)
        if record.get("encoder")!=retrieval.model_id:
            raise HTTPException(409,"请使用当前模型重新建立索引")
        if not q.strip() or len(q)>500:
            raise HTTPException(422,"请输入 1 至 500 字的问题")
        return retrieval.search(store,id,q)

    @ops.delete("/documents/{id}")
    def delete_document(request:Request,id:str):
        return remove(db(request),"document",id,audit="删除原件及候选索引")

    @app.get("/profile")
    def profile(request:Request,response:Response,x_session:str=Header(default="")):
        response.headers["Cache-Control"]="no-store"
        store=db(request)
        if x_session:
            owner=token_owner(store,x_session)
            return {"name":"匿名同学","id":owner[:12]}
        token=secrets.token_urlsafe(32)
        owner=hashlib.sha256(token.encode()).hexdigest()
        add(store,"session",{},id=owner)
        return {"name":"匿名同学","id":owner[:12],"session":token}

    @app.post("/todos")
    def create(request:Request,data:Todo,owner:str=Depends(user)):
        return add(db(request),"todo",{**data.model_dump(mode="json"),"done":False},owner)

    @app.get("/todos")
    def todos(request:Request,owner:str=Depends(user),offset:int=0,limit:int=50):
        return agenda(db(request),owner,app.state.demo,offset,limit)["items"]

    @app.patch("/todos/{id}")
    def update(request:Request,id:str,data:Edit,owner:str=Depends(user)):
        change=data.model_dump(mode="json",exclude_none=True)
        if not change:
            raise HTTPException(422,"请指定完成状态或截止日期")
        return flatten(db(request).query(op="patch",kind="todo",id=id,owner=owner,body=change))

    @app.post("/favorites")
    def favorite(request:Request,data:Favorite,owner:str=Depends(user)):
        info=guide(data.school)
        if info["status"]!="有效":
            raise HTTPException(409,"请先确认有效指南")
        key=hashlib.sha256((data.guide_id+":"+info["scope"]).encode()).hexdigest()
        return add(db(request),"favorite",dict(guide_id=data.guide_id,scope=info["scope"],
            version=info["version"],title=info["item"]),owner,key)

    @app.delete("/favorites/{id}")
    def unfavorite(request:Request,id:str,owner:str=Depends(user)):
        return remove(db(request),"favorite",id,owner)

    @app.delete("/history")
    def clear(request:Request,owner:str=Depends(user)):
        return {"deleted":db(request).query(op="clear",kind="history",owner=owner)}

    def listing(kind):
        def personal(request:Request,owner:str=Depends(user),offset:int=0,limit:int=50):
            return page(db(request),kind,owner,offset,limit)
        return personal

    for path,kind in [("/favorites","favorite"),("/history","history")]:
        app.add_api_route(path,listing(kind),methods=["GET"],name="list_"+kind)

    @app.post("/feedback")
    def feedback(request:Request,data:Feedback):
        body=data.model_dump()
        body["message"]=re.sub(r"\S+@\S+|\d{6,}","[已隐藏]",data.message)
        return {"id":add(db(request),"feedback",body)["id"]}

    @ops.get("/feedback")
    def feedback_list(request:Request,offset:int=0,limit:int=50):
        return page(db(request),"feedback","",offset,limit)

    @ops.get("/unanswered")
    def missing(request:Request,offset:int=0,limit:int=50):
        return page(db(request),"missing","",offset,limit)

    @ops.get("/statistics")
    def statistics(request:Request,start:date=date.min,end:date=date.max):
        if start>end:
            raise HTTPException(422,"日期范围无效")
        rows=db(request).query(op="stats",start=str(start),end=str(end))
        counts={r["status"]:r["total"] for r in rows}
        total=sum(counts.values())
        return dict(total=total,counts=counts,answer_rate=counts.get("有效",0)/(total or 1),
                    refusal_rate=counts.get("拒答",0)/(total or 1))

    @ops.get("/logs")
    def logs(request:Request):
        return db(request).query(op="logs")

    @ops.get("/model/status")
    def probe():
        key=os.getenv("DEEPSEEK_API_KEY")
        model=os.getenv("DEEPSEEK_MODEL") or "deepseek-flash"
        if not key:
            return {"status":"未配置密钥"}
        try:
            url=os.getenv("DEEPSEEK_BASE_URL","https://api.deepseek.com").rstrip("/")+"/models"
            r=httpx.get(url,headers={"Authorization":"Bearer "+key},timeout=5)
            r.raise_for_status()
            names=[m["id"] for m in r.json()["data"]]
            return dict(status="已连接",model=model,available=model in names,latency_ms=round(r.elapsed.total_seconds()*1000))
        except (httpx.HTTPError,ValueError,KeyError,TypeError):
            return {"status":"模型目录连接失败"}

    app.include_router(ops)
