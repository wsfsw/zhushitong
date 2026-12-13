import hashlib
from pathlib import Path
from urllib.request import urlopen, Request

base="https://huggingface.co/Xenova/bge-m3/resolve/4de13258303883538bd53b696b452bf8099f0858/"
root=Path(__file__).parent/"models"
root.mkdir(exist_ok=True)
for name,digest in [("tokenizer.json","6710678b12670bc442b99edc952c4d996ae309a7020c1fa0096dd245c2faf790"),
                    ("onnx/model_quantized.onnx","0826f8c1ab9edf1801db86c61919d4d108e8bfc0b809ec823ad366882ff0b77d")]:
    path=root/Path(name).name
    tmp=path.with_suffix(".part")
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==digest:
        continue
    size=tmp.stat().st_size if tmp.exists() else 0
    req=Request(base+name+"?download=true",headers={"Range":f"bytes={size}-"} if size else {})
    with urlopen(req,timeout=120) as data,tmp.open("ab" if data.status==206 else "wb") as output:
        while chunk:=data.read(1024*1024):
            output.write(chunk)
    with tmp.open("rb") as stream:
        if hashlib.file_digest(stream,"sha256").hexdigest()!=digest:
            raise ValueError("模型校验失败")
    tmp.replace(path)
    print(path.name,"verified",flush=True)
