# CI execution time

One opportunity in .github/workflows/ci.yml is to cache the Poetry virtual
environment. In Codex Cloud with Python 3.11.18 and an empty project
environment, 35 locked installs took 6.156 s. Immediate reuse took 1.007 s.
The gross difference is **5.149 s** for one pair. Run twice with the same
environment selected to reproduce the comparison.

```sh
time uvx --from poetry==2.5.3 poetry install --no-interaction
```

A trial could restore Poetry's virtualenvs directory after Python and Poetry
setup, keyed by runner OS, architecture, exact Python and Poetry versions
and poetry.lock hash. Keep the install step on hits. Measure restore and
save costs before adopting this change. The local difference excludes
cache transfer, pipx setup and runner queue time. Actual hosted savings
remain unknown.

The single test job has a 15 minute timeout and cancellation per ref.
There are no duplicate builds, Nix or Cargo steps, forced single-job
builds or explicit tool builds from source. Both actions use release tags
matching actions.lock. No workflow edits.
