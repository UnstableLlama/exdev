"""CPU control experiment for exdev position 294. Run with Python 3.12 + torch:
python reconstruction/probe_294.py /path/to/exllamav3

Runs only two pinned historical snapshots. Never execute a student patch here.
The historical builder, sparse MLP allocation, routing and Python dispatch run
on CPU. Linear projections and native kernels are probes, not numerical models.
This tests dtype propagation and the acceptance checks, not CUDA correctness.
"""
import argparse
import ast
import json
import subprocess
from dataclasses import dataclass
from types import SimpleNamespace as NS

import torch


PARENT = "b2b0980972f07a2117d805aa37afbdaa6899ff42"
REFERENCE = "6f9928b3acee3b52f5064a1ce8ef436b2442ea52"
BUILDER = "exllamav3/models/ernie4_5_moe.py"
SPARSE = "exllamav3/modules/block_sparse_mlp.py"
# Exactly representable in FP32 but lost when rounded to FP16 near 1.
MARK = 1.0 + 2 ** -12


class Module:
    def __init__(self, config, *args, **kwargs):
        self.config = config
        self.key = args[0] if args else None
        self.modules = []

    def register_submodule(self, child):
        pass

    def load(self, device, **kwargs):
        self.device = device


def definitions(source, path, scope, names):
    tree = ast.parse(source, filename=path)
    tree.body = [node for node in tree.body
                 if isinstance(node, (ast.ClassDef, ast.FunctionDef))
                 and node.name in names]
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            node.decorator_list = []
    import __future__
    exec(compile(tree, path, "exec", flags=__future__.annotations.compiler_flag), scope)


def exercise(builder, sparse, fused):
    observed = NS(down=[], projections=[], activation=[], routes=[])

    class Linear(NS):
        quant_type = "exl3" if fused else None

        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.inner = NS(weight=torch.tensor([[1., 0.], [0., 1.]], dtype=torch.float16))

        def forward(self, x, params):
            if self.key.endswith("down_proj"):
                observed.down.append((x.dtype, self.out_dtype))
            else:
                observed.projections.append(self.out_dtype)
            return torch.full_like(x, MARK, dtype=self.out_dtype)

    def multi(device, layers):
        return NS(ptrs_trellis=layers[0].key, ptrs_suh=None, ptrs_svh=None,
                  K=2, mcg_mult=1, mul1_mult=1)

    def gemm(x, key, dest, *args):
        if key.endswith("down_proj"):
            observed.down.append((x.dtype, dest.dtype))
        else:
            observed.projections.append(dest.dtype)
        dest.fill_(MARK)

    def activation(gate, up, dest):
        observed.activation.append((gate.dtype, up.dtype, dest.dtype,
                                    gate.flatten()[0].item(), up.flatten()[0].item()))
        dest.zero_()

    scope = dict(torch=torch, dataclass=dataclass, Module=Module, Model=Module,
                 Config=object, Ernie4_5MoEConfig=object, Linear=Linear,
                 MultiLinear=multi, ext=NS(silu_mul=activation, exl3_mgemm=gemm),
                 to2=lambda x, dtype, default: x.to(dtype or default),
                 Embedding=NS, RMSNorm=NS, Attention=NS, TransformerBlock=NS,
                 GatedMLP=lambda **kw: NS(**kw, forward=lambda x, params: torch.zeros_like(x)))
    definitions(sparse, SPARSE, scope, {"RoutingCFG", "ExpertsCFG", "BlockSparseMLP",
                                       "routing_std", "routing_ds3", "routing_dots"})
    definitions(builder, BUILDER, scope, {"Ernie4_5MoEModel"})
    cfg = NS(hidden_size=2, vocab_size=8, num_hidden_layers=2, first_k_dense_replace=1,
             num_q_heads=1, num_kv_heads=1, head_dim=2, rope_settings=None,
             rms_norm_eps=1e-6, intermediate_size=2, moe_intermediate_size=2,
             num_experts=2, num_experts_per_tok=1, num_shared_experts=1,
             tie_word_embeddings=False, stc=NS(get_tensor=lambda *a, **kw: None))
    model = scope["Ernie4_5MoEModel"](cfg)
    dense, layer = [m.mlp for m in model.modules if hasattr(m, "mlp")]
    layer.load(torch.device("cpu"))
    route = layer.routing_fn

    def spy(*args):
        ids, weights = route(*args)
        observed.routes.append(ids.tolist())
        return ids, weights

    layer.routing_fn = spy
    x = torch.tensor([[1., 0.]], dtype=torch.half) if fused else torch.eye(2, dtype=torch.half)
    output = layer.forward(x, {})
    expected = 1 if fused else 2
    acts = observed.activation
    precision = (len(acts) == expected and
                 observed.projections == [torch.float32] * (2 * expected) and
                 all(g == u == torch.float32 and gv == uv == MARK
                     for g, u, _, gv, uv in acts))
    boundary = (len(acts) == expected and all(row[2] == torch.half for row in acts)
                and observed.down == [(torch.half, torch.float32)] * expected
                and layer.out_dtype == output.dtype == torch.float32)
    other = dense.interm_dtype == layer.shared_experts.interm_dtype == torch.half
    router = (layer.routing_gate.out_dtype == torch.half and route is scope["routing_std"]
              and observed.routes == ([[[0]]] if fused else [[[0], [1]]]))
    return precision, boundary, other, router


def run(repo):
    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()

    if git("rev-parse", REFERENCE + "^") != PARENT:
        raise ValueError("Unexpected history")
    isolated = git("diff", "--name-only", PARENT, REFERENCE) == BUILDER
    for sha, changed in [(PARENT, False), (REFERENCE, True)]:
        builder = git("show", sha + ":" + BUILDER)
        sparse = git("show", sha + ":" + SPARSE)
        ordinary, fused = [exercise(builder, sparse, flag) for flag in (False, True)]
        outcomes = dict(A1=ordinary[0], A2=fused[0], A3=ordinary[1] and fused[1],
                        A4=ordinary[2] and fused[2], A5=ordinary[3] and fused[3] and isolated)
        print(json.dumps(dict(sha=sha, checks=outcomes)))
        if outcomes != dict(A1=changed, A2=changed, A3=True, A4=True, A5=True):
            raise AssertionError("Unexpected verification result")

    # Negative controls are in-memory mutations of the pinned reference only.
    def mutate(src, before, after):
        if before not in src:
            raise ValueError("Mutation no longer applies")
        return src.replace(before, after)

    widened = mutate(builder, "interm_dtype = torch.half", "interm_dtype = torch.float")
    late = mutate(sparse, "out_dtype = self.interm_dtype", "out_dtype = torch.half")
    late = mutate(late, "self.activation_fn_call(g, u, a)",
                  "self.activation_fn_call(g.float(), u.float(), a)")
    wide_act = mutate(sparse, "torch.empty_like(interm_u, dtype = torch.half)",
                      "torch.empty_like(interm_u, dtype = torch.float)")
    mutations = {
        "late_upcast": exercise(builder, late, False)[0],
        "widened_neighbors": exercise(widened, sparse, False)[2],
        "wide_activation": exercise(builder, wide_act, True)[1],
    }
    if any(mutations.values()):
        raise AssertionError(mutations)
    print(json.dumps({"rejected_mutations": list(mutations)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    run(parser.parse_args().repo)
