import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "csv_encoding_doctor.py"
SPEC = importlib.util.spec_from_file_location("csv_encoding_doctor", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class CsvEncodingDoctorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name: str, data: bytes) -> Path:
        path = self.root / name
        path.write_bytes(data)
        return path

    def test_gbk_semicolon_and_conversion(self):
        text = "姓名;城市;备注\n张三;北京;测试\n李四;上海;正常\n"
        path = self.write("gbk.csv", text.encode("gbk"))
        report = MODULE.diagnose(path)
        self.assertIn(report.encoding, {"gb18030", "gbk"})
        self.assertEqual(report.delimiter, ";")
        self.assertEqual(report.rows, 3)
        self.assertEqual(report.columns, 3)
        self.assertEqual(report.header, ["姓名", "城市", "备注"])
        self.assertEqual(report.preview[1][0], "张三")

        out = self.root / "gbk.utf8.csv"
        MODULE.convert(path, out)
        self.assertEqual(out.read_text(encoding="utf-8"), text)
        self.assertEqual(path.read_bytes(), text.encode("gbk"))

    def test_utf8_bom(self):
        text = "name,city\nAlice,Beijing\n"
        path = self.write("bom.csv", text.encode("utf-8-sig"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.bom, "utf-8-sig")
        self.assertEqual(report.encoding, "utf-8-sig")
        self.assertEqual(report.delimiter, ",")
        self.assertEqual(report.header, ["name", "city"])

    def test_utf16_tsv(self):
        text = "name\tcity\nAlice\tBeijing\n"
        path = self.write("utf16.tsv", text.encode("utf-16"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.encoding, "utf-16")
        self.assertEqual(report.delimiter, "\t")
        self.assertEqual(report.header, ["name", "city"])

    def test_inconsistent_rows(self):
        text = "a,b,c\n1,2,3\n4,5\n6,7,8\n"
        path = self.write("ragged.csv", text.encode("utf-8"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.columns, 3)
        self.assertEqual(len(report.inconsistent_rows), 1)
        self.assertEqual(report.inconsistent_rows[0]["row"], 3)
        self.assertEqual(report.inconsistent_rows[0]["fields"], 2)

    def test_quoted_commas_and_newlines(self):
        text = 'id,note\n1,"hello, world"\n2,"line1\nline2"\n'
        path = self.write("quoted.csv", text.encode("utf-8"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.delimiter, ",")
        self.assertEqual(report.rows, 3)
        self.assertEqual(report.preview[1][1], "hello, world")

    def test_ascii(self):
        text = "id,name\n1,Alice\n"
        path = self.write("ascii.csv", text.encode("ascii"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.encoding, "ascii")
        self.assertEqual(report.delimiter, ",")
        self.assertTrue(any("ASCII" in warning for warning in report.warnings))

    def test_empty_file(self):
        path = self.write("empty.csv", b"")
        report = MODULE.diagnose(path)
        self.assertEqual(report.rows, 0)
        self.assertIn("文件为空", report.warnings)

    def test_refuses_to_overwrite(self):
        path = self.write("input.csv", b"a,b\n1,2\n")
        out = self.write("existing.csv", b"keep")
        with self.assertRaises(FileExistsError):
            MODULE.convert(path, out)
        self.assertEqual(out.read_bytes(), b"keep")

    def test_force_encoding_override(self):
        text = "姓名,城市\n张三,北京\n"
        path = self.write("gbk2.csv", text.encode("gbk"))
        report = MODULE.diagnose(path, encoding="gbk")
        self.assertEqual(report.encoding, "gbk")
        self.assertEqual(report.header, ["姓名", "城市"])

    def test_big5(self):
        text = "姓名,城市,備註\n王小明,台北,測試\n"
        path = self.write("big5.csv", text.encode("big5"))
        report = MODULE.diagnose(path)
        self.assertEqual(report.encoding, "big5")
        self.assertEqual(report.header, ["姓名", "城市", "備註"])


if __name__ == "__main__":
    unittest.main()
