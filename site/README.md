# The public site

> How https://bash-365.github.io/bashos/ is made: a front page, and the repository's own documents rendered by MkDocs.

```bash
make site-serve      # preview on http://127.0.0.1:8001/bashos/
make site            # what the site workflow runs; a broken link or anchor fails it
```

The preview shows the documents as they were when it started. After a change to one, start it again.

## Layout

| Path | What it is |
| --- | --- |
| `build.py` | Copies the documents in `PAGES` into `_src/`, points their links at each other or at GitHub, and makes the lists of commands and labs from their sources |
| `mkdocs.yml` | The theme's settings, and the navigation |
| `pages/` | The few pages written for the site: the front page's settings, Get started, and the frames of the two lists |
| `theme/` | Changes to Material for MkDocs: the front page, the head of a page, its links to GitHub, and the page for a wrong address |
| `assets/` | The styles, in the colours of `bashos gui`, and `og.png`, the picture for link previews: the top of the front page at 1200 × 630, without its menu and buttons |
| `_src/`, `_out/` | Not in git: the staged pages, and the site |

## Changing it

- **A document** is changed where it lives, not here. The site follows on the next push to `main`.
- **A new page** needs a line in `PAGES`, and one in the navigation. Its document opens with one H1 and a `>` summary, which becomes the description for search engines.
- **What stays off the site:** drafts, decision records, plans, and anything about the maintainer's own machines. `LEFT_OUT` in `build.py` drops single sections. A link to something that is not on the site leads to GitHub.
- **Nothing is loaded from elsewhere:** no fonts, no analytics, no requests to other servers. The feedback button opens a prefilled GitHub issue, and sends nothing before that.

The workflow `.github/workflows/site.yml` builds each pull request and publishes `main`. Why it is made this way: [ADR 0008](../docs/adr/0008-public-site.md).
