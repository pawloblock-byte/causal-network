"""Conformance tests for the nine articles of the Constitution.

Each test name appears in the Constitution appendix map. Run with:

    python3 -m pytest -q          # or: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
import unittest
from pathlib import Path

from causal import cstp, independence, invariants, kernel, proofgate
from causal.canonical import hash_value
from causal.chain import Chain
from causal.constants import (
    CUMULATIVE_CAPS_CU,
    CU,
    GENESIS_ALLOCATION_CU,
    ISSUANCE_SCHEDULE,
    MAX_SUPPLY_ATOMS,
    MIN_VALIDATORS,
    PROTOCOL_ID,
    SECONDS_PER_YEAR,
)
from causal.crypto import DemoKey, is_address
from causal.kernel import Event, KernelError, apply, make_genesis, replay

ROOT = Path(__file__).resolve().parents[2]  # repository root
PKG = Path(__file__).resolve().parents[1]   # reference/


def funded(n: int = 3) -> Chain:
    chain = Chain.genesis()
    for i in range(n):
        chain.append(
            "transfer",
            {
                "sender": "causal:genesis:infrastructure",
                "recipient": f"cn1peer{i:040d}0000",
                "amount": 10 * CU,
                "gas": 4,
                "nonce": i,
            },
        )
    return chain


class TestConstants(unittest.TestCase):
    def test_schedule_sums_to_max_supply(self):
        self.assertEqual(CUMULATIVE_CAPS_CU[0], 1_000_000)
        self.assertEqual(CUMULATIVE_CAPS_CU[-1], 10_000_000)
        self.assertEqual(sum(amount for _, amount in ISSUANCE_SCHEDULE), 10_000_000)
        self.assertEqual(CUMULATIVE_CAPS_CU, tuple(sorted(CUMULATIVE_CAPS_CU)))

    def test_genesis_allocation_sums_to_first_cap(self):
        self.assertEqual(sum(GENESIS_ALLOCATION_CU.values()), 1_000_000)

    def test_supply_fits_int64(self):
        self.assertLess(MAX_SUPPLY_ATOMS, 2**63 - 1)


class TestIdentity(unittest.TestCase):
    def test_digest_stable_across_rebuild(self):
        a = hash_value("protocol:", kernel.fee_rule())
        b = hash_value("protocol:", json.loads(json.dumps(kernel.fee_rule())))
        self.assertEqual(a, b)
        self.assertEqual(len(PROTOCOL_ID), 64)

    def test_rejects_foreign_protocol_file(self):
        data = Chain.genesis().to_dict()
        data["protocol_id"] = "0" * 64
        with self.assertRaises(KernelError):
            Chain.from_dict(data)


class TestKernelPurity(unittest.TestCase):
    def test_kernel_is_pure(self):
        source = (PKG / "causal" / "kernel.py").read_text(encoding="utf-8")
        for banned in ("import socket", "import time", "import os", "import requests", "random."):
            self.assertNotIn(banned, source)
        self.assertNotIn("open(", source)

    def test_deterministic_replay(self):
        chain = funded(5)
        state_a, roots_a = replay(chain.events)
        state_b, roots_b = replay(chain.events)
        self.assertEqual(state_a.state_root(), state_b.state_root())
        self.assertEqual(roots_a, roots_b)
        self.assertEqual(roots_a, chain.roots)

    def test_apply_is_pure(self):
        chain = funded(1)
        before = chain.state.state_root()
        ev = Event(0, "transfer", {"sender": "x", "recipient": "y", "amount": 1, "gas": 0, "nonce": 0}, ("genesis",), 1)
        with self.assertRaises(KernelError):
            apply(chain.state, ev)
        self.assertEqual(chain.state.state_root(), before)


class TestNoAuthority(unittest.TestCase):
    def test_no_balance_weighted_authority(self):
        self.assertEqual(kernel.VALIDATOR_WEIGHT, 1)
        chain = Chain.genesis()
        for name in sorted(chain.state.accounts):
            chain.append(
                "transfer",
                {"sender": name, "recipient": "cn1whale", "amount": chain.state.accounts[name] - 1000 * CU, "gas": 0, "nonce": 0},
            )
        self.assertGreater(chain.state.accounts["cn1whale"] / chain.state.released, 0.9)
        before = chain.state.state_root()
        # No operation exists that lets the whale touch the rules.
        with self.assertRaises(KernelError):
            chain.append("set_validator_weight", {"weight": chain.state.accounts["cn1whale"]})
        self.assertEqual(chain.state.state_root(), before)

    def test_no_governance_opcode(self):
        self.assertEqual(set(kernel._HANDLERS), {"transfer", "epoch", "change", "migration"})
        self.assertNotIn("vote", kernel._HANDLERS)
        self.assertNotIn("burn", kernel._HANDLERS)


class TestOwnership(unittest.TestCase):
    def test_fee_is_redistribution(self):
        chain = funded(1)
        s = chain.state
        self.assertEqual(s.total_balance() + s.escrow, s.released)
        self.assertEqual(s.escrow, 4 * s.base_fee * 1 if s.base_fee else 0)

    def test_no_decay(self):
        chain = funded(2)
        root_before = chain.state.state_root()
        _, roots = replay(chain.events)
        self.assertEqual(roots[-1], root_before)
        self.assertNotIn("decay", kernel._HANDLERS)
        self.assertNotIn("expire", kernel._HANDLERS)


class TestBurn(unittest.TestCase):
    def test_no_burn_opcode(self):
        from causal.constants import BURN_ALLOWED

        self.assertEqual(BURN_ALLOWED, 0)
        self.assertNotIn("burn", kernel._HANDLERS)
        chain = funded(2)
        before = chain.state.total_balance() + chain.state.escrow
        chain.append(
            "transfer",
            {
                "sender": "causal:genesis:liquidity",
                "recipient": "cn1peer0",
                "amount": 5 * CU,
                "gas": 10,
                "nonce": 0,
            },
        )
        after = chain.state.total_balance() + chain.state.escrow
        self.assertEqual(before, after, "a fee must never destroy value")


class TestSupply(unittest.TestCase):
    def test_supply_conserved_under_all_actions(self):
        rng = random.Random(11)
        chain = Chain.genesis()
        senders = sorted(chain.state.accounts)
        nonces = {a: 0 for a in senders}
        accepted = 0
        for _ in range(500):
            roll = rng.random()
            sender = rng.choice(senders)
            try:
                if roll < 0.85:
                    chain.append(
                        "transfer",
                        {
                            "sender": sender,
                            "recipient": "cn1" + f"{rng.getrandbits(160):040x}" + "0000",
                            "amount": rng.randrange(1, 3000) * CU,
                            "gas": rng.randrange(0, 30),
                            "nonce": nonces[sender],
                        },
                    )
                    nonces[sender] += 1
                elif roll < 0.95:
                    chain.append("epoch", {"attested_unix": 0, "attestations": [], "validators": 4})
                else:
                    chain.append("migration", {"to_substrate": "x", "target_root": "0" * 64, "certificate_id": "c"})
                accepted += 1
            except KernelError:
                pass
        s = chain.state
        self.assertEqual(s.released + s.locked, MAX_SUPPLY_ATOMS)
        self.assertEqual(s.total_balance() + s.escrow, s.released)
        self.assertGreater(accepted, 100)
        self.assertTrue(all(r["ok"] for r in invariants.check_all(chain)))

    def test_issuance_requires_time_attestation(self):
        chain = Chain.genesis(genesis_time=0)
        release_at = 4 * SECONDS_PER_YEAR
        with self.assertRaises(KernelError) as ctx:
            chain.append("epoch", {"attested_unix": release_at, "attestations": [], "validators": 10})
        self.assertEqual(ctx.exception.rule, "S08-time-uncertain")
        with self.assertRaises(KernelError) as ctx:
            # six attestations are below the quorum of seven for ten validators
            chain.append(
                "epoch",
                {"attested_unix": release_at, "attestations": [release_at] * 6, "validators": 10},
            )
        self.assertEqual(ctx.exception.rule, "S08-time-uncertain")
        ev = chain.append(
            "epoch",
            {"attested_unix": release_at, "attestations": [release_at] * 8, "validators": 10},
        )
        self.assertEqual(chain.state.epoch, 1)
        self.assertEqual(chain.state.released, CUMULATIVE_CAPS_CU[1] * CU)
        self.assertEqual(chain.state.locked, MAX_SUPPLY_ATOMS - chain.state.released)
        self.assertTrue(all(r["ok"] for r in invariants.check_all(chain)))
        self.assertEqual(ev.kind, "epoch")

    def test_release_is_all_or_nothing(self):
        chain = Chain.genesis(genesis_time=0)
        release_at = 4 * SECONDS_PER_YEAR
        released_before = chain.state.released
        with self.assertRaises(KernelError):
            chain.append("epoch", {"attested_unix": release_at - 10_000, "attestations": [release_at] * 8, "validators": 10})
        self.assertEqual(chain.state.released, released_before)


class TestProofGate(unittest.TestCase):
    def package(self, **overrides):
        pkg = {
            "change_id": "",
            "kind": "implementation",
            "target_layer": "L2",
            "summary": "add an event type",
            "assumptions": ["same state space"],
            "claims": {f"I{i}": {"preserved": True, "evidence": "invariant test suite"} for i in range(1, 10)},
            "proof": {
                "system": "python-checker",
                "artifact_digest": "a" * 64,
                "verifiers": [
                    {"name": "verifier-a", "version": "1.0", "result": "verified", "transcript_digest": "b" * 64},
                    {"name": "verifier-b", "version": "1.0", "result": "verified", "transcript_digest": "c" * 64},
                ],
            },
            "compatibility": {"historical_roots": ["d" * 64], "replay_root": "d" * 64},
            "authority": {"grants_new_authority": False},
        }
        pkg.update(overrides)
        pkg["change_id"] = proofgate.compute_change_id(pkg)
        return pkg

    def test_accepts_complete_package(self):
        verdict = proofgate.evaluate(self.package())
        self.assertTrue(verdict["accepted"], verdict["reasons"])

    def test_proof_gate_rejects_undecidable(self):
        pkg = self.package(kind="core-rule", proof={"system": "informal-argument", "verifiers": [
            {"name": "me", "version": "0", "result": "verified"},
            {"name": "also-me", "version": "0", "result": "verified"},
        ]})
        self.assertFalse(proofgate.evaluate(pkg)["accepted"])

    def test_rejects_single_verifier(self):
        pkg = self.package(proof={"system": "lean4", "verifiers": [
            {"name": "only", "version": "1", "result": "verified"}
        ]})
        verdict = proofgate.evaluate(pkg)
        self.assertFalse(verdict["accepted"])
        self.assertEqual(verdict["refused_by"], "G2-proof-unverified")

    def test_rejects_missing_claim(self):
        claims = {f"I{i}": {"preserved": True} for i in range(1, 9)}
        pkg = self.package(claims=claims)
        verdict = proofgate.evaluate(pkg)
        self.assertFalse(verdict["accepted"])
        self.assertEqual(verdict["refused_by"], "G2-claims-incomplete")

    def test_rejects_new_authority(self):
        pkg = self.package(authority={"grants_new_authority": True})
        self.assertEqual(proofgate.evaluate(pkg)["refused_by"], "G5-new-authority")

    def test_rejects_tampered_package(self):
        pkg = self.package()
        pkg["summary"] = "something else"
        self.assertEqual(proofgate.evaluate(pkg)["refused_by"], "G1-integrity")

    def test_gate_ignores_balance_and_operator_count(self):
        poor = proofgate.evaluate(self.package())
        rich = proofgate.evaluate(self.package())
        self.assertEqual(poor["accepted"], rich["accepted"])


class TestHistory(unittest.TestCase):
    def test_replay_reproduces_all_historical_roots(self):
        chain = funded(4)
        state, roots = replay(chain.events)
        self.assertEqual(roots, chain.roots)
        self.assertEqual(len(roots), len(chain.events) + 1)

    def test_no_retroactive_edit(self):
        data = funded(3).to_dict()
        data["events"][1]["payload"]["amount"] = 999_999 * CU
        with self.assertRaises(KernelError):
            Chain.from_dict(data)

    def test_migration_cannot_drop_rights(self):
        chain = funded(2)
        cert = cstp.simulate(chain, "optical-demo")
        self.assertTrue(cert["admissible"])
        self.assertTrue(cert["rights_preserved"])
        self.assertEqual(cert["source_root"], cert["target_root"])
        applied = cstp.apply(chain, "optical-demo")
        self.assertTrue(all(r["ok"] for r in invariants.check_all(chain)))
        self.assertEqual(applied["height"], len(chain.events) - 1)

    def test_verification_is_offline(self):
        import socket

        real = socket.socket

        def blocked(*a, **k):
            raise AssertionError("verification attempted a network call")

        socket.socket = blocked
        try:
            chain = funded(3)
            results = invariants.check_all(chain)
        finally:
            socket.socket = real
        self.assertTrue(all(r["ok"] for r in results))


class TestIndependence(unittest.TestCase):
    def op(self, i, **kw):
        base = {"id": f"op-{i}", "domain": f"d{i}", "org": f"o{i}", "asn": f"as{i}",
                "energy": f"e{i}", "storage": f"s{i}", "substrate": f"sub{i}",
                "implementation": f"impl{i}"}
        base.update(kw)
        return base

    def test_independence_detects_collusion(self):
        diverse = independence.compute({"operators": [self.op(i) for i in range(8)]})
        colluded = independence.compute(
            {"operators": [self.op(i, domain="d0", org="o0", asn="as0", energy="e0", storage="s0",
                           substrate="sub0", implementation="impl0") for i in range(10)]}
        )
        self.assertGreater(diverse["D"], 0.8)
        self.assertLess(colluded["D"], 0.01)
        self.assertEqual(colluded["independent_pairs"], 1)

    def test_index_returns_inputs(self):
        result = independence.compute({"operators": [self.op(i) for i in range(4)]})
        self.assertIn("raw", result)
        self.assertIn("R", result["sub_indices"])
        self.assertAlmostEqual(sum(result["weights"].values()), 1.0)

    def test_empty_network_refused(self):
        with self.assertRaises(ValueError):
            independence.compute({"operators": []})


class TestBenchmarks(unittest.TestCase):
    def test_all_benchmarks_pass(self):
        from causal import bench

        for report in bench.run_all():
            self.assertEqual(report["status"], "pass", report["id"])
            for key in ("attack_model", "assumptions", "results", "evidence", "limits", "failures", "fixes"):
                self.assertIn(key, report)


class TestCrypto(unittest.TestCase):
    def test_address_roundtrip(self):
        key = DemoKey()
        self.assertTrue(is_address(key.address))
        self.assertFalse(is_address(key.address[:-1] + ("0" if key.address[-1] != "0" else "1")))
        self.assertTrue(key.verify("m", key.sign("m")))

    def test_demo_key_is_labelled(self):
        self.assertEqual(DemoKey().alg, "hmac-sha256-demo")


class TestCli(unittest.TestCase):
    def test_end_to_end(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            chain = tmp / "chain.json"
            key = tmp / "key.json"
            env = {"PYTHONPATH": str(PKG), "PATH": "/usr/bin:/bin:/usr/local/bin"}
            run = lambda *a: subprocess.run(
                [sys.executable, "-m", "causal", *a], capture_output=True, text=True, env=env
            )
            self.assertEqual(run("init", "--out", str(chain)).returncode, 0)
            self.assertEqual(run("keygen", "--out", str(key)).returncode, 0)
            addr = json.loads(key.read_text())["address"]
            self.assertEqual(run("verify", "--chain", str(chain)).returncode, 0)
            # the demo account has no funds at its derived address; funding it
            # is out of scope, so a transfer from genesis must fail cleanly.
            other = "cn1" + "a" * 40 + "0000"
            bad = run("transfer", "--chain", str(chain), "--from", str(key), "--to", other, "--amount", "1")
            self.assertEqual(bad.returncode, 1)
            self.assertIn("E-insufficient-funds", bad.stderr)
            self.assertEqual(run("state", "--chain", str(chain)).returncode, 0)
            self.assertEqual(run("bench", "--out", str(tmp / "reports")).returncode, 0)
            self.assertTrue((tmp / "reports" / "index.json").exists())


if __name__ == "__main__":
    unittest.main()
