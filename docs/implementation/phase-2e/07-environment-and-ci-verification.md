# Environment and CI verification

The verification host is Intel macOS 12.7.6 with CPython 3.12.16 and uv 0.13.12. Candidate installation uses the locked project and a separate virtual environment per profile. Run source-checkout commands in trusted local directories.

| Profile | Locked command |
|---|---|
| Core simulation and artifact processing | `uv sync --locked --python 3.12.16` |
| Geospatial reconstruction | `uv sync --locked --python 3.12.16 --extra geo` |
| Dashboard | `uv sync --locked --python 3.12.16 --extra dashboard` |
| API | `uv sync --locked --python 3.12.16 --extra api` |
| Developer | `uv sync --locked --python 3.12.16 --extra dev` |
| Notebook libraries | `uv sync --locked --python 3.12.16 --extra geo --extra viz` |
| Local CI | `uv sync --locked --python 3.12.16 --extra dev --extra dashboard --extra api` |
| Extended analytical suite | Add `--extra geo` to the local CI profile |

All listed profiles installed from the same lock in isolated environments and passed `uv pip check`. Intel macOS uses the previously verified pyproj 3.7.2 build with PROJ 9.9.0, its matching `proj.db`, and the applicable `PROJ_DIR` and `PROJ_DATA` settings. The native check resolved EPSG:4326 and reported libxml2 2.14.6 from lxml 6.1.0. Both offline graph builds exercised the geospatial stack. Candidate PyArrow and lxml provided Intel wheels, so these upgrades introduced no new native build requirements on the tested host. The notebook profile covers the installed research libraries. A fully locked Jupyter execution remains outside this profile. [Verified native prerequisites](../phase-2c/04-environment-and-dependencies.md) · [Candidate release metadata](evidence/candidate-releases.json) · [Profile installation trace](evidence/final-profiles.txt) · [Native runtime trace](evidence/native-profile.txt)

The current workflow uses Ubuntu 24.04 and pinned CPython 3.12.16. Linux and Intel macOS markers were evaluated for all advisory profiles. Compatible Linux wheel metadata was reviewed for the selected native fixes. The 114-distribution CI profile, workflow syntax, fast tests and smoke command were checked locally. Remote Ubuntu execution, Apple Silicon, native Windows and WSL remain unverified. [CI workflow](../../../.github/workflows/ci.yml) · [Local CI-equivalent trace](evidence/final-ci.txt)
