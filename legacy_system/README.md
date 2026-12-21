# legacy_system

The original separate control pages, kept as a backup and for reference. Their
features now live in the tabs of `../control.html`:

| Old page                  | Now                                        |
|---------------------------|--------------------------------------------|
| `controller.html`         | Match + Players tabs                       |
| `caster-settings.html`    | Casters tab                                |
| `standings-controller.html` | Standings tab                            |
| `settings.html`           | Players (colors) + Settings tabs           |

They still work: start `server.py` and open e.g.
`http://127.0.0.1:8000/legacy_system/controller.html`. They read and write the
same `stream_data.json`. Note that `controller.html` here still uses the old
per-search TCGdex lookups and the manual set list, not the local card index.
