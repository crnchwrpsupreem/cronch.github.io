# Cronch — projects

Personal project site hosted at https://crnchwrpsupreem.github.io/ using Jekyll and Chirpy.

## Automatic project pages

The Build and Deploy workflow reads public, non-archived, non-fork repositories owned by `crnchwrpsupreem`, generates project pages, builds Jekyll, checks local links, and deploys the resulting site in one run. Private repositories are excluded, and no personal access token is required.

Each generated page contains the repository description and a link to its files and README. Edit a repository's description to update its summary. Add screenshots, build notes, and instructions to that repository's README. Rich README/PCB-render imports are a future extension; they are not implemented here.

To hide an otherwise public project, add its repository name to `exclude` in `project-selection.json`. Archiving or deleting a repository also removes its generated page on the next successful build. Generated posts are marked `generated_from_github: true`; write original articles in separate unmarked files so the generator leaves them alone.

The workflow runs on site changes, manually, and daily at 06:17 UTC. GitHub disables scheduled workflows after 60 days of inactivity in a public repository, so a daily schedule alone is not a permanent unattended guarantee. After pushing project updates, publish immediately with:

```sh
gh workflow run pages-deploy.yml --repo crnchwrpsupreem/crnchwrpsupreem.github.io
```

A `repository_dispatch` event named `project-updated` is also supported for a future cross-repository GitHub App integration. That integration is not configured by this repository.

## Local preview

Use Ruby 3.4.1 and Python 3. Dependencies are locked in `Gemfile.lock`.

```sh
bundle install
python3 -m unittest discover -s tests
python3 tools/sync_repos.py
bundle exec jekyll serve
```

Open http://127.0.0.1:4000. Never serve the repository source folder directly as the public website; publish `_site` after building.

## GitHub Pages configuration

Repository Settings → Pages → Source must be **GitHub Actions**. Branch publishing previously served the raw Jekyll index instead of the built website. The former separate sync workflow has been replaced: bot commits did not trigger the downstream deployment workflow.

## License

The site uses the MIT-licensed Chirpy starter and theme. See `LICENSE`.
