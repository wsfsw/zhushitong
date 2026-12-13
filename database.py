import hashlib, json, subprocess, sys, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / '.deps'))

def encode(text):
    # 可复现的字二元组向量，仅用于本地检索联调
    vec = [0]*256
    for i in range(len(text)-1):
        pos = hashlib.sha256(text[i:i+2].encode()).digest()[0]
        vec[pos] += 1
    return vec

class Store:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.proc = subprocess.Popen(["node", "store.mjs", path], cwd=ROOT, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8")
    def query(self, **data):
        with self.lock:
            self.proc.stdin.write(json.dumps(data)+"\n")
            self.proc.stdin.flush()
            line = self.proc.stdout.readline()
            if not line:
                raise RuntimeError("数据库进程异常退出")
            reply = json.loads(line)
            if "error" in reply:
                raise ValueError(reply["error"])
            return reply["result"]
    def publish(self, rows):
        return self.query(rows=[dict(r,vec=encode(r["item"])) for r in rows])
    def close(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=15)


