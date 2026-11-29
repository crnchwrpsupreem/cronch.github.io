# Cronch · projects

Personal site: https://crnchwrpsupreem.github.io/

## Public portfolio

The site lists only explicitly selected public software projects. Add a project only after deciding to share it publicly, then put its GitHub repository name in the `include` list in `project-selection.json`. Private repositories, forks, archives, and templates are never listed. The GitHub repository name and optional description supply the page copy; the README and source stay on GitHub.

The homepage can refresh metadata for selected projects from GitHub and keeps a static catalog as a fallback. Deployment generates permanent `/posts/…/` pages; the `/project/?repo=NAME` route uses the same selection rules.

## Local preview and checks

Use Ruby 3.4.1, Python 3, and Node.js. Dependencies are locked in `Gemfile.lock`.

```sh
bundle install
python3 -m unittest discover -s tests
node --test tests/workshop.test.mjs
python3 tools/sync_repos.py
bundle exec jekyll build
bundle exec htmlproofer _site --disable-external
bundle exec jekyll serve
```

Serve `_site`, never the repository source. Pages Settings → Source must remain **GitHub Actions**.

## Dependencies

Jekyll and the MIT-licensed Chirpy theme are the underlying site build. The project gallery uses custom layouts.
