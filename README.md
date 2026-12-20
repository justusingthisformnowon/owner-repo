# KI-Router WebApp

Lokale, private WebApp zum Verteilen von Aufgaben auf offizielle KI-APIs.

## Ziel

Ein Router wählt passende Provider aus oder teilt größere Aufgaben nach Freigabe auf. Die WebApp respektiert Rate Limits, verwendet Retries mit Backoff und führt Ergebnisse zusammen.

## Scope

- Lokale Nutzung mit Python.
- Authentifizierung und Trennung der Nutzerdaten für eine spätere öffentliche Nutzung vorbereitet.
- Offizielle API-Zugänge mit eigenen Schlüsseln und kostenlosen Kontingenten.
- Kein automatisches Anmelden, kein automatisches Weiterklicken und kein Umgehen von Limits.
- Keine fremden Accounts und keine geteilten Passwörter.

## Schnellstart

Voraussetzung: Python 3.12 oder neuer, ohne zusätzliche Pakete.

```bash
cp .env.example .env
python3 server.py
```

Öffne:

- WebApp: http://127.0.0.1:8000
- API-Tutorial: http://127.0.0.1:8000/tutorial

## API-Tutorial

Das Tutorial ist in der WebApp unter `/tutorial` eingebaut. Es erklärt, wie du bei Mistral, OpenAI, Anthropic und xAI offizielle API-Schlüssel erstellst und in `.env` verbindest.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Geplanter Aufbau

- Web-Frontend und Backend.
- Lokaler Orchestrierungs-Workflow.
- Provider-Adapter für offizielle APIs.
- Eingebautes Tutorial zum Anlegen und Verbinden der API-Schlüssel.
