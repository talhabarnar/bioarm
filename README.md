# BioArm

**Does your bioinformatics tool run natively on Apple Silicon?**

BioArm checks every [Bioconda](https://bioconda.github.io/) package against the `osx-arm64` platform and tells you, in one table, whether you can `conda install` it natively on an M-series Mac, whether it needs Rosetta, or whether it is Linux only.

Most "will it work on my Mac?" tables only look at the package itself. BioArm also checks **dependencies**: a platform-independent (`noarch`) package still fails to install if one of its dependencies has no ARM build. Those packages are marked **Blocked**, together with the missing dependency.

**Live site:** https://talhabarnar.github.io/bioarm/ · updated every week

## Statuses

| Status | Meaning | What to do |
|---|---|---|
| Native | Newest version has an `osx-arm64` build | `conda install` as usual |
| Noarch | Platform-independent, all dependencies available on ARM | `conda install` as usual |
| Blocked | Noarch, but a dependency has no ARM or noarch build | Use Rosetta or Docker, or help add the missing build |
| Older ARM build | ARM build exists, but not for the newest version | Pin the ARM version, or help update the recipe |
| Rosetta | Intel macOS build only | `CONDA_SUBDIR=osx-64 conda create ...` |
| Linux only | No macOS build at all | Docker or a Linux VM |

Dependencies are checked against both Bioconda and conda-forge, by package name.

## Most wanted ARM builds

The site lists the packages that block the most others. In the first run, `bioconductor-oligo` alone blocked 179 packages. If you maintain a recipe, adding `osx-arm64` to it is often a one-line change in `meta.yaml`:

```yaml
extra:
  additional-platforms:
    - osx-arm64
```

## Run it yourself

```sh
python3 scripts/build_data.py data site/data.json   # downloads indexes into data/
python3 -m http.server -d site                       # open http://localhost:8000
```

No dependencies beyond the Python standard library. The first run downloads roughly 80 MB of package indexes.

## How it updates

A GitHub Action (`.github/workflows/update.yml`) rebuilds the table every Monday and publishes it to GitHub Pages. To enable it on your fork: **Settings → Pages → Source: GitHub Actions**.

## Limitations

- Checks are by package name, not version constraint. A package marked Noarch can still fail if it pins an old dependency version that has no ARM build.
- "Native" means a build exists, not that every feature was tested on a Mac. Real install-and-run tests on Apple Silicon are planned.

## Disclaimer

BioArm is an informational tool. The status shown for each package is derived automatically from public package indexes and may be incomplete, outdated or wrong. It is not a guarantee that any package will install or work on your computer.

Installing and running software, including anything suggested here (Rosetta, Docker, `CONDA_SUBDIR=osx-64` and so on), is entirely at your own risk. Always check the package's own documentation and back up your data before changing your system. The authors and contributors accept no responsibility for any damage, data loss, failed installs or other problems that result from using this site, its data or its code.

## License

MIT. The software is provided "as is", without warranty of any kind; see [LICENSE](LICENSE) for the full terms, including the limitation of liability. Not affiliated with Bioconda or conda-forge.
