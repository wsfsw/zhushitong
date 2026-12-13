"""本地中文检索。编码版本与分块内容共同决定向量缓存键。"""
import hashlib
import os
import re
import sys
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path

from database import ROOT, encode

sys.path.append(str(ROOT/".ai"))
import jieba

mode=os.getenv("ZST_ENCODER","auto")
weights=ROOT/"models"/"model_quantized.onnx"
semantic=mode=="bge-m3" or (mode=="auto" and weights.exists())
model_id="bge-m3-0826f8c1-cls-v1" if semantic else "bigram-v1"
lock=threading.RLock()


@lru_cache(maxsize=1)
def tokenizer():
    engine=jieba.Tokenizer()
    for term in ["在读证明","在校证明","学籍证明","学生证","教务处","珠海科技学院","一卡通"]:
        engine.add_word(term)
    return engine


def terms(text):
    text=unicodedata.normalize("NFKC",text).lower()
    text=re.sub("在校证明|学籍证明|就读证明","在读证明",text)
    return sorted({w for w in tokenizer().cut_for_search(text) if re.fullmatch(r"\w+",w)})


@lru_cache(maxsize=1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    tokenizer=Tokenizer.from_file(str(ROOT/"models"/"tokenizer.json"))
    tokenizer.enable_truncation(max_length=768)
    options=ort.SessionOptions()
    options.intra_op_num_threads=4
    session=ort.InferenceSession(str(weights),options,providers=["CPUExecutionProvider"])
    return tokenizer,session


def vector(text):
    if not semantic:
        return encode(text if len(text)>1 else text+" ")
    import numpy as np
    with lock:
        tok,session=encoder()
        ids=np.array([tok.encode(text).ids],dtype=np.int64)
        inputs={"input_ids":ids,"attention_mask":np.ones_like(ids),"token_type_ids":np.zeros_like(ids)}
        output=session.run(None,{k.name:inputs[k.name] for k in session.get_inputs()})[0]
        cls=output[0,0] if output.ndim==3 else output[0]
        if cls.shape!=(1024,) or not np.isfinite(cls).all() or not np.linalg.norm(cls):
            raise ValueError("模型输出异常")
        return (cls/np.linalg.norm(cls)).tolist()


@lru_cache(maxsize=1)
def ocr_engine():
    from rapidocr import RapidOCR
    return RapidOCR()


def recognize(image):
    import numpy as np
    with lock:
        result=ocr_engine()(np.array(image.convert("RGB"))[:,:,::-1].copy())
    if not result.txts:
        raise ValueError("无可识别文字")
    return "\n".join(result.txts)


def pages(raw,ext,extract):
    import io
    if ext in (".png",".jpg",".jpeg"):
        from PIL import Image
        with Image.open(io.BytesIO(raw)) as image:
            if image.width*image.height>16000000:
                raise ValueError("图片过大")
            return [recognize(image)],[1]
    if ext!=".pdf":
        return [extract(raw,ext)],[]
    from pypdf import PdfReader
    pdf=PdfReader(io.BytesIO(raw))
    if pdf.is_encrypted or len(pdf.pages)>150:
        raise ValueError("页数或权限异常")
    texts=[]
    scanned=[]
    for i,page in enumerate(pdf.pages):
        text=(page.extract_text() or "").strip()
        if not text or (len(text)<20 and len(page.images)>0):
            import pypdfium2 as pdfium
            with lock, pdfium.PdfDocument(raw) as doc:
                p=doc[i]
                scale=min(2.5,2400/max(p.get_size()))
                text=recognize(p.render(scale=scale).to_pil())
            scanned.append(i+1)
        texts.append(text)
    return texts,scanned


def chunks_for(text):
    chunks=[]
    for page,content in enumerate(text.split("\f"),1):
        for line in content.splitlines():
            line=line.strip()
            for start in range(0,len(line),440):
                if start and start+40>=len(line):
                    break
                part=line[start:start+480]
                digest=hashlib.sha256((model_id+"\n"+part).encode()).hexdigest()
                chunks.append(dict(page=page,text=part,hash=digest))
    if not chunks or len(chunks)>1000:
        from fastapi import HTTPException
        raise HTTPException(422,"请核对正文并控制在 1 至 1000 个片段")
    return chunks


def build(store,id,text):
    chunks=chunks_for(text)
    known=set(store.query(op="known",hashes=[c["hash"] for c in chunks]))
    fresh=[]
    for c in chunks:
        if c["hash"] not in known:
            known.add(c["hash"])
            fresh.append(dict(hash=c["hash"],vec=vector(c["text"]),words=" ".join(terms(c["text"]))))
    return store.query(op="index",id=id,chunks=chunks,fresh=fresh,audit="构建原件索引",
        body=dict(status="已建索引",count=len(chunks),text=text,encoder=model_id,
                  encoded=len(fresh),reused=len(chunks)-len(fresh)))


def search(store,id,text):
    return store.query(op="retrieve",id=id,encoder=model_id,vec=vector(text),words=" | ".join(terms(text)[:100]))
