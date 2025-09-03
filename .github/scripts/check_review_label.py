import argparse
import json
import os
import sys
import urllib.request


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--pr", required=True)
    ap.add_argument("--label", required=True)
    args = ap.parse_args()

    url = (
        f"https://api.github.com/repos/{args.owner}/{args.repo}/issues/{args.pr}/labels"
    )
    req = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN','')}"}
    )
    with urllib.request.urlopen(req) as resp:
        labels = json.loads(resp.read().decode())

    names = [l["name"] for l in labels]
    if args.label not in names:
        print(f"Missing required label: {args.label}")
        sys.exit(1)


if __name__ == "__main__":
    main()
