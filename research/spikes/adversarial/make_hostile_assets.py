"""S-ADVERSARIAL: stage fixture ONNX files and build hostile ONNX variants (external data, absurd input dim)."""
import pathlib
import shutil
import sys

import onnx

R = pathlib.Path(sys.argv[1])
W = pathlib.Path(sys.argv[2])
dst = W / "onnx"
if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(R / "tests" / "fixtures" / "onnx", dst)

m = onnx.load(str(dst / "acoustic_legacy.onnx"))
raw_written = False
for t in m.graph.initializer:
    if t.raw_data:
        raw = bytes(t.raw_data)
        (dst / "external_weights.bin").write_bytes(raw)
        t.ClearField("raw_data")
        t.data_location = onnx.TensorProto.EXTERNAL
        for k, v in (("location", "external_weights.bin"), ("offset", "0"), ("length", str(len(raw)))):
            e = t.external_data.add()
            e.key = k
            e.value = v
        raw_written = True
        break
assert raw_written, "no raw initializer to externalise"
(dst / "acoustic_external.onnx").write_bytes(m.SerializeToString())
print("external initialisers written ->", dst / "acoustic_external.onnx")

a = onnx.load(str(dst / "acoustic_legacy.onnx"))
dim_values = []
mutated = False
for inp in a.graph.input:
    dims = inp.type.tensor_type.shape.dim
    before = [d.dim_value if d.HasField("dim_value") else None for d in dims]
    dim_values.append(before)
    if not mutated and before and before[0] is not None:
        dims[0].ClearField("dim_param")
        dims[0].dim_value = 999999999
        mutated = True
print("model input dim_values before mutation:", dim_values[0] if dim_values else None)
assert mutated, "no dim_value found to mutate"
(dst / "absurd.onnx").write_bytes(a.SerializeToString())
print("absurd.onnx written (first input dim_value=999999999)")
