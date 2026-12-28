# The public site

> How https://bash-365.github.io/bashos/ is made: a front page, and the repository's own documents rendered by MkDocs.

```bash
make site-serve      # preview on http://127.0.0.1:8001/bashos/
make site            # what the site workflow runs; a broken link or anchor fails it
```

The preview shows the documents as they were when it started. After a change to one, start it again. It leaves out the LPIC-1 course.

## Layout

| Path | What it is |
| --- | --- |
| `build.py` | Copies the documents in `PAGES` into `_src/`, points their links at each other or at GitHub, makes the list of commands from its source, and adds the LPIC-1 course |
| `mkdocs.yml` | The theme's settings, and the navigation |
| `pages/` | The few pages written for the site: the front page's settings, Get started, and the frame of the list of commands |
| `theme/` | Changes to Material for MkDocs: the front page, the head of a page, its links to GitHub, and the page for a wrong address |
| `assets/` | The styles, in the colours of `bashos gui`, and `og.png`, the picture for link previews: the top of the front page at 1200 × 630, without its menu and buttons |
| `_src/`, `_out/` | Not in git: the staged pages, and the site |

## Changing it

- **A document** is changed where it lives, not here. The site follows on the next push to `main`.
- **A new page** needs a line in `PAGES`, and one in the navigation. Its document opens with one H1 and a `>` summary, which becomes the description for search engines.
- **What stays off the site:** drafts, decision records, plans, and anything about the maintainer's own machines. `LEFT_OUT` in `build.py` drops single sections. A link to something that is not on the site leads to GitHub.
- **Nothing is loaded from elsewhere:** no fonts, no analytics, no requests to other servers. The feedback button opens a prefilled GitHub issue, and sends nothing before that.

## The LPIC-1 course

`lpic-1/` on the site is a site of its own, with practice, exams and progress. [`lpic-1/tools/site`](../lpic-1/tools/site) makes it with a pinned release of [study](https://github.com/bash-365/study), and needs Node 22 or later, but no npm. `build.py` puts it in place, checks each address in it that the other pages link to, and leaves a redirect where the notes used to be. To see it alone:

```bash
lpic-1/tools/site /tmp/lpic-1 && python3 -m http.server -d /tmp/lpic-1 -b 127.0.0.1 8002
```

Why it is made this way: [ADR 0011](../docs/adr/0011-the-course-on-a-shared-platform.md).

The workflow `.github/workflows/site.yml` builds each pull request and publishes `main`. Why it is made this way: [ADR 0008](../docs/adr/0008-public-site.md).
