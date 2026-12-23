#!/usr/bin/env python3
"""Browse and manage your personal GitHub.com repositories."""
import argparse
import getpass
import json
import os
import re
import sys
from http.client import HTTPSConnection, HTTPException


class GitHub:
    def __init__(self, token):
        self.headers = {"Authorization": "Bearer " + token,
                        "Accept": "application/vnd.github+json",
                        "Content-Type": "application/json"}

    def request(self, path, method="GET", data=None):
        conn = HTTPSConnection("api.github.com", timeout=25)
        try:
            conn.request(method, path, json.dumps(data) if data else None, self.headers)
            response = conn.getresponse()
            raw = response.read()
            if not 200 <= response.status < 300:
                hint = {401: "Check your token.", 403: "Check permissions and rate limits.",
                        404: "Check repository access."}.get(response.status, "")
                try:
                    message = json.loads(raw)["message"]
                except (ValueError, KeyError, TypeError):
                    message = response.reason
                raise RuntimeError(f"GitHub {response.status}: {message!r} {hint}")
            return json.loads(raw) if raw else None
        finally:
            conn.close()

    def repositories(self):
        repos = []
        page = 1
        while True:
            batch = self.request(f"/user/repos?affiliation=owner&sort=full_name&per_page=100&page={page}")
            repos.extend(batch)
            if len(batch) < 100:
                return repos
            page += 1


def manage(api, repo):
    name = repo["full_name"]
    print(f"\n{name} · {repo['visibility']} · {repo['html_url']}")
    if repo["archived"]:
        choices = {"unarchive": {"archived": False}}
    else:
        visibility = "public" if repo["private"] else "private"
        choices = {"archive": {"archived": True}, visibility: {"private": visibility == "private"},
                   "rename": {}}
    choices["delete"] = None
    action = input(" / ".join(choices) + " / back > ").strip().lower()
    if action not in choices:
        return False
    change = choices[action]
    label = f"{action.upper()} {name}"
    if action == "rename":
        new = input("New repository name > ").strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", new) or new in (".", ".."):
            print("Invalid name. Use 1–100 letters, digits, dots, underscores or hyphens.")
            return False
        change["name"] = new
        label += f" to {new}"
    warnings = {"delete": "This can permanently remove code, issues and settings.",
                "public": "Anyone will be able to read the repository and its history.",
                "private": "Public forks may remain public. Pages and collaborator access may change.",
                "archive": "The repository will become read-only."}
    if action in warnings:
        print(warnings[action])
    if action in ("public", "delete"):
        confirmed = input(f"Type '{label}' to confirm > ") == label
    else:
        confirmed = input(f"{label}? [y/N] > ").strip().lower() == "y"
    if not confirmed:
        print("Cancelled.")
        return False
    path = "/repos/" + name
    current = api.request(path)
    if any(current[k] != repo[k] for k in ("id", "full_name", "archived", "visibility")):
        raise RuntimeError("Repository changed. Refresh and select again.")
    result = api.request(path, "DELETE" if action == "delete" else "PATCH", change)
    if action == "delete":
        print("Deleted", name)
    else:
        print("Updated", result["html_url"])
    return True


def browse(api):
    query, page, size = "", 0, 12
    repos = api.repositories()
    while True:
        matches = [r for r in repos if query in r["full_name"].lower()]
        pages = max(1, (len(matches) + size - 1) // size)
        page = min(page, pages - 1)
        rows = matches[page * size:(page + 1) * size]
        print(f"\n{len(matches)} repositories · page {page + 1}/{pages} · filter {query or 'all'}")
        for i, repo in enumerate(rows, 1):
            status = " · archived" if repo["archived"] else ""
            print(f"{i:2}  {repo['full_name']}  {repo['visibility']}{status}")
        cmd = input("Number · /search · / clear · n next · p previous · r refresh · q quit > ").strip().lower()
        if cmd == "q":
            return
        if cmd.startswith("/"):
            query, page = cmd[1:].strip(), 0
        elif cmd == "n":
            page = min(page + 1, pages - 1)
        elif cmd == "p":
            page = max(0, page - 1)
        elif cmd == "r":
            repos = api.repositories()
        elif cmd in map(str, range(1, len(rows) + 1)):
            try:
                changed = manage(api, rows[int(cmd) - 1])
            except RuntimeError as error:
                print(error)
                continue
            if changed:
                repos = api.repositories()


def main():
    argparse.ArgumentParser(description=__doc__, epilog="Set GH_TOKEN or GITHUB_TOKEN, or enter a personal access token when prompted.").parse_args()
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if not token and sys.stdin.isatty():
        token = getpass.getpass("GitHub personal access token (hidden) > ").strip()
    if not token:
        sys.exit("A GitHub token is required.")
    api = GitHub(token)
    print("Signed in as", api.request("/user")["login"])
    browse(api)


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print()
    except (OSError, HTTPException, RuntimeError, ValueError) as error:
        sys.exit(f"{error} Check GitHub before retrying any interrupted change.")
