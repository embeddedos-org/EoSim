# SPDX-License-Identifier: MIT
"""A cut-off ELF file is a ValueError, never a crash or a short segment."""

import struct

import pytest

from eosim.engine.qemu.elf_loader import parse_elf_bytes

CODE = bytes(range(64))


def elf(bits):
    """Header, one PT_LOAD segment, no sections."""
    ident = b"\x7fELF" + bytes([2 if bits == 64 else 1, 1, 1]) + bytes(9)
    if bits == 64:
        header = struct.pack("<HHIQQQIHHHHHH", 2, 0xB7, 1, 0x8000, 64, 0, 0, 64, 56, 1, 0, 0, 0)
        segment = struct.pack("<IIQQQQQQ", 1, 5, 120, 0x8000, 0x8000, 64, 64, 4)
    else:
        header = struct.pack("<HHIIIIIHHHHHH", 2, 0x28, 1, 0x8000, 52, 0, 0, 52, 32, 1, 0, 0, 0)
        segment = struct.pack("<IIIIIIII", 1, 84, 0x8000, 0x8000, 64, 64, 5, 4)
    return ident + header + segment + CODE


@pytest.mark.parametrize("bits", [32, 64])
def test_every_truncation_is_a_value_error(bits):
    image = elf(bits)
    (segment,) = parse_elf_bytes(image).load_segments
    assert segment.data == CODE
    for length in range(len(image)):
        with pytest.raises(ValueError):
            parse_elf_bytes(image[:length])


def test_the_message_names_the_segment():
    with pytest.raises(ValueError, match="segment 0 needs 64 bytes at offset 0x54, .* has 54"):
        parse_elf_bytes(elf(32)[:-10])


def test_a_zero_fill_segment_needs_no_file_data():
    """.bss: memsz without filesz."""
    image = bytearray(elf(32))
    struct.pack_into("<II", image, 52 + 16, 0, 4096)  # p_filesz, p_memsz
    (segment,) = parse_elf_bytes(bytes(image[:84])).load_segments
    assert (segment.data, segment.memsz) == (b"", 4096)
