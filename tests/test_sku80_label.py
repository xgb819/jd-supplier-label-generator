import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from openpyxl import Workbook

from gui_app import SupplierLabelGeneratorWindow


class Sku80LabelTests(unittest.TestCase):
    def test_mixed_sheet_preserves_barcodes_and_selects_template_per_row(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "配货表"
        sheet.append(["编号", "80码", "商品编码", "品牌"])
        sheet.append(["同名", 801000000012886.0, "001000000001", "外星人"])
        sheet.append(["同名", "/", "123456789012", "外星人"])
        sheet.append(["空白", None, "123456789013", "外星人"])
        sheet.append(["错误", "80123", "123456789014", "外星人"])
        app = SimpleNamespace(
            current_excel_workbook=workbook,
            sheet_mapping={"玩具": {"外星人": [sheet.title]}},
            show_export_summary=Mock(),
        )

        with tempfile.TemporaryDirectory() as directory:
            SupplierLabelGeneratorWindow.generate_labels_from_workbook(
                app, directory, "玩具", "1203", "2026"
            )
            folder = Path(directory) / "外星人"
            self.assertEqual({p.name for p in folder.iterdir()}, {"同名.pld", "同名_2.pld", "空白.pld"})
            dual = (folder / "同名.pld").read_bytes()
            self.assertIn(b"\x0c001000000001", dual)
            self.assertIn(b"\x0f801000000012886", dual)
            self.assertIn(b"\x041203", dual)
            self.assertIn("80码".encode("gbk"), dual)
            for name in ("同名_2.pld", "空白.pld"):
                self.assertNotIn("80码".encode("gbk"), (folder / name).read_bytes())
        total, generated, _, skipped = app.show_export_summary.call_args.args
        self.assertEqual((total, generated), (4, 3))
        self.assertIn("80码", skipped[0])
