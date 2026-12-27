# UConn Field Machine Monitoring Wiki — Schema

This wiki documents the UConn Field Machine Monitoring Dataset (Mai, Mundiwala
and Hu, 2026, REIL Datasets 7). It covers what the data shows against the
paper, and how the data gets into clio-core. The pattern is
[../llm-wiki.md](../llm-wiki.md), as in [sub](https://github.com/hyoklee/sub)
and [well](https://github.com/hyoklee/well). The LLM maintains every file
under `wiki/`; raw sources are never modified.

## Layout

- `index.md`: catalog of all pages. `log.md`: event log, newest first.
- `overview.md`: synthesis. `source-*.md`: one page per raw source.
- `concept-*.md`: reusable concepts.
- Dated reports go in `../doc/`, code in `../src/` and `../bench/`, OMNI files
  in `../omni/`, bulk data on `/lus/flare/projects/IOWarp/hyoklee/uconn`.

## Conventions

- Every number names the script and the JSON it came from, or the page it was
  quoted from.
- Keep three things apart: *claimed* (quoted from the source), *computed* (from
  the data) and *not checked*. Never fill a gap with an expected value.
- Verdicts are: reproduced / not reproduced / not checkable from the data.
- Synthetic smoke-test output is never recorded as a finding.

## Workflows

**Ingest:** `stage.sh`, `clio_run.sh`, `ingest.sh` (or `run_agent.sh`, where
clio-agent ingests). Then write or update the source page, the concept pages,
`index.md` and `log.md`.

**Verify:** list each claim of `../doc/uconn.pdf` in
[concept-paper-vs-data.md](concept-paper-vs-data.md), compute it with a script in
`../src/ref/`, and check the agent's `answer.md` against that script.

**Lint:** orphan pages; numbers that disagree with the results JSON; pending
rows that can now be checked.
