import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from openpyxl import Workbook, load_workbook

from gui_app import SupplierLabelGeneratorWindow


class ReturnPickupTests(unittest.TestCase):
    def test_partial_booking_keeps_orders_and_quantities(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            tables = {
                "returns": [
                    ["退货单号", "商品编码", "实退数量", "退货机构", "制单日期"],
                    [11, 101, 2, "北京", "2026-12-05"],
                    [12, 101, 3, "西安", "2026-12-05"],
                    [13, 102, 4, "西安", "2026-12-05"],
                ],
                "logistics": [
                    ["业务单号", "运单号", "下单时间"],
                    [99, "不属于本批", "2026-12-01"],
                    [11, "JD123", "2026-12-06 13:39:43"],
                    [11, None], [12, None],
                ],
                "models": [["SKU", "编码"], [101, "型号A"], [102, "型号B"]],
            }
            files = {}
            for key, rows in tables.items():
                book = Workbook()
                for row in rows:
                    book.active.append(row)
                files[key] = folder / f"{key}.xlsx"
                book.save(files[key])
                book.close()
            window = SimpleNamespace(
                return_pickup_files=files,
                _normalize_excel_id=SupplierLabelGeneratorWindow._normalize_excel_id,
            )
            result = folder / "result.xlsx"
            summary = SupplierLabelGeneratorWindow._build_return_pickup_workbook(window, result)
            self.assertEqual(summary["missing_tracking"], ["西安：12", "西安：13"])
            book = load_workbook(result)
            rows = list(book.active.values)
            book.close()
            self.assertEqual({row[0].date().isoformat() for row in rows[1:]}, {"2026-12-06"})
            self.assertEqual(rows[0][4:], ("北京", "西安", "西安2"))
            self.assertEqual(rows[-3][3:], (9, 2, 3, 4))
            self.assertEqual(rows[-2][4:], ("JD123", None, None))
            self.assertEqual(rows[-1][4:], (11, 12, 13))
