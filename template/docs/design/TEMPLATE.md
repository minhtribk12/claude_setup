# <Component name>

<Thesis, in plain prose: what this is, the problem it solves, and the one idea that makes the design work. Three sentences at most.>

## Requirements

- <What it does, one line each. Mark what is out of scope.>

## Design

<The parts, what each owns, and how data moves between them. Link the diagram.>

## Quality targets

Keep the rows that apply. Each target is a number with the way it is measured.

| Aspect | Target | How it is measured |
|---|---|---|
| Performance | <p95 under 200 ms at 50 requests per second> | <load test> |
| Reliability | <no data lost when the database restarts> | <fault test> |
| Security | <every endpoint needs a token; no secret in logs> | <test, scan> |
| Maintainability | <a new data source takes one new module> | <review> |
| Compatibility | <Python 3.11 and 3.12; reads v1 files> | <CI matrix> |
| Usability | <a first run needs one command> | <fresh-machine test> |

## Alternatives considered

| Option | Why not |
|---|---|
| <option> | <reason> |

## Decisions to record

- [ ] <decision>: `decisions/NNNN-name.md`
