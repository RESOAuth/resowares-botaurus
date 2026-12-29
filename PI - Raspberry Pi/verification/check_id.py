"""Round trip HAT+ EEPROM settings with Raspberry Pi eeptools, without flashing."""

from pathlib import Path
import subprocess
import struct
import tempfile
import uuid

source = Path(__file__).resolve().parents[1] / "firmware/id.txt"
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    def run(tool, *args):
        subprocess.run([tool, *args], cwd=root, check=True, stdout=subprocess.PIPE)

    def generate(index):
        name = f"board-{index}.eep"
        run("eepmake", source, name)
        run("eepdump", name, "decoded.txt")
        run("eepmake", "decoded.txt", "check.eep")
        data = (root / name).read_bytes()
        assert (root / "check.eep").read_bytes() == data
        assert struct.unpack_from("<4sBBHI", data) == (b"R-Pi", 2, 0, 2, len(data))
        offset = 12
        for i, expected in enumerate((1, 3)):
            kind, seq, size = struct.unpack_from("<HHI", data, offset)
            assert seq == i and kind == expected
            contents = data[offset + 8 : offset + 6 + size]
            if kind == 1:
                uid = uuid.UUID(bytes_le=contents[:16])
                product, version, vlen, plen = struct.unpack_from("<HHBB", contents, 16)
                assert uid.int and (product, version) == (0, 1)
                assert contents[22 : 22 + vlen] == b"RESOAuth"
                assert contents[22 + vlen : 22 + vlen + plen] == b"RESOWares Botaurus-PI"
            else:
                assert contents == b"spi0-1cs"
            offset += 8 + size
        assert offset == len(data) <= 4096
        return uid, len(data)

    one, length = generate(1)
    two, _ = generate(2)
    assert one != two
    print(
        f"HAT+ v2, {length} bytes, vendor and spi0-1cs atoms, two distinct UUIDs, both round trips identical."
    )
