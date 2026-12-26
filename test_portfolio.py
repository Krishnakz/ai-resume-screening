import io
import os
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

# No actual credentials or network calls: model calls are replaced with fixture responses.
os.environ["GEMINI_API_KEY"] = "synthetic-test-key"
with patch("google.genai.Client"):
    import app as project

def pdf_bytes(text):
    # Minimal native-text PDF with a standard Type 1 font. All fixtures are fictional.
    safe = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = ("BT /F1 12 Tf 50 700 Td (" + safe + ") Tj ET").encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    result = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(result)
    result.extend(b"xref\n0 6\n0000000000 65535 f \n")
    for offset in offsets:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return io.BytesIO(result)

def mock_response(value):
    return SimpleNamespace(text=json.dumps(value))

class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.web = project.app.test_client()

    def post(self, files, jd="Python, Flask, SQL"):
        return self.web.post("/analyze", data={"resumes": files, "job_description": jd}, content_type="multipart/form-data")

    def test_missing_description_or_files(self):
        self.assertEqual(self.post([], "missing files").status_code, 400)
        self.assertEqual(self.post([(pdf_bytes("Fictional"), "sample.pdf")], "").status_code, 400)

    def test_unsupported_file(self):
        result = self.post([(io.BytesIO(b"not PDF"), "sample.txt")])
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["candidates"][0]["error"], "Invalid file format")

    def test_mocked_pdf_scoring_bounds_and_rank(self):
        outputs = [mock_response({"candidate_name": "Example A", "overall_score": 140, "skills_score": -10}), mock_response({"candidate_name": "Example B", "overall_score": 65, "skills_score": "80"})]
        with patch.object(project.client.models, "generate_content", side_effect=outputs) as call:
            result = self.post([(pdf_bytes("Example A: Python"), "a.pdf"), (pdf_bytes("Example B: SQL"), "b.pdf")])
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.json["total_candidates"], 2)
            a,b = result.json["candidates"]
            self.assertEqual((a["overall_score"], a["skills_score"], a["rank"]), (100,0,1))
            self.assertEqual((b["overall_score"], b["skills_score"], b["rank"]), (65,80,2))
            self.assertEqual(call.call_count, 2)

    def test_empty_native_text(self):
        result = self.post([(pdf_bytes(""), "empty.pdf")])
        self.assertEqual(result.json["candidates"][0]["error"], "Empty or scanned PDF")

    def test_batch_limit(self):
        self.assertEqual(self.post([(pdf_bytes("Example"), f"{i}.pdf") for i in range(11)]).status_code, 400)

    def test_request_size_limit(self):
        self.assertEqual(self.post([(io.BytesIO(b"x" * (16 * 1024 * 1024 + 1)), "large.pdf")]).status_code, 413)

    def test_provider_invalid_shape_isolated(self):
        with patch.object(project.client.models, "generate_content", return_value=mock_response([])):
            result = self.post([(pdf_bytes("Fictional example"), "sample.pdf")])
            self.assertEqual(result.status_code, 200)
            self.assertIn("error", result.json["candidates"][0])

if __name__ == "__main__":
    unittest.main()
