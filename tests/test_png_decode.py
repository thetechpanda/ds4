"""PNG format coverage without external image libraries.

Run: python3 -m unittest discover -s tests -p test_png_decode.py
"""
import ctypes
import os
from pathlib import Path
import shlex
import struct
import subprocess
import tempfile
import unittest
import zlib


class DecodedImage(ctypes.Structure):
    _fields_ = [("width", ctypes.c_uint32), ("height", ctypes.c_uint32),
                ("rgb", ctypes.POINTER(ctypes.c_uint8)),
                ("fingerprint", ctypes.c_uint8 * 32)]


def chunk(kind, data):
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))


def fixture(width, height, depth, color, interlace, filter_type):
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    maximum = (1 << depth) - 1
    pixels = [[[(x * 37 + y * 71 + c * 113) * 251 % (maximum + 1)
                for c in range(channels)] for x in range(width)] for y in range(height)]
    palette = bytes(v for i in range(256) for v in (i, 255 - i, i ^ 85))
    expected = bytearray()
    for row in pixels:
        for pixel in row:
            if color == 3:
                expected.extend(palette[pixel[0] * 3:pixel[0] * 3 + 3])
            else:
                rgb = pixel[:3] if channels >= 3 else pixel[:1] * 3
                expected.extend(v >> 8 if depth == 16 else v * 255 // maximum for v in rgb)
    passes = [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8),
              (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)] if interlace else [(0, 0, 1, 1)]
    raw = bytearray()
    bpp = max(1, (channels * depth + 7) // 8)
    for xs, ys, dx, dy in passes:
        if xs >= width or ys >= height:
            continue
        previous = None
        for y in range(ys, height, dy):
            samples = [v for x in range(xs, width, dx) for v in pixels[y][x]]
            if depth == 16:
                row = b''.join(struct.pack('>H', v) for v in samples)
            elif depth == 8:
                row = bytes(samples)
            else:
                row = bytearray((len(samples) * depth + 7) // 8)
                for i, v in enumerate(samples):
                    row[i * depth // 8] |= v << (8 - depth - i * depth % 8)
            filtered = bytearray()
            for i, v in enumerate(row):
                a = row[i - bpp] if i >= bpp else 0
                b = previous[i] if previous is not None else 0
                c = previous[i - bpp] if previous is not None and i >= bpp else 0
                p = a + b - c
                paeth = min((a, b, c), key=lambda t: abs(p - t))
                predictor = (0, a, b, (a + b) // 2, paeth)[filter_type]
                filtered.append((v - predictor) & 255)
            raw.append(filter_type)
            raw.extend(filtered)
            previous = row
    header = struct.pack('>IIBBBBB', width, height, depth, color, 0, 0, interlace)
    encoded = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
    if color == 3:
        encoded += chunk(b'PLTE', palette[:min(256, maximum + 1) * 3])
        encoded += chunk(b'tRNS', bytes(range(min(256, maximum + 1))))
    encoded += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    return encoded, bytes(expected)


class PngDecodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='ds4-png-test-')
        cls.addClassCleanup(cls.temp.cleanup)
        root = Path(__file__).resolve().parents[1]
        lib = Path(cls.temp.name) / 'image.so'
        subprocess.run(shlex.split(os.environ.get('CC', 'cc')) +
                       ['-shared', '-fPIC', '-O2', str(root / 'ds4_image.c'),
                        '-lm', '-o', str(lib)], check=True)
        cls.lib = ctypes.CDLL(str(lib))
        cls.lib.ds4_image_decode_memory.argtypes = [ctypes.POINTER(DecodedImage),
            ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t]
        cls.lib.ds4_image_decode_memory.restype = ctypes.c_int
        cls.lib.ds4_image_free.argtypes = [ctypes.POINTER(DecodedImage)]

    def decode(self, encoded):
        image = DecodedImage()
        error = ctypes.create_string_buffer(256)
        data = ctypes.create_string_buffer(encoded)
        try:
            ok = self.lib.ds4_image_decode_memory(ctypes.byref(image), data,
                                                 len(encoded), error, len(error))
            return ok, image.width, image.height, (ctypes.string_at(image.rgb,
                image.width * image.height * 3) if ok else error.value)
        finally:
            self.lib.ds4_image_free(ctypes.byref(image))

    def test_formats_filters_and_small_passes(self):
        formats = [(0, d) for d in (1, 2, 4, 8, 16)] + [(3, d) for d in (1, 2, 4, 8)]
        formats += [(c, d) for c in (2, 4, 6) for d in (8, 16)]
        for color, depth in formats:
            for interlace in (0, 1):
                for size in ((1, 1), (1, 9), (9, 1), (3, 5), (17, 13)):
                    for filter_type in range(5):
                        with self.subTest(color=color, depth=depth, interlace=interlace,
                                          size=size, filter=filter_type):
                            encoded, expected = fixture(*size, depth, color, interlace, filter_type)
                            self.assertEqual(self.decode(encoded), (1, *size, expected))

    def test_malformed(self):
        good, _ = fixture(9, 7, 16, 6, 1, 4)
        bad_crc = bytearray(good)
        bad_crc[-1] ^= 1
        for encoded in (good[:-5], bytes(bad_crc)):
            self.assertEqual(self.decode(encoded)[0], 0)
        for depth, color, interlace in ((3, 0, 0), (16, 3, 0), (4, 2, 0), (8, 6, 2)):
            header = struct.pack('>IIBBBBB', 9, 7, depth, color, 0, 0, interlace)
            encoded = good[:8] + chunk(b'IHDR', header) + good[33:]
            self.assertEqual(self.decode(encoded)[0], 0)


if __name__ == '__main__':
    unittest.main()
