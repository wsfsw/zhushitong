"""珠事通 P0。一个进程独占一个本地 PGlite 数据目录。"""
import calendar
import hashlib
import json
import math
import os
import re
import secrets
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone

from database import ROOT, Store, encode
import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints
from typing import Annotated
import review
import school_profile
import features
import retrieval

ITEM = "在读证明办理"
GUIDE_ID = "enrollment"
QUICK = ["在读证明怎么开","要带照片吗","多久能拿到","图书馆周六开门吗"]
COMMON = "通用"
UNKNOWN = "待核验"
CATEGORIES = ["教务", "学工", "后勤", "图书馆", "财务与一卡通"]
SUGGEST = ["在读证明", "开证明", "在校证明", "学籍证明"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Scope = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=48)]
CN = timezone(timedelta(hours=8))


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Source(Input):
    document_id: str | None = Field(default=None,pattern="^[0-9a-f]{64}$")
    evidence: dict[Text,Text] = Field(default_factory=dict,max_length=54)
    title: Text
    clause: Text
    published: date
    url: HttpUrl
    quote: Text


class Material(Input):
    name: Text
    quantity: Text = UNKNOWN
    form: Text = UNKNOWN
    obtain: Text = UNKNOWN
    required: bool | None = None


class Guide(Input):
    demo: bool
    department: Text
    aliases: list[Text] = Field(min_length=5, max_length=10)
    keywords: list[Text] = Field(min_length=1, max_length=30)
    materials: dict[Text, Material] = Field(min_length=1, max_length=40)
    location: Text = UNKNOWN
    hours: Text = UNKNOWN
    steps: list[Text] = Field(min_length=1, max_length=30)
    answers: dict[Text, Text] = Field(default_factory=dict, max_length=50)
    source: Source
    updated: date
    effective: date | None = None
    expires: date | None = None
    deadline: date | None = None
    contact: Text
    conflict: bool = False


class Revision(Input):
    scope: Scope = COMMON
    base: int = Field(ge=0)
    confirmed: bool = False


class Draft(Revision):
    guide: Guide


def now():
    return datetime.now(CN)


def period(g):
    updated = max(g.updated, g.source.published)
    end = g.expires or updated.replace(year=updated.year+1, day=min(
        updated.day, calendar.monthrange(updated.year+1, updated.month)[1]))
    return updated, max(g.source.published, g.effective or g.source.published), min(end, g.deadline or date.max)


def facts(g):
    return {"材料": "、".join(m.name for m in g.materials.values()),
            "地点": g.location, "时间": g.hours, "流程": " → ".join(g.steps), **g.answers}


def matches_materials(guide, quote):
    # Match one contiguous list. Never combine isolated mentions across sentences.
    names = sorted(m.name for m in guide.materials.values())
    if not names:
        return False
    alternatives = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    entries = re.findall(alternatives, quote)
    for start in range(len(entries) - len(names) + 1):
        window = entries[start:start + len(names)]
        if sorted(window) == names and "、".join(window) in quote:
            return True
    return False


def grams(text):
    return sorted({text[i:i+2] for i in range(len(text)-1)})


def publish(db, scope, base, guide):
    body = guide.model_dump(mode="json") if guide else {}
    digest = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
    index = []
    if guide:
        if guide.source.document_id:
            source=guide.source
            record=features.document(db,source.document_id)
            if record.get("encoder")!=retrieval.model_id:
                raise HTTPException(409,"请先用当前模型构建原件索引")
            if not source.evidence or source.evidence.keys()-facts(guide).keys():
                raise HTTPException(422,"请按指南字段填写 source.evidence 原文摘录")
            for field,quote in source.evidence.items():
                if field == "材料":
                    if not matches_materials(guide, quote):
                        raise HTTPException(422, "材料清单与原文摘录不一致")
                elif facts(guide)[field] not in quote:
                    raise HTTPException(422,field+"的字段值须在对应摘录中逐字出现")
        updated, start, end = period(guide)
        if (guide.conflict or updated > now().date() or not start <= now().date() <= end
                or {"材料","时间","地点","流程"} & guide.answers.keys()
                or UNKNOWN in (guide.source.title, guide.source.clause, guide.source.quote, guide.department, guide.contact)
                or guide.source.url.username or guide.source.url.password
                or (not guide.demo and (guide.source.url.host in {"example.org","example.com","example.net"}
                    or "虚构演示" in guide.source.title or "模拟教务处" in guide.department))):
            raise HTTPException(422, "请核验生效日期、来源、字段及冲突")
        for key, value in facts(guide).items():
            index.append(dict(field=key, words=grams(key+value), vector=encode(key+value)))
    row = db.query(action="publish", audit="发布指南" if guide else "撤销指南", scope=scope, base=base, body=body,
                   hash=digest, index=index, revoke=not guide)
    if row.get("conflict"):
        raise HTTPException(409, "基准版本变化或此版本已撤销")
    return row


def original_demo(row):
    # Compare all seeded values except the two dates previously assigned at startup.
    if not row or row.get("revoked") or row["revision"] != 1 or not row.get("body"):
        return False
    body = Guide(**row["body"]).model_dump(mode="json")
    body.pop("updated")
    body["source"].pop("published")
    return hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest() == "4cb023b55b046c07aad4117a0fb2c7c0fa8ecdac0671cb2a92d15a8daf8f63e2"


@asynccontextmanager
async def lifespan(api):
    db = Store(api.state.path)
    try:
        api.state.db = db
        existing = db.query(action="scopes")
        for scope in existing:
            for entry in db.query(action="history",scope=scope):
                previous = db.query(action="get",scope=scope,revision=entry["revision"])
                if previous["body"] and previous["body"]["demo"] != api.state.demo:
                    raise RuntimeError("数据库模式不符，请使用独立目录")
                if previous["body"]:
                    break
        if api.state.demo and (not existing or (
                set(existing)=={COMMON} and original_demo(get(COMMON)))):

            sample = Guide.model_validate_json((ROOT/"example.json").read_text("utf-8-sig"))
            sample.updated = now().date()
            publish(db, COMMON, 1 if existing else 0, sample)
        yield
    finally:
        db.close()


app = FastAPI(title="珠事通 · 在读证明", lifespan=lifespan)
origins=os.getenv("ZST_ORIGINS","http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173")
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in origins.split(",") if x.strip() and x.strip()!="*"],
                   allow_methods=["GET","POST","PATCH","DELETE"],allow_headers=["X-Session","Content-Type","Authorization"])


@app.get("/client.mjs",include_in_schema=False)
def client_module():
    return FileResponse(ROOT/"client.mjs",media_type="text/javascript")
app.state.demo = os.getenv("ZST_DEMO", "1") == "1"
app.state.path = os.getenv("ZST_DB") or ("demo-db" if app.state.demo else "campus-db")


@app.exception_handler(Exception)
async def failure(request: Request, exc: Exception):
    return JSONResponse({"detail":"服务暂不可用，请稍后再试。"}, status_code=503)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


def enabled():
    return os.getenv("ZST_LLM","1") == "1" and bool(os.getenv("DEEPSEEK_API_KEY"))


@app.get("/health")
def health():
    return dict(scopes=len(app.state.db.query(action="scopes")), demo=app.state.demo,encoder=retrieval.model_id,
                model_enabled=enabled(), thresholds=[review.MIN_SCORE,review.ANSWER_SCORE])


def admin(auth: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False))):
    key = os.getenv("ZST_ADMIN_TOKEN", "")
    if len(key)<24 or not auth or not secrets.compare_digest(key.encode(), auth.credentials.encode()):
        raise HTTPException(401, "需要维护令牌")


def get(scope, version=None):
    return app.state.db.query(action="get",scope=scope,revision=version)


@app.get("/admin/history", dependencies=[Depends(admin)])
def history(scope: Scope = COMMON):
    return app.state.db.query(action="history",scope=scope)


@app.get("/admin/guide", dependencies=[Depends(admin)])
def original(scope: Scope = COMMON, version: int | None = None):
    return get(scope,version)


@app.post("/admin/preview", dependencies=[Depends(admin)])
def preview(d: Draft):
    row = get(d.scope)
    if (row["revision"] if row else 0) != d.base:
        raise HTTPException(409, "请刷新版本")
    old = row["body"] if row else {}
    new = d.guide.model_dump(mode="json")
    return {k:{"before":old.get(k),"after":v} for k,v in new.items() if old.get(k)!=v}


@app.post("/admin/publish", dependencies=[Depends(admin)])
def save(d: Draft):
    if not d.confirmed or d.guide.demo != app.state.demo:
        raise HTTPException(422,"请人工核对资料，并检查演示模式")
    return publish(app.state.db,d.scope,d.base,d.guide)


@app.post("/admin/withdraw", dependencies=[Depends(admin)])
def withdraw(d: Revision):
    if not d.confirmed or not d.base:
        raise HTTPException(422,"需确认撤销范围内当前及历史版本")
    return publish(app.state.db,d.scope,d.base,None)


@app.post("/admin/rollback/{version}", dependencies=[Depends(admin)])
def rollback(version:int,d: Revision):
    row = get(d.scope,version)
    if not d.confirmed or version<1 or not row or row["revoked"]:
        raise HTTPException(409,"该版本无法恢复")
    return publish(app.state.db,d.scope,d.base,Guide(**row["body"]))


def select(school):
    scopes = app.state.db.query(action="scopes")
    if not school and any(s != COMMON for s in scopes):
        return None, {"status":"请选择学院","options": scopes}
    row = get(school if school in scopes else COMMON)
    if not row or row["revoked"]:
        return None, {"status":UNKNOWN,"notice":"暂无有效来源，请联系教务窗口。"}
    return row, None


def card(row):
    g = Guide(**row["body"])
    updated,start,end = period(g)
    status = "有效"
    if g.conflict or now().date()<start or UNKNOWN in (g.location,g.hours):
        status = UNKNOWN
    elif now().date()>end:
        status = "已过期"
    notice = "演示指引。教务处官网可核对咨询电话，具体材料和受理方式请致电确认。" if g.demo else ""
    if status != "有效":
        notice += f"先确认再前往。{g.contact}。以下为以往流程。"
    return dict(item=ITEM,id=GUIDE_ID,source_id=GUIDE_ID,department=g.department,scope=row["scope"],version=row["revision"],
                demo=g.demo,updated=updated,expires=end,status=status,notice=notice,contact=g.contact,duration=g.answers.get("时长",UNKNOWN),
                sections=[
                    {"title":"材料清单","content":{k:{**m.model_dump(),"required":m.required if m.required is not None else UNKNOWN} for k,m in g.materials.items()}},
                    {"title":"办理地点与时间","content":[g.location,g.hours]},
                    {"title":"办理流程","content":g.steps},
                    {"title":"信息来源","content":g.source.model_dump(mode="json"),"updated":updated,
                     "contact":g.contact,"statement":"内容整理自公开指南，最终以窗口答复为准"}])


@app.get("/guide")
def guide(school:str=""):
    row, error = select(school)
    return error or card(row)


@app.get("/guides/{guide_id}")
def guide_by_id(guide_id:str,school:str=""):
    if guide_id!=GUIDE_ID:
        raise HTTPException(404,"事项不存在")
    return guide(school)


@app.get("/sources/{source_id}")
def source_detail(source_id:str,school:str="",version:int|None=None,scope:str|None=None):
    info=guide_by_id(source_id,school)
    if "sections" not in info:
        return info
    if (version is not None and version!=info["version"]) or (scope and scope!=info["scope"]):
        raise HTTPException(409,"来源已变化，请刷新事项")
    return {**info["sections"][3],**{k:info[k] for k in ("source_id","status","version","scope","demo","notice")}}


@app.get("/services/hot")
def hot(school:str=""):
    info=guide(school)
    if info.get("status")!="有效":
        return {"items":[],"selection":info.get("options",[])}
    return {"items":[dict(id=GUIDE_ID,name=ITEM,department=info["department"],
                          duration=info["duration"],
                          demo=info["demo"])]}


@app.get("/services")
def services(school:str=""):
    descriptions=["证明办理与学籍事务","奖助学金与请假","宿舍与报修","图书借阅与续借","缴费与校园卡"]
    categories=[dict(name=c,description=desc,enabled=i==0,guide_id=GUIDE_ID if i==0 else None)
                for i,(c,desc) in enumerate(zip(CATEGORIES,descriptions))]
    return dict(categories=categories,hot=hot(school)["items"])


def campus_events():
    if not app.state.demo:
        return []
    # Fixed demonstration dates, never rescheduled when a student refreshes.
    events = [
        ("marathon","校园马拉松","2026-12-16","09:00","田径场","体育部"),
        ("ai-lecture","AI 前沿讲座：大模型与教育","2026-12-16","14:30","教学楼 B301","计算机学院"),
        ("club-fair","社团招新集市","2026-12-17","全天","学生活动中心","校团委"),
        ("career","生涯讲座","2026-12-18","15:00","教学楼","就业指导中心"),
        ("volunteer","志愿者培训","2026-12-19","16:00","学生活动中心","校团委"),
    ]
    return [dict(id=id,title=title,date=day,time=time,place=place,department=dept,demo=True)
            for id,title,day,time,place,dept in events]


def announcements():
    if not app.state.demo:
        return []
    entries=[
        ("proof","在读证明办理提示","教务","请在教务分类中打开在读证明办理指南，出发前核对材料及窗口时间。"),
        ("venue","活动场地调整","活动","社团招新集市场地调整至学生活动中心，请在日程中查看活动时间。"),
        ("library","图书馆开放安排","图书馆","请在到馆前查阅图书馆发布的开放时间公告。"),
        ("courses","选课时间提醒","教务","请登录教务系统查看个人选课批次与时间。")]
    return [dict(id=code,title=title,category=category,body=body,department="模拟校务中心",
                 date=date(2026,12,15),demo=True,attachments=[],url=None,guide_id=GUIDE_ID if code=="proof" else None)
            for code,title,category,body in entries]


@app.get("/notices")
def notice_list():
    return [{k:v for k,v in n.items() if k!="body"} for n in announcements()]


@app.get("/notices/{notice_id}")
def notice_detail(notice_id:str):
    for notice in announcements():
        if notice["id"]==notice_id:
            return notice
    raise HTTPException(404,"通知不存在")


@app.get("/home")
def home(x_session:str=Header(default="")):
    t = now()
    greeting = next(label for h,label in [(23,"夜深了"),(18,"晚上好"),(13,"下午好"),(11,"中午好"),(5,"早上好"),(0,"夜深了")] if t.hour>=h)
    owner=features.token_owner(app.state.db,x_session) if x_session else None
    agenda=features.agenda(app.state.db,owner,app.state.demo)
    todos=agenda["items"]
    activities, notices = campus_events(), notice_list()
    return dict(demo=app.state.demo,greeting=greeting+("，陈同学" if app.state.demo else "，同学"),
                weather="多云 22°" if app.state.demo else None,activities=activities,todos=todos,notices=notices,
                pending_count=agenda["pending"],todo_count=agenda["total"],activity_count=len(activities),
                categories=[dict(name=c,enabled=c=="教务") for c in CATEGORIES],
                quick=QUICK,quick_actions=[dict(text=t,guide_id=GUIDE_ID if i<3 else None) for i,t in enumerate(QUICK)])


@app.get("/search")
def search(q:str="",school:str=""):
    row,error = select(school)
    q=q.strip()
    groups = []
    if row and q:
        body = row["body"]
        terms = [ITEM, *body["aliases"], *body["keywords"], body["department"], body["location"]]
        if any(q in term or (len(term) >= 3 and term in q) for term in terms):
            hit = dict(guide_id=GUIDE_ID,scope=row["scope"],version=row["revision"])
            for label,code,title,meta in [
                ("事项",GUIDE_ID,ITEM,body["department"]),
                ("组织","department",body["department"],body["contact"]),
                ("地点","location",body["location"],body["hours"]),
            ]:
                groups.append(dict(name=label,total=1,items=[title],
                                   results=[dict(**hit,id=code,title=title,meta=meta)]))
    events = [dict(id=e["id"],title=e["title"],meta=e["date"]+" · "+e["place"],activity=True)
              for e in campus_events() if q and any(q.casefold() in e[k].casefold()
                                                    for k in ("title","department","place"))]
    if events:
        groups.append(dict(name="活动",total=len(events),items=[e["title"] for e in events],results=events))
    return dict(groups=groups,suggest=[] if groups else SUGGEST,ask=not groups,selection=error)


class Checklist(Input):
    school: str = ""
    scope: Scope = COMMON
    version: int = Field(gt=0)
    done: list[Text] = Field(default_factory=list,max_length=40)


@app.post("/changes")
def changes(q:Checklist):
    row,error = select(q.school)
    if error:
        return error
    latest = card(row)
    old = get(q.scope,q.version)
    if row["scope"]!=q.scope or not old or old["revoked"] or latest["status"]!="有效":
        return dict(status="请重新核验",guide=latest)
    before,after = old["body"],row["body"]
    states = {}
    for key,m in after["materials"].items():
        if key not in q.done or key not in before["materials"]:
            states[key] = "待准备" if m["required"] else "可选" if m["required"] is False else UNKNOWN
        elif before["materials"][key]!=m:
            states[key] = "需要确认"
        else:
            states[key] = "已准备"
    return dict(guide=latest,materials=states,removed=sorted(before["materials"].keys()-after["materials"].keys()),
                changed={k:[before[k],after[k]] for k in ("location","hours","steps") if before[k]!=after[k]})


class Turn(Input):
    scope: Scope
    version: int = Field(gt=0)
    item: str = ITEM


class Exchange(Input):
    question: str = Field(min_length=1,max_length=4000)
    response: str = Field(min_length=1,max_length=12000)


class Ask(Input):
    conversation: list[Exchange] = Field(default_factory=list,max_length=30)
    guide_id: str | None = None
    text: str = Field(min_length=1,max_length=4000)
    school: str = Field(default="",max_length=48)
    history: list[Turn] = Field(default_factory=list,max_length=30)
    material: str = Field(default="",max_length=80)


REFUSALS = {
    "A":"这个问题在现有公开指南里没有找到明确规定。为避免误导，我暂时无法确认。您可以查看在读证明办理指南，或直接联系教务窗口。",
    "B":"这涉及个人成绩或学籍信息，不在本助手的处理范围内，也无法查询办理进度。请到教务系统或窗口办理，这里只提供公开流程说明。",
    "C":"这不是校内办事问题，我帮不上，建议使用通用搜索。"
}


def refuse(q,kind,category=None):
    department=category or ("教务" if kind=="B" else "校内咨询")
    contact=f"请联系{department}窗口，电话、地点和办公时间待核验。"
    if category=="教务" or kind=="B":
        row,_=select(q.school)
        if row and card(row)["status"]=="有效":
            contact=row["body"]["contact"]
    return dict(status="拒答",code=kind,message=REFUSALS[kind],category=category,
                contact=contact,history=q.history,demo=app.state.demo)


def intent(text):
    for key,pattern in [("照片","照片|相片|证件照"),("电子证件","电子学生证|电子版|电子证件"),
                        ("费用","收费|费用|多少钱"),("代办","代办|代领"),("时长","多久|多长时间|几天|几分钟"),
                        ("地点","地点|在哪|去哪|哪里|几楼|窗口"),("时间","时间|几点|周末|工作日"),
                        ("材料","材料|带什么|需要什么|准备什么|学生证"),("流程","步骤|流程|怎么办|怎么开")]:
        if re.search(pattern,text):
            return key
    return None


def similarity(text):
    left, right = encode(text), encode("在读证明")
    denominator = math.hypot(*left) * math.hypot(*right)
    return sum(a*b for a,b in zip(left,right))/denominator if denominator else 0


@app.post("/ask")
def ask(q:Ask,request:Request):
    token=request.headers.get("X-Session")
    owner=features.token_owner(app.state.db,token) if token else None
    result=answer(q)
    if result["status"] == "暂不可用":
        topic = COURSE_TOPIC.search(q.text)
        if topic:
            result["course_hint"] = topic[0]
    # Keep quoted facts and the audited answer intact for API consumers.
    message = result.get("answer") or result.get("message") or result.get("notice")
    if not message and result["status"]=="请选择事项":
        message = "请问您想了解的是在读证明办理吗？"
    if message:
        result["reply"] = message if message.startswith(("您好","请问您","抱歉","不客气")) else "您好，" + message
    features.track(app.state.db,result,owner,intent(q.text) or "其他")
    return result


CONTACTS = json.loads((ROOT / "college_contacts.json").read_text(encoding="utf8"))
CAMPUS = re.compile(
    r"珠科|珠海科技|本校|学校|我校|学院|本院|我院|我们院|辅导员|教务|学工办|校园|校内|校区|校历|"
    r"在读证|在校证|学籍|请假|图书馆|缓考|奖学金|报修|学费|宿舍|转专业|选课|借书|奖助|一卡通|"
    r"交换生|补考|重修|保研|毕业审核|学分|四六级|考勤|评优|办事|学生证|开证明|办证明|食堂|校车|"
    r"校方|校门|校医|校规|迎新|新生报到|教室|饭堂|学工|办事大厅|教学办|成绩单|校外住宿|校运会|zcst|zhuhai college|campus|university", re.I)
PRIVATE = re.compile(r"成绩(?!单)|查.{0,6}成绩|我的成绩|学号|身份证(?!明)|我的.{0,6}进度|我的学籍(?!证明)|查学籍|手机号|[0-9]{6}|邮箱|@|绩点|审核通过了吗|到哪一步|密码|sk-", re.I)


def consultation(q, college, row, result=None):
    result = result or dict(status="待咨询", sections=[], code="A")
    if not college:
        message = "请问您是哪个学院的？请回复学院全称，我可以为您提供咨询电话。"
        result["needs_college"] = True
    else:
        field = college + "咨询电话"
        info = CONTACTS[college]
        if row and field in row["body"]["answers"]:
            guide = Guide(**row["body"])
            if card(row)["status"] != "有效" or (guide.source.document_id and field not in guide.source.evidence):
                info = "当前指南中的联系方式待核验，请向辅导员确认。"
            else:
                info = guide.answers[field]
        if info == CONTACTS[college] and "（" in info and "学工办" in info:
            info += "括号内为教学办地点。"
        if STUDENT_OFFICE.search(q.text) and not STUDENT_OFFICE.search(info) and "教学办" in info:
            info = "暂未收录学工办电话。您可以先向教学办询问学工办的联系方式。" + info
        message = college + "：" + info
        result["college"] = college
    prefix = result.get("answer") or result.get("notice") or ""
    if not prefix and not (college and (re.search(r"电话|联系|咨询|办公室|学工办|教学办",q.text) or re.fullmatch(r"(?:我是)?"+college+r"(?:的学生|的)?",q.text.strip(" 。！？")))):
        prefix = "现有指南没有明确说明这项规定。"
    result.update(answer=prefix+message,contact=message)
    result.setdefault("sections", [])
    result.setdefault("history", [])
    return result


# Strong local signals prevent a model routing mistake from overriding school facts.
LOCAL = re.compile(r"珠海科技学院|珠科|zcst|吉珠|我校|本校|咱校|我们学校|在读证明|在校生?证明|开证明|学籍证明",re.I)
SENSITIVE = re.compile(r"sk-[a-z0-9]{12}|[\w.+-]+@[\w.-]+\.|(?<!\d)1[3-9]\d{9}|\d{17}[\dx]|(?:学号|身份证号?|密码|手机号)\s*[:：是为]?\s*[a-z0-9]{4,}",re.I)
PERSONAL = re.compile(r"查.{0,6}(成绩(?!单)|绩点|学籍|学号)|我的.{0,6}(成绩(?!单)|绩点|进度|学籍(?!证明)|学号)|审核通过了吗|到哪一步")


# Routing depends on the user's question. Model output may not declare itself trusted.
OFFICIAL = re.compile(
    r"教务处|教务科|教学办|学工办|辅导员|缓考|补考|转专业|选课|休学|退学|学籍|成绩单|学生证|"
    r"校训|校址|学校代码|院校代码|学校标识码|招生代码|国标代码|报考代码|高考志愿|填报志愿|"
    r"二级学院|校历|校车|奖学金|校园卡|学校.{0,12}(电话|公办|民办|地址|规定|手续)|"
    r"学院.{0,10}(电话|联系|课程|选修|地址|手续|规定)|0756[- ]?\d{7}|zcst\.edu\.cn", re.I)
STUDY = re.compile(r"学习计划|学习路线|怎么学|想学|如何学|从哪.{0,4}开始|入门|学习建议|自学|学习方法")
UNREACHABLE = re.compile(r"打不通|联系不上|无人接听|没人接|没接通|未接通|不接电话")
DRAFT_MESSAGE = re.compile(r"组织.{0,8}(语言|说|话)|怎么(跟|和|向).{0,8}(说|问|沟通)|帮我写.{0,8}(消息|短信|咨询|邮件)|话术")


STUDENT_OFFICE = re.compile(r"学工办|学生工作办公室|学生工作办")
OWN_COLLEGE = re.compile(r"(?:我们|咱们|咱|我所在的?|本人所在的?|本|我|转出|原)(?:学院|院(?!校))")
TARGET_COLLEGE = re.compile(r"(?:转入|目标|接收|想转去的)学院")
TRANSFER_TO = re.compile(r"(?:转到|转入|转去|转至|转专业到|转专业去)(" +
                         "|".join(map(re.escape, CONTACTS)) + ")")
COURSE_TOPIC = re.compile(r"Python|JavaScript|Java|C\+\+|人工智能|机器学习|数据结构|高等数学|线性代数|数据库|程序设计",re.I)


def course_question(q,text,college):
    # Use the student's words for the subject, never a model-suggested course.
    topic = None
    for line in [text, *(turn.question for turn in reversed(q.conversation[-6:]))]:
        if SENSITIVE.search(line) or PERSONAL.search(line):
            continue
        named = re.search(r"《([^《》]{1,30})》",line)
        match = COURSE_TOPIC.search(line)
        if named or match:
            topic = named[1] if named else match[0]
            break
        if line != text and (OFFICIAL.search(line) or "学院" in line):
            break
    if not topic:
        return school_profile.clarify("请问您想了解哪门课？请告诉我课程名称和所在学院。")
    row,_ = select(college or "")
    return consultation(q,college,row,dict(status="待咨询",history=q.history,
        answer=f"现有资料无法确认是否开设{topic}相关课程，建议向学院教学办核实。"))


def recent_college(q):
    if q.school in CONTACTS:
        return q.school
    for turn in reversed(q.conversation):
        target = TRANSFER_TO.search(re.sub(r"\s+", "", turn.question))
        if target:
            return target[1]
        name=next((n for n in CONTACTS if n in turn.question),None)
        if name:
            return name
    return None


def referenced_college(q,text,current,own):
    if current:
        return current
    if TARGET_COLLEGE.search(text):
        for turn in reversed(q.conversation):
            match = TRANSFER_TO.search(re.sub(r"\s+", "", turn.question))
            if match:
                return match[1]
        return None
    if OWN_COLLEGE.search(text):
        return own
    return recent_college(q)


def student_college(q):
    for turn in reversed(q.conversation):
        line = re.sub(r"\s+", "", turn.question)
        for name in CONTACTS:
            if re.search(r"(?:我是|我在|就读于?)"+name, line) or line.strip("。！？")==name:
                return name
    return q.school if q.school in CONTACTS else None


def followup_reply(q,text):
    recent=[t.question for t in q.conversation[-6:]]
    subject=next((s for line in [text,*reversed(recent)] for s in
                  ("缓考","转专业","在读证明","选课","奖学金") if s in line),None)
    current=next((n for n in CONTACTS if n in text),None)
    own=student_college(q)
    college=referenced_college(q,text,current,own)
    target = TRANSFER_TO.search(text)
    if target and re.search("咨询|联系|找谁|问谁|电话|教学办|学工办",text) and not DRAFT_MESSAGE.search(text):
        destination = target[1]
        row,_ = select(destination)
        return consultation(q,destination,row,dict(status="待咨询",history=q.history,
            answer="关于转入"+destination+"的要求，您可以先咨询该学院教学办。"))
    if ((re.search("学校|珠科|学院|本校|我校|校内",text) or OWN_COLLEGE.search(text))
            and re.search("有|开设|开不开|开了|开这",text)
            and (re.search("这门课|那门课|这类课|相关的?课程",text)
                 or ("《" in text and "》" in text)
                 or (COURSE_TOPIC.search(text) and re.search("课|开设",text)))):
        return course_question(q,text,college if TARGET_COLLEGE.search(text) else current or own)
    if re.search("记得.*学院|我是哪个学院",text):
        if own:
            return dict(status="对话回顾",sections=[],history=q.history,answer="您之前提到自己就读于"+own+"。")
        return school_profile.clarify("请问您目前就读于哪个学院？")
    if subject and DRAFT_MESSAGE.search(text):
        intro="我是"+own+"的学生。" if own else ""
        extra="如果是因病申请，请问需要提供医院证明吗？" if subject=="缓考" else ""
        return dict(status="咨询话术",sections=[],history=q.history,
                    answer=f"可以这样问老师：老师您好！{intro}我想咨询{subject}的办理流程、所需材料及截止时间。{extra}谢谢老师！")
    if UNREACHABLE.search(text) and (subject or "教务" in text or "电话" in text or q.history):
        row,_=select(college or "")
        return consultation(q,college,row,dict(status="待咨询",answer="如果暂时未接通，可以联系所在学院教学办公室。"))
    if subject=="缓考" and re.search("医院证明|诊断证明|病历|就诊证明",text):
        row,_=select(college or "")
        return consultation(q,college,row,dict(status="待咨询",answer="目前无法核实因病缓考是否必须提供医院证明，请向学院确认。"))
    if re.search("教务处|教务科",text) and re.search("电话|联系|号码",text) and not current:
        row,_=select(q.school)
        if row and card(row)["status"]=="有效":
            return dict(status="咨询方式",sections=[],history=q.history,answer=row["body"]["contact"])
        return school_profile.clarify("请在学校教务处官网核对最新联系方式。")
    if (STUDENT_OFFICE.search(text) or re.search("教学办|我们学院|本学院|我院|学院电话",text)) and not STUDY.search(text):
        row,_=select(college or "")
        return consultation(q,college,row)
    if "志愿" in text and re.search("哪个|代码|编码",text):
        return school_profile.render(["招生代码"])
    return None




def answer(q:Ask):
    if q.guide_id not in (None,GUIDE_ID):
        raise HTTPException(404,"事项不存在")
    text=re.sub(r"\s+","",q.text)
    if SENSITIVE.search(text) or PERSONAL.search(text):
        return refuse(q,"B")
    followup=followup_reply(q,text)
    if followup:
        return followup
    if not enabled():
        return local_answer(q)

    context=[]
    remaining=32000
    for turn in reversed(q.conversation):
        if SENSITIVE.search(turn.question) or SENSITIVE.search(turn.response) or PERSONAL.search(turn.question):
            continue
        remaining-=len(turn.question)+len(turn.response)
        if remaining<0:
            break
        context.append(turn)
    previous=q.history[-1].item if q.history and not context else ""
    draft=review.draft(q.text, reversed(context), previous if previous in (ITEM,"学校信息") else "")
    if not draft:
        return local_answer(q)

    kind, candidate = draft["kind"], draft["answer"]
    known_college=next((name for name in CONTACTS if name in text),None)
    study=bool(STUDY.search(text) and not OFFICIAL.search(text) and not LOCAL.search(text))
    guide_follow=bool(q.history and q.history[-1].item==ITEM and
                      (intent(text) or re.search("要带|需要|准备|能否|可以吗",text)) and
                      not re.search("Python|编程|算法|如何设计",text,re.I))
    explicit=bool(q.guide_id or q.material or LOCAL.search(text) or OFFICIAL.search(text)
                  or (known_college and not study) or (guide_follow and not study))
    unsafe_claim=LOCAL.search(candidate) or OFFICIAL.search(candidate) or any(
        name in candidate and name not in text for name in CONTACTS)
    if candidate and not explicit and not unsafe_claim and (kind in ("general","clarify") or study):
        return dict(status="请补充" if kind=="clarify" else "通用回答",
                    answer=candidate,model="DeepSeek",sections=[],history=[])
    if unsafe_claim and not explicit and kind in ("general","clarify"):
        return school_profile.clarify("暂时无法核实相关校内信息，请说明您想了解的具体事项。")

    # Resolve pronouns with the model, but never use model-generated text as evidence.
    resolved=draft["question"][:4000] or q.text
    if kind=="profile" and not known_college and not school_profile.SERVICE.search(text):
        profile=school_profile.lookup(text,q.history,CONTACTS)
        if profile is None and not school_profile.SERVICE.search(text) and not known_college:
            profile=school_profile.lookup(resolved,[],CONTACTS)
            if profile is None and draft["topic"] in school_profile.FACTS:
                profile=school_profile.render([draft["topic"]])
        result=profile or local_answer(q)
    else:
        query=q
        if kind in ("guide","campus") and not explicit and not PERSONAL.search(resolved):
            query=q.model_copy(update={"text":resolved})
        result=local_answer(query)
        if result["status"]=="暂不可用" and kind in ("campus","guide"):
            college=next((n for n in CONTACTS if n in resolved),None)
            row,_=select(college or q.school)
            result=consultation(q,college,row)
    fact=result.get("answer","")
    def normalize(s):
        return re.sub(r"\s+","",s).removeprefix("您好，").rstrip("。")
    if fact and candidate and result["status"] in ("学校信息","有效") and normalize(candidate)==normalize(fact):
        result.update(model="审核通过",answer=candidate)
    else:
        result["model"]="知识库核对" if candidate else "知识库补充"
    return result




def local_answer(q:Ask):
    if q.guide_id not in (None,GUIDE_ID):
        raise HTTPException(404,"事项不存在")
    text = re.sub(r"\s+", "", q.text)
    if re.fullmatch(r"(你好|您好|嗨|哈喽|hello|hi|在吗)[呀啊!！?？。]*",text,re.I):
        return dict(status="问候",answer="您好，我是珠事通。请问您想了解什么？",sections=[],history=q.history)
    if re.fullmatch(r"(谢谢|多谢|感谢)(你|您|啦|了|呀|啊|!|！|。)*",text):
        return dict(status="问候",answer="不客气，很高兴能帮到您。",sections=[],history=q.history)
    profile = school_profile.lookup(text, q.history, CONTACTS)
    if profile:
        return profile
    if PRIVATE.search(text):
        return refuse(q, "B")
    matches = [name for name in CONTACTS if name in text]
    if len(matches)>1:
        return consultation(q, None, None)
    college = matches[0] if matches else q.school if q.school in CONTACTS else None
    if college:
        q = q.model_copy(update={"school":college})
    row, error = select(q.school)
    body = row["body"] if row else {}
    scoped_text = text.replace(college, "") if college else text
    exact = any(a in scoped_text for a in body.get("aliases", []))
    specific = any(a in scoped_text for a in body.get("answers", []))
    related = any(a in scoped_text for a in body.get("keywords", []) if a not in ("珠海科技学院","教务处","教务科"))
    follow = q.history and q.history[-1].item == ITEM and (
        intent(text) or q.material or re.search("盖章|邮寄|预约|复印件|代领",text)
    ) and len(text)<=22 and not CAMPUS.search(text.replace("学生证", "")) and not re.search("[a-zA-Z]|编程|数学|算法|烹饪",text)
    guide_query = (exact or specific or q.guide_id or q.material or follow or
                   text.rstrip("？?") in QUICK[:3] or re.search("在读证|在校证|学籍证明|开证明",text))
    other_service = re.search("缓考|奖学金|报修|学费|宿舍|转专业|选课|借书|奖助|一卡通|请假|图书馆|交换生|校园卡|校门|食堂", text)
    if (not guide_query and not related and not matches and not other_service
            and school_profile.NAMES.search(text.lower()) and not school_profile.SERVICE.search(text)
            and not re.search("学院|申请|手续|咨询|办理|时间|政策|规定|电话|费用",text)):

        return school_profile.clarify("暂时没有找到明确的学校资料。请问您想了解学校概况、招生信息，还是具体的办事事项？")
    if not guide_query and (matches or other_service or (CAMPUS.search(text) and not related)):
        return consultation(q, college, row)
    if guide_query or related or re.search("学生证明|在学证明|在校生证明", text):
        if error:
            if error["status"]=="请选择学院":
                return consultation(q, college, row)
            fallback = consultation(q, college, row, error)
            fallback["notice"] = fallback.pop("answer")
            return fallback
        result = guide_answer(q, text, row)
        if result.get("code")=="A":
            return consultation(q, college, row)
        if result["status"] in (UNKNOWN, "已过期"):
            return consultation(q, college, row, result)
        return result
    return dict(status="暂不可用",sections=[],answer="抱歉，DeepSeek 暂时不可用，请稍后再试。",history=q.history)


def guide_answer(q, text, row):
    category=next((c for c in CATEGORIES if c in text),None)
    g=Guide(**row["body"])
    previous=q.history[-1] if q.history and q.history[-1].item==ITEM else None
    key=intent(text)
    direct="在读证明" in text
    alias=any(a in text for a in g.aliases)
    keyword=any(a in text for a in g.keywords)
    score=100 if direct else 80 if alias else 60 if keyword else 30 if category=="教务" else 0
    if any(field in text for field in g.answers) or text.rstrip("？?") in QUICK[:3] or (q.guide_id and key and not category):
        score=100
    if previous and previous.item==ITEM and (key or q.material) and len(text)<=22 and not score:
        score=100
    confidence = similarity("在读证明" if score>=60 else text)
    if score<60 and retrieval.semantic and not category and len(text)>3:
        query_vector=retrieval.vector(text)
        similarity_score=sum(a*b for a,b in zip(query_vector,retrieval.vector(ITEM)))
        confidence=max(confidence,similarity_score)
        if confidence>=review.ANSWER_SCORE and "证明" in text:
            score=60
    if confidence<review.MIN_SCORE:
        return refuse(q,"A",category)
    if score<60 or confidence<review.ANSWER_SCORE:
        return dict(status="请选择事项",options=[ITEM],confidence=confidence)
    result=card(row)
    turn=Turn(scope=row["scope"],version=row["revision"])
    result.update(history=[*q.history[-29:],turn],score=score,confidence=confidence,model="模板")
    if previous and previous!=turn:
        result.update(status="请确认新版指南",notice="适用范围或版本已变，请先核对最新指南。")
        return result
    if result["status"]!="有效":
        return result
    if q.material and q.material not in g.materials:
        return dict(status=UNKNOWN,notice="请重新选择材料。")
    specific = next((field for field in g.answers if field in text),None)
    if not specific and re.search(r"邮寄|快递|英文|翻译|公章|盖章|护照|身份证明材料|户口本|委托书|线上|网上|预约|扫描件|复印件",text):
        result.update(status=UNKNOWN,answer="该细节缺少明确依据，请向主管窗口确认。")
        return result
    if not key and not specific and g.source.document_id and not q.material:
        hits=retrieval.search(app.state.db,g.source.document_id,text)
        if hits:
            matches=[field for field,quote in g.source.evidence.items() if quote in hits[0]["passage"]]
            if len(matches)==1 and hits[0]["keyword_rank"] is not None:
                key=matches[0]
        if not key:
            result.update(status=UNKNOWN,answer="无法确认对应条款，请说明想了解的材料、时间或地点。")
            return result
    key=specific or key or ("材料" if q.material else "流程")
    if key not in facts(g) or UNKNOWN in facts(g)[key]:
        result.update(status=UNKNOWN,answer=f"指南未明确说明{key}要求，请先向主管窗口确认。")
        return result
    query=key+text
    ranked=app.state.db.query(action="rank",scope=row["scope"],revision=row["revision"],
                              words=grams(query),vector=encode(query))
    if key not in ranked:
        result.update(status=UNKNOWN,answer="相关条款未命中，请向主管窗口确认。")
        return result
    result["evidence_fields"]=ranked
    if g.source.document_id:
        hits=retrieval.search(app.state.db,g.source.document_id,query)
        quote=g.source.evidence.get(key)
        hit=next((h for h in hits if quote and quote in h["passage"]),None)
        if not hit:
            result.update(status=UNKNOWN,answer="未命中已核对的原文，请向主管窗口确认。")
            return result
        result["citation"]=dict(document_id=g.source.document_id,page=hit["page"],
                                chunk=hit["seq"],quote=quote,version=row["revision"])
    result["answer"]=facts(g)[key]
    if key=="材料" and g.demo and not g.source.document_id and all(m.required is None for m in g.materials.values()):
        result["answer"]="您可以提前准备"+result["answer"]+"等信息。具体需要哪些材料，请向教务处确认。"
    if select(q.school)[0]!=row or card(row)["status"]!="有效":
        return dict(status=UNKNOWN,notice="指南已变化，请重新查询。")
    return result


features.install(app,admin,guide)

if __name__=="__main__":
    uvicorn.run(app,host="127.0.0.1",port=8766,access_log=False)

