"""Command-line interface. Contract: specs/13-cli-reference.md."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from . import bench, cstp, independence, invariants, proofgate
from .canonical import hash_value
from .chain import Chain
from .constants import CU, GENESIS_ID, PROTOCOL_ID
from .crypto import DemoKey, is_address
from .kernel import KernelError

NOTICE = "reference build: not for production; see SECURITY.md"


def _load(path: str) -> Chain:
    return Chain.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def _save(chain: Chain, path: str) -> None:
    Path(path).write_text(json.dumps(chain.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _cu_to_atoms(text: str) -> int:
    try:
        value = Decimal(str(text))
    except InvalidOperation as exc:
        raise SystemExit(f"usage: invalid amount {text!r}") from exc
    atoms = value * CU
    if atoms != atoms.to_integral_value():
        raise SystemExit("usage: amount has more than 8 decimal places")
    return int(atoms)


def _print(obj: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(obj, indent=2, sort_keys=True))
    else:
        print(obj)


# ---------------------------------------------------------------------------


def cmd_digest(args) -> int:
    print(f"protocol_id  sha256:{PROTOCOL_ID}")
    print(f"genesis_id   sha256:{GENESIS_ID}")
    return 0


def cmd_init(args) -> int:
    funding: list[tuple[str, int]] = []
    for item in args.fund or []:
        if "=" not in item:
            raise SystemExit("usage: --fund expects ADDRESS=AMOUNT")
        addr, amount = item.split("=", 1)
        if not is_address(addr):
            raise SystemExit(f"usage: invalid address {addr!r}")
        funding.append((addr, _cu_to_atoms(amount)))
    chain = Chain.genesis(
        genesis_time=args.genesis_time, substrate=args.substrate, funding=funding
    )
    _save(chain, args.out)
    print(f"genesis written to {args.out}")
    print(f"protocol_id sha256:{PROTOCOL_ID}")
    return 0


def cmd_keygen(args) -> int:
    key = DemoKey()
    Path(args.out).write_text(json.dumps(key.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"address {key.address}")
    print("warning: DEMONSTRATION KEY, not secure; see SECURITY.md")
    return 0


def cmd_transfer(args) -> int:
    chain = _load(args.chain)
    key = DemoKey.from_dict(json.loads(Path(args.from_key).read_text(encoding="utf-8")))
    amount = _cu_to_atoms(args.amount)
    nonce = chain.state.nonces.get(key.address, 0)
    try:
        chain.append(
            "transfer",
            {
                "sender": key.address,
                "recipient": args.to,
                "amount": amount,
                "gas": args.gas,
                "nonce": nonce,
            },
        )
    except KernelError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    _save(chain, args.chain)
    print(f"height {len(chain.events) - 1} accepted")
    print(f"state_root {chain.state.state_root()}")
    return 0


def cmd_epoch(args) -> int:
    chain = _load(args.chain)
    attestations = [int(x) for x in args.attestations.split(",") if x.strip()]
    try:
        chain.append(
            "epoch",
            {
                "attested_unix": args.attested_unix,
                "attestations": attestations,
                "validators": args.validators,
            },
        )
    except KernelError as exc:
        print(str(exc), file=sys.stderr)
        return 3
    _save(chain, args.chain)
    print(f"epoch {chain.state.epoch} released={chain.state.released} locked={chain.state.locked}")
    return 0


def cmd_state(args) -> int:
    chain = _load(args.chain)
    s = chain.state
    if args.json:
        _print(s.to_dict(), True)
        return 0
    print(f"height      {len(chain.events)}")
    print(f"epoch       {s.epoch}")
    print(f"released    {s.released / CU:,.0f} CU")
    print(f"locked      {s.locked / CU:,.0f} CU")
    print(f"escrow      {s.escrow / CU:,.8f} CU")
    print(f"base_fee    {s.base_fee} atoms/gas")
    print(f"substrate   {s.substrate}")
    print(f"state_root  {s.state_root()}")
    print("accounts:")
    for addr, bal in sorted(s.accounts.items(), key=lambda kv: -kv[1])[:10]:
        print(f"  {addr}  {bal / CU:,.8f}")
    return 0


def cmd_verify(args) -> int:
    chain = _load(args.chain)
    results = invariants.check_all(chain)
    valid = all(r["ok"] for r in results)
    warnings = []
    if any(c.get("kind") == "implementation" for c in chain.state.changes):
        pass
    if chain.to_dict()["substrate"].startswith("reference"):
        warnings.append("demo-cryptography: reference build uses the HMAC demonstrator")
    out = {
        "valid": valid,
        "protocol_id": f"sha256:{PROTOCOL_ID}",
        "genesis_id": f"sha256:{GENESIS_ID}",
        "height": len(chain.events),
        "state_root": chain.state.state_root(),
        "released_atoms": chain.state.released,
        "locked_atoms": chain.state.locked,
        "invariants": results,
        "warnings": warnings,
        "errors": [r["detail"] for r in results if not r["ok"]],
    }
    if args.json:
        _print(out, True)
    else:
        print("valid" if valid else "INVALID")
        for r in results:
            print(f"  {r['id']} {'ok ' if r['ok'] else 'FAIL'} {r['detail']}")
    return 0 if valid else 1


def cmd_change(args) -> int:
    package = json.loads(Path(args.package).read_text(encoding="utf-8"))
    chain = _load(args.chain) if args.chain else None
    verdict = proofgate.admit(chain, package) if chain is not None else proofgate.evaluate(package)
    if args.json:
        _print(verdict, True)
    else:
        print("accepted" if verdict["accepted"] else f"refused: {verdict['refused_by']}")
        for reason in verdict["reasons"]:
            print(f"  {reason}")
    if chain is not None and verdict["accepted"]:
        _save(chain, args.chain)
    return 0 if verdict["accepted"] else 3


def cmd_migrate(args) -> int:
    chain = _load(args.chain)
    cert = cstp.simulate(chain, args.to)
    if cert["admissible"]:
        cert = cstp.apply(chain, args.to)
        _save(chain, args.chain)
    target = args.out or args.chain.replace(".json", "") + f".{args.to}.cert.json"
    Path(target).write_text(json.dumps(cert, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"certificate {cert['certificate_id']} -> {target}")
    if not cert["admissible"]:
        print(f"refused: {cert['refused_by']}", file=sys.stderr)
        return 3
    print(f"admissible: state root preserved ({cert['target_root']})")
    return 0


def cmd_independence(args) -> int:
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    result = independence.compute(config)
    verdict = independence.threshold_check(result, 0.60)
    if args.json:
        _print({**result, **verdict}, True)
    else:
        print(f"D(N) = {result['D']}")
        for dim, value in result["sub_indices"].items():
            print(f"  {dim}  {value}")
        print(verdict["statement"])
    return 0 if verdict["passes"] else 3


def _markdown(report: dict[str, Any]) -> str:
    lines = [f"# {report['id']} — {report['title']}", "", f"**Status:** {report['status']}", ""]
    lines += ["## Attack model", "", report["attack_model"], "", "## Assumptions", ""]
    lines += [f"- {a}" for a in report["assumptions"]]
    lines += ["", "## Results", "", "```json", json.dumps(report["results"], indent=2, sort_keys=True), "```"]
    lines += ["", "## Evidence", "", "```json", json.dumps(report["evidence"], indent=2, sort_keys=True), "```"]
    lines += ["", "## Limits", ""] + [f"- {x}" for x in report["limits"]]
    lines += ["", "## Failures discovered", ""] + ([f"- {x}" for x in report["failures"]] or ["- none"])
    lines += ["", "## Proposed fixes", ""] + [f"- {x}" for x in report["fixes"]]
    return "\n".join(lines) + "\n"


def cmd_bench(args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    reports = bench.run_all()
    index = []
    for report in reports:
        name = f"{report['id'].lower()}-{report['title'].lower().replace(' ', '-')}"
        (out / f"{name}.json").write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        (out / f"{name}.md").write_text(_markdown(report), encoding="utf-8")
        index.append({"id": report["id"], "title": report["title"], "status": report["status"], "file": f"{name}.md"})
    (out / "index.json").write_text(json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.json:
        _print(index, True)
    else:
        for row in index:
            print(f"{row['id']} {row['status']:4} {row['title']}")
        print(f"reports written to {out}")
    return 0 if all(r["status"] == "pass" for r in reports) else 1


# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="causal", description="Causal Network v1.0 reference CLI")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--quiet", action="store_true")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("digest", help="print protocol and genesis identifiers").set_defaults(func=cmd_digest)

    q = sub.add_parser("init", help="create a genesis chain file")
    q.add_argument("--out", required=True)
    q.add_argument("--genesis-time", type=int, default=0)
    q.add_argument("--substrate", default="reference-python")
    q.add_argument(
        "--fund",
        action="append",
        metavar="ADDRESS=AMOUNT",
        help="experimental: move CU from the contributors bucket at genesis (local chains only)",
    )
    q.set_defaults(func=cmd_init)

    q = sub.add_parser("keygen", help="create a demonstration keypair")
    q.add_argument("--out", required=True)
    q.set_defaults(func=cmd_keygen)

    q = sub.add_parser("transfer", help="append a transfer event")
    q.add_argument("--chain", required=True)
    q.add_argument("--from", dest="from_key", required=True)
    q.add_argument("--to", required=True)
    q.add_argument("--amount", required=True, help="amount in CU")
    q.add_argument("--gas", type=int, default=0)
    q.set_defaults(func=cmd_transfer)

    q = sub.add_parser("epoch", help="attempt a release-epoch advance")
    q.add_argument("--chain", required=True)
    q.add_argument("--attested-unix", type=int, required=True)
    q.add_argument("--attestations", required=True, help="comma-separated unix timestamps")
    q.add_argument("--validators", type=int, required=True)
    q.set_defaults(func=cmd_epoch)

    q = sub.add_parser("state", help="print the current state")
    q.add_argument("--chain", required=True)
    q.set_defaults(func=cmd_state)

    q = sub.add_parser("verify", help="replay the chain and check all nine invariants")
    q.add_argument("--chain", required=True)
    q.set_defaults(func=cmd_verify)

    q = sub.add_parser("change", help="evaluate a change package at the proof gate")
    q.add_argument("--package", required=True)
    q.add_argument("--chain")
    q.set_defaults(func=cmd_change)

    q = sub.add_parser("migrate", help="simulate a substrate transition")
    q.add_argument("--chain", required=True)
    q.add_argument("--to", required=True)
    q.add_argument("--out")
    q.set_defaults(func=cmd_migrate)

    q = sub.add_parser("independence", help="compute the Causal Independence Index")
    q.add_argument("--config", required=True)
    q.set_defaults(func=cmd_independence)

    q = sub.add_parser("bench", help="run the eight survival benchmarks")
    q.add_argument("--out", required=True)
    q.set_defaults(func=cmd_bench)

    # The contract also allows the global flags after the subcommand
    # (`causal verify --chain f --json`), so every subparser accepts them too.
    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true", default=argparse.SUPPRESS, dest="json")
        sp.add_argument("--quiet", action="store_true", default=argparse.SUPPRESS, dest="quiet")

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.quiet:
        print(NOTICE, file=sys.stderr)
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(f"usage: file not found: {exc.filename}", file=sys.stderr)
        return 2
    except KernelError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
