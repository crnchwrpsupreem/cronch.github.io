# Cronch — projects

Personal site: https://crnchwrpsupreem.github.io/

## Make something → push → project page

Choose a starter: [Hardware / KiCad](https://github.com/crnchwrpsupreem/kicad-project-template/generate) or [Software](https://github.com/crnchwrpsupreem/software-project-template/generate). These are GitHub repository templates; choose **Use this template → Create a new repository**, use only the default branch, and make the project public when you want it on the site. Software repositories need no publishing workflow for their listing; running apps still need their own hosting and build setup.

For a new hardware project, [use the KiCad project template](https://github.com/crnchwrpsupreem/kicad-project-template/generate), save your KiCad project into that repository, and push. Public projects appear on the site automatically. The optional GitHub repository description supplies the page's short description; leave it empty to omit the text. No captions, release tags, or revision fields are required.

Every push builds manufacturing files and previews. Default-branch pushes update the public site's downloads and views after the build finishes (GitHub's asset cache can add a few minutes). Other branches produce downloadable Actions artifacts without replacing the public page. No orders are submitted.

Each populated board gets:

- A rotatable GLB model, with available footprint component models, plus front/back/angled renders.
- Schematic sheets and a PDF, when the matching `.kicad_sch` file is present.
- A JLCPCB package containing the Gerber/drill ZIP, BOM, and placement CSV, also available individually.

Multiple boards are detected automatically; empty board placeholders and KiCad backup folders are skipped. The README stays on GitHub. Private repositories, forks, archives, and templates are excluded from the site.

## Project workflow

Existing hardware repositories call `.github/workflows/hardware-assets.yml` in this repository. New projects inherit the same caller from the template. The shared workflow installs KiCad 10 from its official stable Ubuntu PPA and uses a pinned Fabrication Toolkit commit. Standard 3D models are installed on the runner. Keep custom footprint models inside your project with project-relative paths so another computer can find them.

Exports run in a disposable copy. Your committed board is not rewritten by zone filling or model-path compatibility fixes. Existing Fabrication Toolkit options are honored where applicable. Outputs publish to the generated `project-assets` branch, which keeps the newest and previous snapshot rather than growing an unbounded history of binary exports. Do not put source work on that branch. Failed exports leave the previous successful publication in place.

The website reads each public repository's manifest and downloads directly from GitHub. No cross-repository secret or personal access token is needed. The homepage refreshes its public repository list from GitHub; new repositories can open immediately at `/project/?repo=REPOSITORY_NAME`. A nightly Jekyll build also produces permanent `/posts/.../` pages and a fallback catalog. GitHub may disable scheduled jobs after inactivity, but existing project exports and the live catalog do not depend on that schedule.

To hide a public project, add its name to `project-selection.json` and push the site. Generated posts are marked `generated_from_github: true`; authored posts are preserved.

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

Jekyll and the MIT-licensed Chirpy theme remain the underlying site build. The project gallery and viewer use custom layouts. Interactive 3D uses the vendored Apache-2.0-licensed Google model-viewer 4.3.1; its license is in `assets/workshop/MODEL-VIEWER-LICENSE.txt`.
