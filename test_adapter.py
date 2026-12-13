import os
import subprocess
import threading
import time
import server
import uvicorn

if __name__ == "__main__":
    os.environ["ZST_LLM"]="0"
    server.app.state.demo=True
    server.app.state.path="memory://"
    api=uvicorn.Server(uvicorn.Config(server.app,host="127.0.0.1",port=0,log_level="error"))
    thread=threading.Thread(target=api.run,daemon=True)
    thread.start()
    try:
        for _ in range(200):
            if api.started:
                break
            time.sleep(.05)
        assert api.started
        port=api.servers[0].sockets[0].getsockname()[1]
        subprocess.run(["node","test_client.mjs",f"http://127.0.0.1:{port}"],cwd=server.ROOT,check=True,timeout=30)
    finally:
        api.should_exit=True
        thread.join(10)
