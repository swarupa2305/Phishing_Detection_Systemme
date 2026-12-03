"""Command line interface."""
import argparse
import json

from src.blockchain import Blockchain
from src.config import CHAIN_PATH
from src.service import PhishingService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("scan", help="check a URL").add_argument("url")
    sub.add_parser("report", help="report a URL as phishing").add_argument("url")
    sub.add_parser("chain", help="print the ledger")
    sub.add_parser("verify", help="check ledger integrity")
    args = parser.parse_args()

    try:
        if args.command == "chain":
            print(json.dumps(Blockchain(CHAIN_PATH).chain, indent=2))
        elif args.command == "verify":
            ok, message = Blockchain(CHAIN_PATH).validate()
            print(message)
            raise SystemExit(0 if ok else 1)
        elif args.command == "report":
            block = PhishingService().report(args.url)
            print(f"Report recorded in block {block['index']}")
        else:
            r = PhishingService().scan(args.url)
            print(f"URL      : {r['url']}")
            print(f"Verdict  : {r['verdict']}")
            print(f"Score    : {r['score']:.1%} phishing (model: {r['model']})")
            for reason in r["reasons"]:
                print(f"  - {reason}")
            print(f"Reports  : {r['community_reports']}")
            state = "new" if r["new_block"] else "existing"
            print(f"Block    : #{r['block_index']} ({state}) {r['block_hash']}")
    except (ValueError, RuntimeError, FileNotFoundError) as exc:
        raise SystemExit(f"Error: {exc}")


if __name__ == "__main__":
    main()
