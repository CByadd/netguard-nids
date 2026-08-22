# User Guide

This explains what the application does and how to use it — written for whoever is running or evaluating it, not for developers. For setup instructions, see the root [README.md](../README.md); for internals, see the other files in `docs/`.

## What this is

A Network Intrusion Deduction System (NIDS): it watches network traffic, figures out when something looks like an attack, explains *why* it thinks so, and lets you track and resolve the resulting incidents — the same job a commercial security monitoring product does, built end-to-end as a student engineering project.

It is not just a dashboard bolted onto fake data. Every number on screen — every detection, every incident, every risk score — comes from traffic actually being run through a real detection pipeline: feature extraction → rule checks → machine learning → a combined verdict → a risk score → an incident. Nothing is hard-coded or animated.

## Starting it

See the README for the three ways to run it (Docker, the no-install `start.bat` path, or manual setup). Once running, open **http://localhost:5173**.

## The pages

### Dashboard

The landing page. Shows, at a glance:
- **Active Devices / Open Incidents / Critical Incidents / Total Flows** — simple counts
- **Threat Distribution** — a bar chart of incidents grouped by attack type, so you can see at a glance what kind of activity has been detected most
- **Recent Detections** — the latest individual detections (not yet grouped into incidents)
- **Demo Mode** — buttons to generate traffic for 5 different attack patterns (see below)
- A small **Live** / **Disconnected** indicator (top right) — green means the page is receiving real-time updates over its WebSocket connection

### Network Activity

Every network flow the system has seen, in a filterable table (source IP, destination, protocol, port, bytes, and whether it came from a dataset, the simulator, or live capture). This is the raw traffic log — most of it is unremarkable, which is expected; it's what the detection layer looks *at*.

### Detections

Individual detection events — one row per rule or ML signal that fired. Each shows its type, severity, confidence, and which detection method flagged it (`rule` or `ml`). Filter by severity in the dropdown. A single burst of traffic can produce more than one detection (e.g. a fast port scan can also trip a connection-flood rule) — that's expected, and multiple related detections are exactly what get grouped into one incident.

### Incidents

The investigation view. Each row is a correlated group of detections — same source, same time window — with a **risk score** (0–100, banded low/medium/high/critical) and a **status** you track through its lifecycle. Click an incident number to open the full investigation page.

### Incident Detail

The main screen for actually investigating something:
- **Header**: title, severity, risk score, confidence, source, target
- **Evidence**: the concrete reasons this was flagged — e.g. "43 unique destination ports contacted", "90% of connections failed to establish" — never just a bare "suspicious" label
- **Timeline**: when activity started, when each piece of evidence was recorded, when the incident was created
- **Status**: a dropdown to move the incident through **New → Investigating → Confirmed/False Positive → Resolved**. Not every transition is valid (you can't jump straight from New to Resolved, for instance) — the system will tell you if a change isn't allowed rather than silently accepting it

## How to read severity, confidence, and risk score

These are three different, complementary numbers — worth not conflating:

- **Severity** (`low`/`medium`/`high`/`critical`, shown as a colored badge): how serious this *category* of activity is if real — a port scan is inherently more serious than a single anomalous flow.
- **Confidence** (a %): how sure the system is that this particular detection is correct. A confidence of 99% from a rule with strong evidence means something different from a low confidence, ML-only signal — the system is explicit about this distinction (see below).
- **Risk score** (0–100): a combined score factoring in severity, confidence, how many related detections there are, how many assets are affected, and anomaly strength — this is what ultimately drives the low/medium/high/critical banding on the Incidents list.

**One rule worth knowing**: an incident whose title says *"unconfirmed by rules"* was flagged by the machine learning models alone, with no rule backing it up. Per the project's design, ML predictions alone are **never** treated as a confirmed attack — those incidents are always capped at low/medium severity. A rule-backed incident (evidence lines describing concrete thresholds crossed) is the stronger signal.

## Demo Mode — generating traffic to see it work

On the Dashboard, five buttons generate traffic matching known patterns and run it through the real pipeline (not a canned animation):

| Button | What it simulates |
|---|---|
| Normal Traffic | Ordinary browsing-shaped traffic — should not create an incident (occasionally it might, at a small, expected false-positive rate — see below) |
| Port Scan | Many destination ports contacted quickly, mostly failed connections |
| Connection Flood | A high volume of connections in a short time (denial-of-service shaped) |
| Repeated Failed Connections | Many failed attempts against one or two ports (brute-force shaped) |
| Traffic Anomaly | An unusual packet/byte rate that doesn't match any specific rule signature |

Each click is a real, independent run of the pipeline. Because the anomaly detector has a genuine ~5% false-positive rate on normal-looking traffic (a real, documented property of the model — see [docs/ml.md](ml.md)), you may occasionally see "Normal Traffic" produce a low-severity, low-confidence, "unconfirmed" incident. That's the system working correctly and honestly, not a bug — a real intrusion detector that never has false positives isn't a realistic one.

## Live packet capture (optional, advanced)

Beyond simulated traffic, the system can capture and analyze **real** network traffic from an actual network interface — see the "Real live traffic" section of the [README](../README.md) and [docs/deployment.md](deployment.md) for setup. This needs a real network interface and elevated (Administrator/root) privileges, since packet capture always requires that. Its reliability depends on your specific machine's network adapter setup — on most normal laptops it works with auto-detection; on machines with many virtual network adapters (VPN software, Docker, WSL), the auto-detected interface can occasionally be wrong, in which case an interface can be named explicitly (see `docs/deployment.md`'s live-capture section for how to find the right one).

If you just want a reliable demonstration for grading/presentation purposes, **Demo Mode is the dependable path** — it needs no network hardware, no elevated privileges, and produces the exact same kind of pipeline output live capture does.
