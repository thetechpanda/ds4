#!/usr/bin/env python3
"""Join a llama.cpp multi-part GGUF into a single-file GGUF.

Reads all parts with gguf.GGUFReader, then writes one GGUF with the metadata
from part 0 (split keys dropped) and all tensors' data concatenated. Tensor
offsets are 0-based relative to the aligned data section, matching the
writer's write_ti_data_to_file layout. Data is streamed via numpy memmap
slices (no full 120 GB RAM copy).
"""
import sys, os, struct
sys.path.insert(0, os.path.abspath('/Volumes/Repositories/ds4_vanilla/gguf-workspace/llama.cpp/gguf-py'))
import gguf

GGUF_MAGIC = 0x46554747  # "GGUF"
GGUF_VERSION = 3
ALIGN = 32

def pad(x, n=ALIGN):
    return ((x + n - 1) // n) * n

def enc_string(s):
    b = s.encode('utf-8') if isinstance(s, str) else s
    return struct.pack('<Q', len(b)) + b

def enc_value(vt, sub, val):
    if vt == gguf.GGUFValueType.STRING:
        return enc_string(val)
    if vt == gguf.GGUFValueType.BOOL:
        return struct.pack('<?', bool(val))
    if vt == gguf.GGUFValueType.UINT8:
        return struct.pack('<B', int(val))
    if vt == gguf.GGUFValueType.INT8:
        return struct.pack('<b', int(val))
    if vt == gguf.GGUFValueType.UINT16:
        return struct.pack('<H', int(val))
    if vt == gguf.GGUFValueType.INT16:
        return struct.pack('<h', int(val))
    if vt == gguf.GGUFValueType.UINT32:
        return struct.pack('<I', int(val))
    if vt == gguf.GGUFValueType.INT32:
        return struct.pack('<i', int(val))
    if vt == gguf.GGUFValueType.FLOAT32:
        return struct.pack('<f', float(val))
    if vt == gguf.GGUFValueType.UINT64:
        return struct.pack('<Q', int(val))
    if vt == gguf.GGUFValueType.INT64:
        return struct.pack('<q', int(val))
    if vt == gguf.GGUFValueType.FLOAT64:
        return struct.pack('<d', float(val))
    if vt == gguf.GGUFValueType.ARRAY:
        items = [enc_value(sub, None, i) for i in val]
        return struct.pack('<I', int(sub)) + struct.pack('<Q', len(items)) + b''.join(items)
    raise ValueError(f'unsupported kv type {vt}')

def main():
    base = '/Volumes/nfs-disk-share/ai_models/dwarfstart4/gguf/Swift-1.5-Qwen3.8-Flash-Next-Q4_K_M-{}-of-00003.gguf'
    parts = ['00001', '00002', '00003']
    out = '/Volumes/Repositories/ds4_vanilla/gguf/Swift-1.5-Qwen3.8-Flash-Next-Q4_K_M.gguf'
    if os.path.exists(out):
        sys.exit(f'output exists: {out}')

    readers = [gguf.GGUFReader(base.format(p)) for p in parts]
    r0 = readers[0]

    # Build kv (from part 0, drop split keys and reader-synthetic GGUF.* fields).
    kv = bytearray()
    for key, field in r0.fields.items():
        if 'split' in key.lower() or key.startswith('GGUF.'):
            continue
        vt = field.types[0]
        val = field.contents()
        if vt == gguf.GGUFValueType.ARRAY:
            sub = field.types[1] if len(field.types) > 1 else None
            if sub is None:
                sub = gguf.GGUFValueType.get_type(val[0])
            body = enc_value(vt, sub, val)
        else:
            body = enc_value(vt, None, val)
        kv += enc_string(key) + struct.pack('<I', int(vt)) + body
    kv_size = len(kv)

    # Collect all tensors: name, type, dims (file order), n_bytes, data (memmap slice).
    tensors = []
    for r in readers:
        for t in r.tensors:
            dims = tuple(int(d) for d in t.shape)
            data = r.data[t.data_offset:t.data_offset + t.n_bytes]
            tensors.append((t.name, int(t.tensor_type), dims, t.n_bytes, data))
    n_tensors = len(tensors)

    # Build tensor info with 0-based offsets.  The GGUF tensor-info record is
    # name, n_dims, dims (uint64), type, offset - no nbytes (reader computes it).
    ti = bytearray()
    off = 0
    for name, dtype, dims, nbytes, _ in tensors:
        ti += enc_string(name)
        ti += struct.pack('<I', len(dims))
        for d in dims:
            ti += struct.pack('<Q', d)
        ti += struct.pack('<I', dtype)
        ti += struct.pack('<Q', off)
        off += pad(nbytes)
    ti_size = len(ti)

    data_start = pad(24 + kv_size + ti_size)

    kv_count = sum(1 for k in r0.fields if 'split' not in k.lower() and not k.startswith('GGUF.'))

    with open(out, 'wb') as f:
        f.write(struct.pack('<I', GGUF_MAGIC))
        f.write(struct.pack('<I', GGUF_VERSION))
        f.write(struct.pack('<Q', n_tensors))
        f.write(struct.pack('<Q', kv_count))
        f.write(bytes(kv))
        f.write(bytes(ti))
        # pad to data_start
        cur = f.tell()
        f.write(bytes(data_start - cur))
        # write data
        for name, dtype, dims, nbytes, data in tensors:
            data.tofile(f)
            f.write(bytes(pad(nbytes) - nbytes))
        f.flush()
    print(f'wrote {out}: {n_tensors} tensors, kv {kv_size}, ti {ti_size}, data_start {data_start}')

if __name__ == '__main__':
    main()
