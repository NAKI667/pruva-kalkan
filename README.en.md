# PruvaKalkan

[Türkçe](README.md) · **English**

Three alerts arrive aboard a ship in four minutes and ten seconds. Someone connects an unauthorized USB device to the electronic chart station, the reported position suddenly shifts, and the satellite terminal sends traffic to an unknown server. Which systems should the crew isolate? How might the incident affect the voyage? What should the customer hear?

PruvaKalkan is a **maritime cybersecurity training simulation**. Five agents review the same incident from different perspectives. Compare the critical case with a blocked phishing attempt involving a fake port invoice.

![Vessel alerts and agent compass](screenshot.png)

## Open the demo

**Standalone preview.** Open the separately distributed `PruvaKalkan-Web-v2.html` in a modern browser. It includes the sample decisions and illustrations. It runs offline without Python or API keys. Live models are disabled in this version.

**From source.** Run the following command from the project directory with Python 3.10 or later.

```sh
python webapp.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765/). The local server uses the Python standard library. Add `--port 8766` to change the port. Press Ctrl+C in the terminal to stop the server.

## Compare four cases

Select the risk button to choose a vessel. All cases are fictional and timestamps are in UTC.

| Scenario | Vessel | Risk | First sign |
| --- | --- | --- | --- |
| `kritik` | MV Piri Reis I | Critical | Unauthorized USB connection at the chart station |
| `makine` | MV Ufuk | High | Engine monitor data feed stops |
| `erisim` | MV Mercan | Medium | Failed office network sign-ins |
| `dusuk` | MV Marmara Yıldızı | Low | Gateway blocks a fake invoice |

**Play** steps through the alerts, then moves the compass through all five decisions. Each step takes three seconds at normal speed. The recorded timestamps stay fixed. Choose a speed from 0.5× to 4×, pause and resume, or use **Rewind** to stop and return to the first alert. Selecting an agent manually pauses playback.

On **Map**, choose a time to pause at that alert. Decisions unlock again in sequence and both reports remain unavailable until the final decision. Locations are schematic. The app does not track real vessels.

**Decision sequence.** Indicators on the vessel highlight affected systems. The radar and signal paths are illustrative, not live tracking or real navigation routes. The five ships represent the five agents. Decisions unlock in order. Rewinding locks them again. Sound is off by default and can be enabled with the speaker button.

Tap any of the five sectors, drag the needle or use the arrow keys. Before a decision is revealed, only the agent’s role is visible. Touching the compass pauses playback. Resume continues from the same point.

**PDF report** unlocks with the final decision. The browser creates a single-page report in the selected language with the ship, location, risk, alerts and five decisions. A text version is also available under Settings. The report uses a subset of IBM Plex Sans. Its SIL Open Font License is included in `web/type.js`.

The first visit opens in Turkish with a black background. Select **EN** for English or use the theme button to switch to light mode. The app remembers these settings when the browser allows local storage.

## How the Python simulation works

`PruvaKalkanCompany` runs five agents in sequence. Each adds a decision to the shared `Case`. The first three agents use the analysis client and the last two use the operations client. In offline mode, each client selects the first valid option.

| Agent | Responsibility |
| --- | --- |
| `CISOAgent` | Assigns risk from the highest alert severity and selects an isolation measure. |
| `DataAnalystAgent` | Chooses how to review the telemetry. |
| `ComplianceAgent` | Coordinates the internal reviews required by `ComplianceGate`. |
| `FleetLogisticsAgent` | Chooses how to assess the voyage schedule. |
| `CustomerSuccessAgent` | Combines a customer message with the selected fleet plan. |

`IncidentVault.public_snapshot` omits the sample PIN and crew fields. This illustrates encapsulation in Python. Use fictional data only. Navigation decisions remain with the captain. The internal review rules do not determine legal reporting obligations or deadlines.

## Command line and offline tests

```sh
python main.py --demo --senaryo kritik
python main.py --demo --senaryo makine
python main.py --demo --senaryo erisim
python main.py --demo --senaryo dusuk
python -m unittest discover -s tests -v
```

The optional browser test requires Node.js, Playwright 1.45+ and either Edge on Windows or Playwright Chromium elsewhere. Run `node tests/playback.cjs` to check playback, compass selection, map jumps, language changes and report availability at 360 and 1366 pixels. Append a standalone HTML path to test the single-file build.

The CLI and prompts use Turkish. Compare the risk level, internal reviews and fleet plan under **Sonuç Özeti** across all four runs. The CLI also writes output to `logs/`. The tests exercise the scenarios, agent decisions, model clients and local HTTP interface without calling live models.

Build the standalone demo from source with the following command. The script refuses to overwrite an existing file.

```sh
python bundle_pruva.py PruvaKalkan-Web-v2.html
```

## Optional live models

1. Use the [configuration template](.env.example) to create a local `.env` file. Set `ANALYSIS_PROVIDER` and `ANALYSIS_MODEL` for analysis, then `OPS_PROVIDER` and `OPS_MODEL` for operations. Choose two distinct models or providers. Environment variables override the file.
2. Configure the selected providers. Use a signed-in Antigravity CLI for `agy`, `GEMINI_API_KEY` for `gemini`, `GITHUB_TOKEN` for `github`, or `OPENAI_COMPAT_URL` and an optional `OPENAI_COMPAT_API_KEY` for `openai_compat`.
3. Start the local web server. In **Settings**, consent to sending scenario data to the providers and select **Run once**. One run can make multiple model calls and may incur charges. The configuration check does not verify provider access.

Omitting `--demo` from the CLI command starts live mode without an additional confirmation prompt. The web interface presents predefined descriptions for the selected decisions. CLI logs can contain model-generated text. Keep `.env` and logs private.

[MIT License](LICENSE)
