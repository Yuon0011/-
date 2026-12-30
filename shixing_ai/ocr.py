"""按需加载本地 OCR，图片仅在内存处理。"""
import base64
import binascii
from functools import lru_cache
from io import BytesIO
from threading import Lock

from .validation import Invalid

_lock = Lock()


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=2)


def read_lines(value):
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        raise Invalid("imageBase64 格式错误") from None
    if len(raw) > 5 * 1024 * 1024:
        raise Invalid("图片不能超过 5 MiB")
    if not raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        raise Invalid("仅支持 PNG 和 JPEG 图片")
    try:
        from PIL import Image, ImageOps
        import numpy as np
        with _lock:
            try:
                with Image.open(BytesIO(raw), formats=("JPEG", "PNG")) as image:
                    if image.width * image.height > 16000000 or max(image.size) > 10000:
                        raise Invalid("图片过大，请裁剪攻略区域")
                    rgb = ImageOps.exif_transpose(image).convert("RGB")
            except (OSError, Image.DecompressionBombError, SyntaxError):
                raise Invalid("图片损坏或尺寸超限") from None
            lines = []
            step = 1800
            for top in range(0,rgb.height,step):
                strip = rgb.crop((0,max(0,top-100),rgb.width,min(rgb.height,top+step+100)))
                rows, _ = engine()(np.asarray(strip)[:, :, ::-1].copy())
                for row in rows or []:
                    center = sum(p[1] for p in row[0])/len(row[0])+max(0,top-100)
                    if top <= center < top+step:
                        lines.append(row)
    except ImportError:
        raise Invalid("请安装 shixing_ai/requirements-ocr.txt 中的 OCR 依赖", "OCR_UNAVAILABLE", 500) from None
    if not lines:
        raise Invalid("没有识别到文字，请换一张清晰的截图", "OCR_EMPTY")
    return [{"text":line[1],"confidence":round(float(line[2]),4)} for line in lines]


def recognize(value):
    return chr(10).join(line["text"] for line in read_lines(value))
