"""Offline BGE CLS embeddings. Reuse document vectors only, never cache user questions."""
import hashlib
import os
import sqlite3
from functools import lru_cache
from pathlib import Path
from threading import Lock

lock = Lock()


@lru_cache(maxsize=1)
def load(directory):
    import onnxruntime as ort
    from tokenizers import Tokenizer
    root = Path(directory)
    tok = Tokenizer.from_file(str(root / "tokenizer.json"))
    tok.enable_truncation(max_length=256)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    session = ort.InferenceSession(str(root / "model.onnx"),options,providers=["CPUExecutionProvider"])
    version = hashlib.sha256((root/"model.onnx").read_bytes()+(root/"tokenizer.json").read_bytes()).hexdigest()
    return tok, session, version


def scores(pid,query,documents):
    import numpy as np
    from contextlib import closing
    with lock:
        tok,session,version = load(os.environ["SHIXING_BGE_DIR"])
        def encode(text):
            item=tok.encode(text)
            inputs={"input_ids":[item.ids],"attention_mask":[item.attention_mask],
                    "token_type_ids":[item.type_ids]}
            v=session.run(None,{key:np.asarray(value,dtype=np.int64) for key,value in inputs.items()})[0][0,0]
            return v/max(float(np.linalg.norm(v)),1e-9)
        q=encode("为这个句子生成表示以用于检索相关文章："+query)
        path=os.getenv("SHIXING_VECTOR_DB",str(Path.home()/".shixing-bge.sqlite3"))
        result={}
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS vectors(k TEXT PRIMARY KEY, v BLOB)")
            for place,topic,note in documents:
                if pid!=place:
                    continue
                key=hashlib.sha256((version+topic+note).encode()).hexdigest()
                row=db.execute("SELECT v FROM vectors WHERE k=?",(key,)).fetchone()
                if row:
                    v=np.frombuffer(row[0],dtype=np.float32)
                else:
                    v=encode(topic+note)
                    db.execute("INSERT OR REPLACE INTO vectors VALUES (?,?)",(key,v.tobytes()))
                result[topic]=float(q@v)
        return result
