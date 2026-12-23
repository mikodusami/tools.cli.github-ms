# GitHub MS

Manage personal repositories you own on GitHub.com. Requires Python 3.9+ and uses only the standard library.

1. [Create a fine-grained personal access token](https://github.com/settings/personal-access-tokens/new). Choose your personal account as resource owner, set an expiration and select the repositories you want to manage. Under repository permissions grant **Administration → Read and write** for changes. Metadata read access supports browsing. GitHub may list public repositories outside your write access.
2. Run `./github_ms.py` or `python3 github_ms.py` in this directory.
3. Paste your token at the hidden prompt. The app also accepts an existing `GH_TOKEN` or `GITHUB_TOKEN`, in that order. It does not save credentials. Check the displayed account before making changes.

Use `/demo` to filter by name, `/` to clear, `n` and `p` to page, `r` to refresh and `q` to quit. Enter a row number and type the action shown. Archived repositories must be unarchived before renaming or switching visibility.

Publishing exposes the full repository history. Deletion can be permanent. Both require typing the displayed action and full owner/name exactly. Other changes require an explicit y. Local clones and remotes are unchanged.

Run offline tests with `python3 -m unittest -v`. See [GitHub repository API permissions](https://docs.github.com/en/rest/repos/repos).
