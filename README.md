# Hristo Bogoev

[hristo2612.github.io](https://hristo2612.github.io/) is a static site. Edit the HTML and CSS directly on `master`. There is no build step or JavaScript. The fonts and their licenses live in `assets/`.

## Preview

Run `python3 -m http.server 8000 --bind 127.0.0.1` from the repository root. Check [the homepage](http://127.0.0.1:8000/) and [the error page](http://127.0.0.1:8000/404.html) on desktop and mobile.

To validate with the Nu HTML Checker, run `vnu --also-check-css --also-check-svg index.html 404.html styles.css favicon.svg assets/arrow.svg`. Use the explicit files so Git hooks are excluded.

## GitHub Pages

Pages serves `/docs` on `deploy`. Publishing requires replacing the contents of that directory with these files from the root of the reviewed `master` revision.

- `index.html`, `404.html`, `styles.css`, `favicon.svg`
- The complete `assets/` directory, including `share.png` for link previews

Keep `docs/index.html` at the top of the published directory. It serves `/`. Remove obsolete bundles when replacing the directory. Updating `master` alone leaves the live site unchanged.
