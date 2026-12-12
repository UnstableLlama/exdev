"""Offline regression tests. Historical checks use only the ignored local clone."""
import ast
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from reconstruction import generate as g, prepare as p, preview


class ReviewTests(unittest.TestCase):
    def test_dispositions(self):
        self.assertEqual([p.REASONS[n][0] for n in (294,295,297,299)],
                         ["candidate","candidate","hold","hold"])
        for n in p.REVIEW_RECORDS:
            self.assertEqual(any(i == n for _,i in p.REVIEW_RECORDS[n]), n in (297,299))

    def test_preview_matches_http_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = dict(message="test", parent_paths=["example.py"], parent_edges=[],
                            parent_files={"example.py":"# α\n"}, diff="+example")
            rows = []
            for n in p.POSITIONS:
                path = root/"author"/f"{n:06}.json"
                p.save(path, evidence)
                rows.append(dict(position=n, target=str(n), parent="parent", packet="packet",
                                 author_sha256=p.digest(path.read_bytes()), findings=["PRIVATE"]))
            p.save(root/"audit.json",dict(rows=rows))
            with patch.object(g,"ROOT",root), patch("http.client.HTTPSConnection") as connection:
                job = list(g.plan())[3]
                self.assertEqual(job["assistance"], "directed")
                self.assertTrue(job["body"]["response_format"]["json_schema"]["strict"])
                self.assertIsNone(job["enrichment"])
                self.assertEqual(len({list(g.plan(assistance=k))[3]["key"] for k in g.LEVELS}),3)
                preview.render(job, root)
                connection.assert_not_called()
                connection.return_value.getresponse.return_value.status = 200
                connection.return_value.getresponse.return_value.read.return_value = b"{}"
                with patch.dict("os.environ", OPENAI_API_KEY="dummy-only"):
                    g.request(job["body"])
                sent = connection.return_value.request.call_args.args[2]
            self.assertEqual(sent,(root/"000294.json").read_bytes())
            self.assertNotIn(b"PRIVATE",sent)
            self.assertNotIn(b"dummy-only",sent)
            md = (root/"000294.md").read_text()
            for message in json.loads(sent)["messages"]:
                self.assertIn(message["content"],md)
            self.assertEqual(json.loads(job["body"]["messages"][1]["content"]),evidence)


@unittest.skipUnless((p.ROOT/"upstream.git").exists(), "requires the private pilot cache")
class HistoricalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.order = p.git("rev-list","--reverse","--topo-order",p.TIP).decode().split()

    def source(self, n, path, parent=False):
        return p.git("show", self.order[n-1] + ("^" if parent else "") + ":exllamav3/" + path).decode()

    def test_routed_precision(self):
        def options(parent):
            module = ast.parse(self.source(294,"models/ernie4_5_moe.py",parent))
            return sorted((node.func.id, {k.arg:ast.unparse(k.value) for k in node.keywords}["interm_dtype"])
                          for node in ast.walk(module) if isinstance(node, ast.Call)
                          and isinstance(node.func,ast.Name) and node.func.id in {"GatedMLP","BlockSparseMLP"})
        dense = [("GatedMLP","torch.half")]*2
        self.assertEqual(options(True),[("BlockSparseMLP","torch.half")]+dense)
        self.assertEqual(options(False),[("BlockSparseMLP","torch.float")]+dense)
        src = self.source(294,"modules/block_sparse_mlp.py")
        self.assertEqual(src,self.source(294,"modules/block_sparse_mlp.py",True))
        self.assertEqual(src.count("out_dtype = self.interm_dtype"),2)
        self.assertIn("torch.empty_like(u, dtype = torch.half)",src)
        self.assertIn("torch.empty_like(interm_u, dtype = torch.half)",src)

    def test_paired_activation(self):
        path = "exllamav3_ext/activation.cu"
        before, after = (self.source(295,path,b) for b in (True,False))
        self.assertEqual(before.split("void act_mul_kernel_h")[1].split("void act_mul_kernel_f")[0],
                         after.split("void act_mul_kernel_h")[1].split("void act_mul_kernel_f")[0])
        for src in (before,after):
            self.assertEqual(src.count("if (idx >= numel / 2) return;"),2)
            self.assertEqual(src.count("TORCH_CHECK_DTYPE(z, kHalf)"),2)
        self.assertNotIn("clamp_half2_to_finite",before)
        self.assertIn("half2 r = __float22half2_rn(x2);\n    r = clamp_half2_to_finite(r);",after)

    def test_override_metrics(self):
        src = self.source(297,"loader/safetensors.py")
        base, variant = src.split("class VariantSafetensorsCollection")
        self.assertIn("self.metrics = STCMetrics()",base)
        self.assertNotIn("self.metrics =",variant)
        self.assertNotIn("super().__init__",variant)
        init = self.source(297,"model_init.py")
        self.assertIn("config.stc = vstc",init)
        self.assertIn("config.stc.metrics.print()",init)
        self.assertNotIn("config.stc = vstc",self.source(297,"model_init.py",True))

    def test_trie_regressions(self):
        before, after = (self.source(299,"loader/safetensors.py",b) for b in (True,False))
        self.assertGreaterEqual(before.count('if key == prefix or key.startswith(prefix + ".")'),4)
        self.assertEqual(after.count("tensor_file_map.get(prefix)"),4)
        self.assertIn("@lru_cache\n    def get_tensor_file_map_trie",after)
        self.assertIn("self.tensor_file_map[key] = st_file",after)
        self.assertNotIn("get_tensor_file_map_trie.cache_clear",after)
