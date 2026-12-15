"""School profile retrieval, separate from versioned service guides."""
import json
import re
import unicodedata
from pathlib import Path

DATA = json.loads(Path(__file__).with_name("school_info.json").read_text(encoding="utf8"))
FACTS = DATA["facts"]
PATTERNS = {k: re.compile(v[2]) for k,v in FACTS.items()}
NAMES = re.compile(r"珠海科技学院|珠科(?:院)?|zcst|吉林大学珠海学院|吉珠|本校|咱们?学校|咱校|我校|贵校|我们学校|学校")
SERVICE = re.compile(r"证明|在读证|在校证|开证明|办证明|证明办理|学生证|教务|报修|申请|补办|转专业|选课|缓考|学费|分数线|录取|截止|报到|开门|闭馆|开放时间|办公时间|咨询电话|学工办|宿舍|校车|绩点|奖学金|请假|图书馆(?!规模)|快递站|校门|食堂|校医|辅导员")
OTHER = re.compile(r"大学(?!排名|科)|高中|小学|中学|公司|医院|项目|企业|python|代码怎么写|程序|编程|电脑|内存|ip地址|邮箱地址|网址是什么格式")
BARE = re.compile(r"^(?:请问|您好|你好|那|还有|它的|这个|的|再问一下)*(?:地址|位置|代码|哪里|在哪儿?|在哪里|多大|什么时候成立的?|哪年成立的?|排名|官网|网址|以前叫什么|叫什么|邮编|专业呢)(?:是|多少|什么|啥|啊|呢|呀|吗|[?？。！!])*$")


def clarify(message):
    return dict(status="请补充",answer=message,sections=[],history=[])


def render(keys):
    sources = {}
    lines = []
    for key in dict.fromkeys(keys):
        source, sentence, _ = FACTS[key]
        lines.append(sentence)
        sources[source] = DATA["sources"][source]
    return dict(status="学校信息",answer="".join(lines),sections=[],
                sources=[dict(title=k,url=v) for k,v in sources.items()],
                history=[dict(scope="珠海科技学院",version=1,item="学校信息")])


def lookup(question, history, colleges):
    text = unicodedata.normalize("NFKC",question).lower()
    school = bool(NAMES.search(text))
    rest = NAMES.sub("",text)
    previous = history and history[-1].item=="学校信息"
    if re.search("身份证|学号|密码|手机号|邮箱|@|查成绩",text) or SERVICE.search(text) or any(c in text for c in colleges):
        return None
    if school and re.search("公办|民办|公立|私立",text) and not re.search("排名|软科|其他大学",text):
        return render(["性质"])
    if (OTHER.search(rest) or re.search(r"[一-龥]{2,}学院",rest) and not re.search("几个|二级|多少|创新创业|学院数",rest)) and "吉林大学珠海学院" not in text:
        return None
    if re.search(r"(?<!\d)(?!4144013684(?!\d)|519041(?!\d))\d{6,}",text):
        return None
    if not school and not previous and BARE.fullmatch(text) and not re.search("邮编",text):
        if history:
            return None
        return clarify("请问您想了解珠海科技学院的基本信息，还是某个具体办事地点或事项？")
    if re.search("学院.{0,3}专业|专业.{0,3}学院",text) and re.search("多少|几个|几所",text):
        return render(["二级学院数量","本科专业数量"])
    if school and re.search("规模|办学规模",text) and not re.search("师资|学生|图书馆|占地",text):
        return render(["二级学院数量","本科专业数量","学生人数","校园面积"])
    if school and re.search("有哪些专业|专业有哪些|开设哪些专业|专业名单",text):
        return clarify("目前资料只列出了专业总数和学科门类。请到学校招生网 https://zsb.zcst.edu.cn/ 核对当年的专业目录。")
    if re.search("学校代码|院校代码|学校编码|学校代码是多少",text) and not re.search("标识码|国标|招生|报考",text):
        return render(["学校标识码","招生代码"])
    keys = [k for k,p in PATTERNS.items() if p.search(text)]
    if not (school or previous) and not re.search("吉林大学珠海学院|学校标识码|国标代码|校训|二级学院|本科专业|学科门类|教职工|邮编|邮政编码|招生网|国家级一流|软科",text):
        keys = [k for k in keys if k not in ("概况","创办日期","地址","校园面积","荣誉","排名","性质","主管单位","前身与转设","官网","研究生培养","学生人数","校园环境","办学定位")
                or re.search("校址|校庆|校史|建校|校园|学校|报考|校方|软科|在校生|招生网",text)]
    if (school or previous) and "代码" in text and not any(k in keys for k in ("学校标识码","招生代码")):
        keys.extend(["学校标识码","招生代码"])
    if "招生网" in keys and "官网" in keys and not re.search("官网[和与、]|[和与、]官网",text):
        keys.remove("官网")
    if "排名" in keys and "性质" in keys and not re.search("性质|公办|公立", text):
        keys.remove("性质")
    if "排名" in keys and re.search(r"20(?!26)\d{2}年?", text):
        return clarify("目前只收录了2026年软科民办高校主榜数据，请问您需要这一年的排名吗？")
    if "排名" in keys and re.search("专业排名|世界排名|校友会|qs",text):
        return clarify("目前仅收录了2026年软科民办高校主榜排名，您询问的榜单暂时没有可核实的数据。")
    if re.search("校史|发展历程",text):
        keys=["创办日期","前身与转设","学士学位","研究生培养"]
    if school and not rest.strip("？?。！!"):
        keys=["前身与转设" if "吉林大学珠海学院" in text else "概况"]
    if len(keys)>1 and "概况" in keys:
        keys.remove("概况")
    if keys:
        return render(keys)
    if school and re.search("什么时间|什么时候|几几年|几时|哪年",rest) and not keys and len(rest)<10:
        return clarify("请问您想了解学校的创办日期，还是转设时间？")
    if school and re.fullmatch("的?(情况|信息|规模|有哪些|呢|有多好)[?？。]*",rest):
        return clarify("请问您想了解校史、办学规模、专业设置，还是校园地址？")
    return None
