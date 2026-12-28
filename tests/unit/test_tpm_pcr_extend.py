# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""TPMModule.extend_pcr follows the TPM 2.0 extend rule."""

import hashlib

from eosim.engine.native.peripherals.composites_advanced import TPMModule


def _pcr0(*values):
    tpm = TPMModule()
    for v in values:
        tpm.extend_pcr(0, v)
    return tpm.pcrs[0]


def test_extend_is_sha256_of_old_value_and_digest():
    kernel = hashlib.sha256(b"kernel").digest()
    first = hashlib.sha256(bytes(32) + kernel).digest()
    second = hashlib.sha256(first + (7).to_bytes(32, "big")).digest()
    assert _pcr0(int.from_bytes(kernel, "big")) == int.from_bytes(first, "big")
    assert _pcr0(int.from_bytes(kernel, "big"), 7) == int.from_bytes(second, "big")


def test_measuring_the_same_value_twice_does_not_reset_the_pcr():
    assert _pcr0(0x1234, 0x1234) not in (0, _pcr0(0x1234))


def test_order_of_measurements_matters():
    assert _pcr0(1, 2) != _pcr0(2, 1)


def test_other_registers_and_bad_indexes_are_untouched():
    tpm = TPMModule()
    tpm.extend_pcr(24, 1)
    tpm.extend_pcr(-1, 1)
    assert tpm.pcrs == [0] * 24
    tpm.extend_pcr(3, 1)
    assert [i for i, p in enumerate(tpm.pcrs) if p] == [3]
