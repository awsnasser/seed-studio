"""Offline checks. Run with python3 -B scripts/test-local.py (Python 3.11+)."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src-tauri" / "local"))
import worker


class Reply(io.BytesIO):
    def __init__(self, content, pos=0):
        super().__init__(content)
        self.status = 206 if pos else 200
        self.headers = {"Content-Range": f"bytes {pos}-{pos + len(content) - 1}/{pos + len(content)}"}


class LocalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.payload = b"validated local model"
        self.spec = {"path": "sample", "bytes": len(self.payload), "sha256": hashlib.sha256(self.payload).hexdigest()}
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def test_manifest(self):
        self.assertEqual(len(worker.FILES), 20)
        self.assertEqual(worker.TOTAL, 9_657_422_081)
        files = {f["path"] for f in worker.FILES}
        self.assertIn("NOTICE", files)
        self.assertIn("LICENSE-IDEOGRAM-4-6-NON-COMMERCIAL", files)
        self.assertIn("image-model/tokenizer/tokenizer.json", files)
        for item in worker.FILES:
            self.assertEqual(len(item["sha256"]), 64)
            url = worker.pins.file_url("mlx4", item["path"])
            self.assertIn("/resolve/" + worker.REV + "/", url)
            self.assertTrue(url.startswith("https://huggingface.co/Ouinche/"))
        catalog = json.loads((worker.HERE.parents[1] / "config/seed-catalog.json").read_text())
        canvases = next(m["controls"]["canvases"] for m in catalog["models"] if m["key"] == "ideogram-4.6-local")
        for tier in ("standard", "high"):
            for aspect in ("auto", "1:1", "4:5", "3:4", "2:3", "9:16", "4:3", "3:2", "16:9", "21:9"):
                w,h = worker.pins.resolve_canvas(tier, aspect)
                self.assertEqual((w % 16, h % 16), (0,0))
                if aspect != "auto":
                    self.assertEqual([w, h], canvases["1 MP" if tier == "standard" else "2 MP"][aspect])

    def test_partial_restarts_when_range_ignored(self):
        (self.root / "sample.part").write_bytes(b"broken")
        worker.download(self.root, self.spec, 0, None, lambda *a, **k: Reply(self.payload))
        self.assertEqual((self.root / "sample").read_bytes(), self.payload)

    def test_partial_resumes_and_does_not_redownload(self):
        (self.root / "sample.part").write_bytes(self.payload[:5])
        def resume(req, **kwargs):
            self.assertEqual(req.get_header("Range"), "bytes=5-")
            return Reply(self.payload[5:], 5)
        worker.download(self.root, self.spec, 0, None, resume)
        self.assertTrue(worker.valid(self.root / "sample", self.spec))
        worker.download(self.root, self.spec, 0, None, lambda *a, **k: self.fail("fetched twice"))

    def test_corrupt_data_never_published(self):
        with self.assertRaisesRegex(RuntimeError, "SHA-256"):
            worker.download(self.root, self.spec, 0, None, lambda *a, **k: Reply(b"x" * len(self.payload)))
        self.assertFalse((self.root / "sample").exists())

    def test_invalid_range(self):
        (self.root / "sample.part").write_bytes(self.payload[:5])
        with self.assertRaisesRegex(RuntimeError, "range"):
            worker.download(self.root, self.spec, 0, None, lambda *a, **k: Reply(self.payload[2:], 2))

    def test_worker_input_and_ideogram_call_contract(self):
        # Only replace the numerical layers. Verify the call signatures against the
        # shipped Python source without importing MLX or downloading model data.
        import ast
        import inspect
        import types
        from unittest.mock import MagicMock
        source = (worker.HERE / "ideogram46/models.py").read_text()
        cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == "Ideogram46Engine")
        cls.body = [n for n in cls.body if isinstance(n, ast.FunctionDef)]
        for method in cls.body:
            method.body = [ast.Pass()]
            method.decorator_list = []
            method.args.defaults = [ast.Constant(None) for _ in method.args.defaults]
            method.args.kw_defaults = [ast.Constant(None) if d is not None else None for d in method.args.kw_defaults]
        namespace = {}
        exec(compile("from __future__ import annotations\n" + ast.unparse(cls), "<contract>", "exec"), namespace)
        engine = MagicMock()
        engine.encode_prompt.return_value = ([], 4)
        engine.denoise_batch.return_value = [[]]
        engine.encode_references.return_value = ([], [])
        model = MagicMock()
        model.Ideogram46Engine.return_value = engine
        modules = {"mlx": types.ModuleType("mlx"), "mlx.core": MagicMock(), "PIL": MagicMock(),
                   "ideogram46.models": model}
        with patch.dict(sys.modules, modules):
            for n in (0, 4):
                (self.root / "request.json").write_text(json.dumps({
                    "references":n, "seed":99, "prompt":"صورة", "settings":{"aspect":"9:16","steps":"draft","size":"1 MP"}
                }))
                worker.render(self.root, self.root)
                self.assertEqual(engine.denoise_batch.call_args.args[4:], (768,1344,8,[99]))
                self.assertEqual(engine.encode_prompt.call_args.kwargs["has_references"], bool(n))
            self.assertEqual(len(engine.encode_references.call_args.args[0]), 4)
        for name, args, kwargs in engine.method_calls:
            if "." not in name:
                inspect.signature(getattr(namespace[cls.name], name)).bind(None, *args, **kwargs)
        inspect.signature(namespace[cls.name]).bind(*model.Ideogram46Engine.call_args.args,
                                                   **model.Ideogram46Engine.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
