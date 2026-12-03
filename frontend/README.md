# CloudShield Frontend SPA (Member 2)

React 18 + Vite 5 + Tailwind CSS + Recharts interface for the CloudShield SecOps & CSPM platform.

## Implemented Views (Weeks 1–4)
- **Authentication (`/login`):** HS256 JWT login/registration, 1-click demo accounts (`admin@cloudshield.local`, `operator@cloudshield.local`), and light/dark switcher.
- **Overview Dashboard (`/`):** 5 executive KPI cards, interactive `SimulationPanel`, Recharts 60-minute CPU chart, risk correlation matrix, and live activity stream.
- **Monitoring (`/monitoring`):** Recharts 2x2 CPU, Memory, Throughput/5xx, and Latency percentile analytics + PromQL diagnostics console.
- **Security Posture (`/security`, `/findings`):** Recharts severity donut chart, CIS Benchmark scorecard, YAML findings inspector, and 1-click Auto-Fix trigger.
- **Incidents (`/incidents`):** Split-pane triage queue, Recharts anomaly spike curve, timeline, and remediation launcher.
- **Remediation (`/remediation`):** 5-stage execution pipeline, `DiffViewerModal` before/after evidence preview, and live TTY log stream.
- **Audit Logs (`/audit`), Resources (`/resources`), Reports (`/reports`), Settings (`/settings`):** Tamper-evident ledger proof export, blast-radius asset inspector, SHA-256 report downloads, and Prometheus threshold sliders.
- **Resilience & UX:** `ThemeContext` dark/light mode, `ToastNotification` alerts, mobile drawer navigation, and `ErrorBoundary` fallback recovery.

## Commands
```bash
npm install
npm run dev    # http://localhost:5173
npm run build  # Production bundle in dist/
```
