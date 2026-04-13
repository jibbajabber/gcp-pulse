# Feature 1: CLI Scaffold

## Summary

Create the initial Python CLI scaffold for the project.
The first implementation should prove the command flow works end to end by parsing arguments,
 dispatching to a handler function, and printing a simple message that includes the handler name.

## Goals

- Establish the initial project layout for a Python CLI application.
- Implement argument parsing in the style defined in `AGENTS.md`.
- Route parsed arguments to a dedicated handler function.
- Print a simple confirmation message such as `api_summary handler called` or similar.
- Add unit tests for the CLI dispatch and handler behaviour.

## Non-Goals

- No GCP integration yet.
- No external delivery integration.
- No production reporting or formatting requirements yet.

## Proposed Scope

- Add a Python package under `src/`.
- Add a thin CLI entrypoint that builds the argument parser and dispatches to a handler function.
- Add an initial handler module with a simple function for the API summary command.
- Add tests that verify:
  - arguments parse successfully
  - the expected handler is selected
  - the handler prints the expected message

## CLI Behaviour

The first version should support a command flow that is intentionally simple and easy to extend. The command only needs to demonstrate that the parser and handler dispatch are working correctly.

Expected behaviour:

- the CLI parses the configured arguments
- the parser sets `handler_function`
- the entrypoint calls `args.handler_function(args)`
- the handler prints a simple message including its own function name

## Design Notes

- Keep the parser construction separate from business logic.
- Keep handler functions small and explicit.
- Avoid introducing unnecessary abstractions at this stage.
- Use standard library modules where practical.

## Acceptance Criteria

- Running the CLI invokes the configured handler function.
- The handler prints a simple success/debug message including the handler name.
- The CLI code follows the argparse dispatch pattern documented in `AGENTS.md`.
- Unit tests cover the parser-to-handler flow.

## Dependencies

- Python standard library only, unless project scaffolding clearly requires otherwise.

## Follow-On Work

- Feature 2 will replace the placeholder handler behaviour with GCP-backed summary retrieval.
