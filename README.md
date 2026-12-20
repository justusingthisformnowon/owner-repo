# KI-Router WebApp

Lokale, private WebApp zum Verteilen von Aufgaben auf offizielle KI-APIs.

## Ziel

Ein Router wählt passende Provider aus oder teilt größere Aufgaben nach Freigabe auf. Die WebApp respektiert Rate Limits, verwendet Retries mit Backoff und führt Ergebnisse zusammen.

## Scope

- Lokale Nutzung mit Docker.
- Authentifizierung und Trennung der Nutzerdaten für eine spätere öffentliche Nutzung vorbereitet.
- Offizielle API-Zugänge mit eigenen Schlüsseln und kostenlosen Kontingenten.
- Kein automatisches Anmelden, kein automatisches Weiterklicken und kein Umgehen von Limits.
- Keine fremden Accounts und keine geteilten Passwörter.

## Geplanter Aufbau

- Web-Frontend und Backend.
- Lokaler Orchestrierungs-Workflow.
- Provider-Adapter für offizielle APIs.
- Eingebautes Tutorial zum Anlegen und Verbinden der API-Schlüssel.
