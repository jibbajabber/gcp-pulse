# AGENTS.md

## Purpose

This repository contains a Python CLI tool and supporting libraries that collect daily Google Cloud API usage metrics for a given GCP project and print a daily summary locally.

## Engineering Principles

- Keep the code simple, explicit, and easy to maintain.
- Prefer small modules with clear responsibilities over deep abstraction.
- Optimise for readability and testability over cleverness.
- Default to standard library solutions unless an external dependency clearly improves the design.

## Project Organisation

- Keep application code under a dedicated Python package directory.
- Keep the CLI entrypoint thin and move business logic into reusable library modules.
- Separate concerns clearly:
  - GCP data access
  - usage aggregation and summarisation
  - configuration
- Keep tests in a dedicated `tests/` directory mirroring the source layout where practical.

## Testing

- Add unit tests for all core business logic.
- Prefer fast, isolated unit tests with mocks or fakes around GCP integrations.
- New behaviour should ship with tests unless there is a clear reason it cannot be meaningfully tested.
- Keep tests readable and focused on observable behaviour.

## Dependencies And Environment

- Use a Python virtual environment for all dependency installation and local development work.
- Never install Python packages outside the project virtual environment.
- Document the expected virtual environment setup and dependency installation steps in the README.
- Keep dependencies minimal and justify new runtime dependencies.

## CLI Conventions

- Use argparse for argument handling, use the following example when defining arguments and sub arguments, pay attention
  to the handler function calls, as this is how we want to structure them:
```python
import argparse


def api_summary(args):
  # do something
  return

def get_arg_parser():
    # Main parser
    parser = argparse.ArgumentParser(prog=__file__)
    parser.add_argument('--api-summary', required=True, default=True, help='GCP API Summary')
    parser.add_argument('--project', required=True, default=None, help='GCP project')
    parser.add_argument('--token', dest='token', default=None, help='GCP service account token')
    parser.set_defaults(handler_function=api_summary)

    return parser


if __name__ == '__main__':
    args = get_arg_parser().parse_args()
    args.handler_function(args)
```

## Documentation

- Update `README.md` whenever project behaviour, setup, configuration, or usage changes.
- Keep setup and usage examples accurate and runnable.
- Document required environment variables, credentials, and external services clearly.
- Create feature specification markdown files directly in the root of `docs/architecutre/`.
- Do not create per-feature directories for feature specifications.
- Name feature specification files using the pattern `feature-<number>-<meaningful-feature-description>.md`.
- Increment the feature number sequentially as new features are added, for example:
  - `feature-1-something.md`
  - `feature-2-something-else.md`
- Use a short, meaningful slug for the description portion so the feature intent is obvious from the name.

## Change Guidelines

- Make small, coherent changes.
- Preserve backwards compatibility where reasonable, or document intentional breaking changes.
- Avoid unrelated refactors while implementing a feature unless they are required to keep the code clear.
- If you introduce a new pattern or dependency, explain it in the README and keep it consistent across the project.

## Suggested Initial Layout

As the project grows, prefer a structure similar to:

```text
.
├── AGENTS.md
├── README.md
├── pyproject.toml
├── src/
│   └── gcp_pulse/
│       ├── cli.py
│       ├── config.py
│       ├── gcp/
│       └── reporting/
└── tests/
```
