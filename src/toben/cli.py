"""The `toben` command."""

import argparse
import json
import sys


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="toben", description="Pick the cheapest model that can do the job."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_route = sub.add_parser("route", help="route one message and print the tier and model")
    p_route.add_argument("message")
    p_route.add_argument("--json", action="store_true", help="print the full result as JSON")

    sub.add_parser("download", help="download the model now (~285 MB, once)")
    sub.add_parser("where", help="show where the model and the config live")
    sub.add_parser("serve-stdio", help="run as a router process for the Claude Code mod")

    args = parser.parse_args(argv)

    if args.cmd == "serve-stdio":
        from toben.serve import serve

        return serve()

    if args.cmd == "where":
        from toben.config import config_path
        from toben.weights import is_downloaded, model_dir

        state = "downloaded" if is_downloaded() else "not downloaded yet"
        print(f"model:  {model_dir()}  ({state})")
        print(f"config: {config_path()}")
        return 0

    if args.cmd == "download":
        from toben.weights import ensure_weights

        folder = ensure_weights(on_progress=print)
        print(f"model ready in {folder}")
        return 0

    if args.cmd == "route":
        from toben.router import Router

        try:
            result = Router().route(args.message)
        except ValueError as e:
            print(f"toben: {e}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
        else:
            print(f"tier {result.tier} -> {result.model} ({result.confidence:.0%} confident)")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
