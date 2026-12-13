# Chitalu Security Operations

**Chitalu Software Solutions**

A security operations project for turning endpoint and network events into
reviewable cases. The first working feature replays fictional sign-in events
and links each case to the failures that triggered it.

## Run the sign-in detection demo

Run the demo with Python 3.10 or later:

```bash
git clone https://github.com/josephchitalu2/chitalu-security-operations.git
cd chitalu-security-operations
python3 -m secops.replay fixtures/sign_in_demo.jsonl
```

The sample produces one review case for `demo-student` on
`demo-workstation-01`, with the three source event IDs. It also reports one
duplicate and one malformed record. The replay enforces a 16 MiB input limit,
100,000 nonblank-record limit and 64 KiB per-record limit by default. It rejects
symbolic links and non-regular files. Optional JSON reports are created with
owner-only permissions and are never overwritten. The demo uses the Python
standard library and synthetic local data.
See the [exercise](docs/FIRST_DETECTION.md) for the event format, rule and sample
result.

Run `python3 -m unittest discover -s tests -p test_replay.py -v` to verify the replay.

## Use the detector from Codex

The optional local MCP server exposes the bundled replay and a tool for
small synthetic JSON Lines inputs. See the [MCP setup](docs/MCP.md) to
register it with Codex and run a tool call. The CLI above remains usable
with no additional packages.

## Direction

- Wazuh-based endpoint/log visibility and integration where appropriate.
- Suricata-based network IDS/IPS telemetry where traffic access is available.
- Original event normalization, correlation, incident workflow and business reporting.
- Audited, permission-controlled response actions with a recovery path.
- A separate isolated malware and reverse-engineering lab for deeper investigation.

See the [architecture](docs/ARCHITECTURE.md), [release requirements](docs/RELEASE_REQUIREMENTS.md), [upstream references](docs/REFERENCES.md) and [EU engineering baseline](docs/EU_ENGINEERING_BASELINE.md).
The replay is a batch exercise for synthetic data. Live collection, an incident
workspace and automated response are still planned.

## Maintenance

[Verification](docs/TESTING.md) · [Contributing](CONTRIBUTING.md) · [Security reporting](SECURITY.md)
