"""从双条码 PLD 模板生成商品编号和 80 码标签。"""

from pathlib import Path
import re


def barcode_cell_text(value):
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return "" if value is None else str(value).strip()


def _pld_string(text):
    data = text.encode("gbk")
    if len(data) >= 255:
        raise ValueError("标签字段过长")
    return bytes([len(data)]) + data


def write_sku80_label(template, destination, *, brand, number, sku, code80, date):
    if not re.fullmatch(r"80[0-9]{13}", code80):
        raise ValueError("80码应为以 80 开头的 15 位数字")
    if not re.fullmatch(r"[0-9]+", sku):
        raise ValueError("商品编码应为数字")

    fields = {
        "0000": date,
        "品牌：ＸＸＸＸ": f"品牌：{brand}",
        "Ｘ" * 16: number,
        "000000000000": sku,
        "801234567891234": code80,
    }
    content = Path(template).read_bytes()
    edits = []
    for placeholder, value in fields.items():
        marker = _pld_string(placeholder)
        if content.count(marker) != 1:
            raise ValueError(f"无法定位双码模板字段 {placeholder}")
        edits.append((content.index(marker), len(marker), _pld_string(value)))

    # 先定位原模板，再从后向前替换，避免日期占位符匹配到条码中的连续零。
    for start, length, replacement in sorted(edits, reverse=True):
        content = content[:start] + replacement + content[start + length:]
    Path(destination).write_bytes(content)
