# Pillow and Streamlit compatibility

Pillow 12.1.0 was installed through Matplotlib and Streamlit 1.54.0. Streamlit's `<13` bound excluded all fixes for the five critical records. Matplotlib is compatible with Pillow 13.0.0. Both packages remain in the core-derived profiles. The advisory register groups overlapping aliases for a distribution and version, including CVE, GHSA and PYSEC identifiers for one record. It retains every affected range and fixed version reported by the sources. [Fresh advisory register](evidence/before-register.tsv)

| Critical record | Affected pathway | Fixed in |
|---|---|---|
| CVE-2026-112393 / GHSA-332p-7hrc-92wf | Native TIFF encoding to an in-memory stream | 13.0.0 |
| CVE-2026-112398 / GHSA-5x8w-8jj5-q52h | FlashPix JPEG decoding | 13.0.0 |
| CVE-2026-112403 / GHSA-8g5g-8vmr-9782 | Native JPEG decoder | 13.0.0 |
| CVE-2026-112900 / GHSA-w889-685w-c8fh | EPS conversion through Ghostscript | 13.0.0 |
| CVE-2026-96639 / GHSA-v9pv-5gc8-w2m6 | Multi-frame image decoding and mode transitions | 13.0.0 |

Repository pages render road and overlay geometry with Plotly SVG or tile-free MapLibre. No maintained page invokes a file-upload widget, an image decoder or TIFF/EPS export. The API health route accepts no image data. Historical notebooks use Matplotlib for research plotting, which can call image tooling depending on user code and export format. Continue to use trusted local assets and review any new image input or export workflow separately.

The current isolated 12.3.0 lock reduced Pillow matches from 61 to 42, clearing 13 high and six moderate records while retaining all five critical records. Its fresh scan introduced zero matches. This supersedes the earlier 12.x scan for this decision. Pillow 13 clears the remaining matches and is therefore the primary candidate. Streamlit 1.66.1 is the first checked patch release that supports Pillow `<14` and preserves the current PyArrow and protobuf pins. Pillow provides a CPython 3.12 Intel macOS wheel for the verification host. Pillow 13 removes deprecated APIs, so the test covers the actual presentation consumers. Streamlit 1.66.1 uses its upstream Starlette/Uvicorn server. The coordinated FastAPI change allows one fixed Starlette version for both applications. New transitive requirements are `itsdangerous` and `python-multipart`, with the latter resolved at the first checked version with zero matching records. [Pillow 13 release notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html) · [Streamlit 1.66.1 distribution metadata](https://pypi.org/pypi/streamlit/1.66.1/json) · [Release and wheel evidence](evidence/selected-releases.json)

The dashboard-group environment passed all 41 targeted tests and the CLI, publication, API and dashboard smoke checks. Its comparable scan cleared both the Pillow and Starlette matches. An ordinary Matplotlib Agg plot rendered to PNG and decoded with Pillow 13.0.0. The same trusted image round-tripped through PNG, JPEG and TIFF. [Pillow 12.3.0 comparison](evidence/pillow12-summary.json) · [Streamlit Pillow bounds by release](evidence/streamlit-pillow-bounds.json) · [Independent dashboard-group verification](evidence/dashboard-check.txt) · [Image round-trip results](evidence/image-roundtrip.json) · [Browser and application results](05-scientific-and-application-verification.md)
