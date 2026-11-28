# Trendlyzer final project
Group 7 · Version 0.1.0 · Python 3.10+

## Open these first
1. **project/trendlyzer/README.md** contains the package overview, installation, example, contributors, OOP design and build instructions. This folder corresponds to the existing GCLIFE/trendlyzer/ directory. Copy its contents there when updating the repository.
2. **submission/reports/** contains one PDF and one editable Word copy for each phase. The five PDF reports are each one page. Use the Word copies to record subsequent team decisions, review and deployment.
3. **submission/evaluations/** contains five fillable PDF packets. Each phase has one individually named page per evaluator and four teammate rows per page. Each person completes their own page. Enter the four ratings and their total, then sign and date. Keep completed evaluations in the course submission channel.
4. **submission/presentation/Trendlyzer.pptx** includes speaker notes. Rehearse with Speaker_script.md and reserve time to show the demo and test output. The PDF is an alternative presentation format.
5. **release/** holds the locally built source archive and wheel. **submission/evidence/** holds actual test and demo output, the clean-install result, and a crop of the team-supplied GitHub upload screenshot.

## Rubric evidence

| Criterion | Points | Evidence and status |
| --- | ---: | --- |
| OOP concepts | 25 | Ten classes. TimeSeries exposes immutable data through accessors and supports length, indexing, representation and equality. Children override analyze() and smooth(). AnalysisPipeline contains its series, analyzers and smoother. See the diagram in Report 1 and project README. |
| Functionality | 20 | Eight passing test methods and two reproducible café scenarios. The same wheel imports in a separate environment. |
| Documentation | 15 | Package README, docstrings, version, license, setup files, demo and five phase narratives. |
| GitHub collaboration | 15 | Screenshot records upload commit 8a1da88. Confirm public visibility and collaborator acceptance; add actual branches, reviewed PRs and final commit links to Report 4. |
| PyPI publication | 15 | Distributions built locally. The release owner must verify the name, upload to TestPyPI and PyPI, and save the public installation evidence. |
| Creativity and usefulness | 10 | Time-aligned moving averages, interpretable trend slopes and timestamped high or low anomalies let a user investigate a practical sales question. |

## Suggested division of work
Harry M. Sumoroy coordinates integration and submission. Proposed assignments for approval: Advincula reviews the data container, Apidol reviews smoothing and statistics, Bautista reviews trend and anomaly detection, and Ranara handles testing and release. These assignments and speaker names are suggestions. Record contributions after each member has made and reviewed their changes.

## Release handoff for the leader
Current project location from the supplied screenshot: https://github.com/tekinashi-prog/GCLIFE/tree/main/trendlyzer

1. Confirm the actual distribution name on both indexes. If it changes, update pyproject.toml and the installation examples; rebuild the archive and wheel.
2. In the directory containing setup.py, run the demo and tests. From a clean copy of that directory build with the assignment command below. Run one line at a time.

~~~bat
python -m pip install setuptools wheel twine
python -m unittest discover -s tests -v
python demo.py
python setup.py sdist bdist_wheel
python -m twine check dist/*
python -m twine upload --repository testpypi dist/*
~~~

3. Outside the checkout, install from TestPyPI in a fresh virtual environment. These commands use Windows Command Prompt and the proposed name.

~~~bat
cd /d %TEMP%
py -m venv trend-stage-010
trend-stage-010\Scripts\python -m pip install --index-url https://test.pypi.org/simple/ --no-deps trendlyzer==0.1.0
trend-stage-010\Scripts\python -c "from trendlyzer import TimeSeries, TrendAnalyzer; print(TrendAnalyzer().analyze(TimeSeries([10,12],[1,2])).value)"
~~~

4. After the result is upward, return to the project terminal and upload the same files with the production credential: python -m twine upload dist/*. Use a new environment outside the checkout for the ordinary public installation:

~~~bat
cd /d %TEMP%
py -m venv trend-public-010
trend-public-010\Scripts\python -m pip install trendlyzer==0.1.0
trend-public-010\Scripts\python -c "import trendlyzer; print(trendlyzer.__version__)"
~~~

5. Save the real package link, version and install transcript. Update Report 5 and the final slide before presenting. If files from a previous release already exist, choose a new version before rebuilding and retesting. Use actual ratings and signatures for the five peer evaluation packets.
