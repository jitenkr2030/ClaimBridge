# ClaimBridge

**India-focused multi-service recovery platform.** Professional complaint handling, claims assistance & recovery services across 10 service divisions.

> Your Problem. Our Responsibility.

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Django 5.2 LTS + Django REST Framework |
| Database | PostgreSQL 16 (SQLite for dev/test) |
| Background tasks | Celery + Redis |
| Web frontend | Django Templates + Bootstrap 5 + HTMX |
| Mobile | Expo (React Native) — customer app |
| AI | Self-hosted Llama 3.3 70B via Ollama |
| Notifications | MSG91 (SMS/OTP) + Gupshup (WhatsApp) + Amazon SES (Email) + Twilio (fallback) |
| Payments | Cashfree Payment Gateway |
| Storage | S3-compatible (private bucket) |
| Auth | OTP-based (JWT for mobile, session for web) + TOTP MFA for staff |
| Deployment | Docker Compose (self-hosted: Nginx + Gunicorn + Celery + Postgres + Redis + Ollama) |

## Project structure

```
claimbridge/
├── config/                # Django settings, URLs, Celery, WSGI/ASGI
├── apps/
│   ├── accounts/         # User model, OTP, JWT, RBAC, MFA
│   ├── tenants/          # Multi-tenant SaaS (Tenant, TenantMembership, middleware)
│   ├── customers/        # Customer profiles, KYC, DPDP consents, bank accounts
│   ├── staff/            # Employee, Branch, workload tracking
│   ├── advocates/        # Advocate portal (Bar Council Rule 20 compliant)
│   ├── partners/         # Partner network (labour consultants, CAs, NGOs)
│   ├── services/         # 10 service divisions catalog
│   ├── cases/            # Case lifecycle engine (central model)
│   ├── workflows/        # Configurable per-category workflows + SLAs
│   ├── documents/        # Secure document management + access audit
│   ├── communications/   # Letter/message templates + draft correspondence
│   ├── notifications/    # Multi-provider dispatcher (MSG91/Gupshup/SES/Twilio)
│   ├── billing/          # Invoices + GST (separate advocate/service fee streams)
│   ├── payments/         # Cashfree integration + webhook handling
│   ├── recovery/         # Recovery transactions + settlements (no escrow)
│   ├── appointments/     # Hearings, deadlines, meetings
│   ├── audit/            # Audit log + DPDP data subject requests + breach reports
│   ├── ai/               # AI provider abstraction (Ollama Llama 3.3 70B)
│   ├── analytics/        # Live dashboard + daily snapshots
│   ├── support/          # Callback requests + support tickets + FAQs
│   ├── integrations/     # Government authority directory + submissions
│   ├── labour_claims/    # Division 01 (full): calculators + workflows
│   ├── bank_lien/        # Division 02 (flagship, full): MHA SOP workflow
│   ├── banking_disputes/ # Division 03
│   ├── consumer_claims/  # Division 04
│   ├── insurance_claims/ # Division 05
│   ├── loan_disputes/    # Division 06
│   ├── pension_claims/   # Division 07
│   ├── property_claims/  # Division 08
│   ├── cybercrime/       # Division 09
│   └── other_claims/     # Division 10
├── templates/             # Django Templates (base, public, customer portal, staff CMS)
├── static/                # CSS + JS
├── mobile/                # Expo customer mobile app (TypeScript + React Native)
├── tests/                 # 65 pytest tests
├── docker/                # Dockerfile, docker-compose.yml, nginx config, Postgres init
├── manage.py
├── requirements.txt
├── .env.example
└── pytest.ini
```

## Quick start

### Option 1 — Docker Compose (production-style)

```bash
cp .env.example .env
# Fill in your secrets (MSG91, Gupshup, Cashfree, SES, Twilio)
docker-compose up -d
# First-time setup:
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py seed_initial_data
docker-compose exec web python manage.py createsuperuser  # use phone +91XXXXXXXXXX
```

Access:
- Web: http://localhost/
- Admin: http://localhost/admin/
- API docs: http://localhost/api/docs/
- Flower (Celery monitor): http://localhost:5555/

### Option 2 — Local dev (no Docker)

```bash
pip install -r requirements.txt
cp .env.example .env
# For local dev, set DATABASE_URL=sqlite:////tmp/claimbridge.db
sed -i 's|DATABASE_URL=.*|DATABASE_URL=sqlite:////tmp/claimbridge.db|' .env

python manage.py migrate
python manage.py seed_initial_data
python manage.py createsuperuser  # phone-based
python manage.py runserver
```

### Option 3 — Run the test suite

```bash
pip install -r requirements.txt pytest pytest-django factory-boy
DATABASE_URL='sqlite:////tmp/claimbridge_test.db' python -m pytest tests/ -v
```

Expected output: **65 tests passing.**

## Mobile app (Expo customer app)

```bash
cd mobile
npm install  # or: bun install / yarn install
npx expo start
# Scan QR code with Expo Go app on your phone
# Or press 'a' for Android emulator, 'i' for iOS simulator
```

Configure API base URL in `mobile/app.json` → `extra.apiBaseUrl`.

## API overview

All API endpoints are under `/api/`. Authentication: Bearer JWT.

### Auth
- `POST /api/auth/otp/request` — request OTP `{phone, purpose}`
- `POST /api/auth/otp/verify` — verify OTP `{phone, code, purpose}` → returns JWT
- `POST /api/auth/onboard` — complete customer onboarding after OTP
- `POST /api/auth/mfa/setup` — TOTP MFA enrollment for staff
- `POST /api/auth/mfa/login` — MFA login for staff
- `GET /api/auth/me` — current user
- `POST /api/auth/logout` — blacklist refresh token
- `POST /api/auth/refresh` — refresh JWT

### Service catalog
- `GET /api/services/categories/` — list 10 service divisions
- `GET /api/services/subcategories/` — list sub-categories per division
- `GET /api/services/packages/` — list service packages

### Cases
- `GET /api/cases/` — list (customer: own only; staff: tenant-scoped)
- `POST /api/cases/` — create case (customer-facing simplified form)
- `GET /api/cases/{id}/` — case detail
- `POST /api/cases/{id}/transition` — status transition
- `GET /api/cases/{id}/timeline/` — case activity timeline
- `GET /api/cases/stats` — aggregated stats

### Documents
- `GET /api/documents/` — list
- `POST /api/documents/` — upload (multipart)
- `GET /api/documents/{id}/download/` — signed download (audit-logged)
- `POST /api/documents/{id}/verify/` — mark verified (staff)

### Labour Claims calculators
- `POST /api/labour/calc/salary-arrears`
- `POST /api/labour/calc/overtime`
- `POST /api/labour/calc/gratuity`
- `POST /api/labour/calc/leave-encashment`
- `POST /api/labour/calc/full-final`

### Bank Lien
- `GET /api/bank-lien/cases/` — list lien case details
- `GET /api/bank-lien/transactions/` — disputed transactions
- `GET /api/bank-lien/authorities/` — directory of issuing authorities

### Payments
- `GET /api/payments/` — list payments
- `POST /api/payments/initiate/` — initiate Cashfree payment
- `POST /api/payments/webhook/` — Cashfree webhook (signed)

### AI Assistant (always drafts for human review)
- `POST /api/ai/complaint/structure` — convert free text to structured complaint
- `POST /api/ai/case/classify` — classify into one of 10 divisions
- `POST /api/ai/eligibility/check` — flag missing documents
- `POST /api/ai/draft/representation` — draft demand notice / grievance letter
- `POST /api/ai/case/summarise` — case history summary
- `POST /api/ai/risk/assess` — flag inconsistent evidence
- `POST /api/ai/translate` — translate text
- `POST /api/ai/knowledge/search` — RAG search over curated knowledge

### Analytics (staff only)
- `GET /api/analytics/dashboard` — live KPIs

### Full OpenAPI spec
Visit `/api/schema/` (JSON) or `/api/docs/` (Swagger UI) when the server is running.

## Compliance built in

### DPDP Act 2023
- Consent tracking: every customer consent is logged with version, timestamp, IP, user-agent
- Data subject requests: access / correction / deletion / withdrawal / portability workflows with 30-day deadline tracking
- Data breach reporting workflow: 72-hour notification to Data Protection Board
- Audit log: every case action is immutably recorded

### Bar Council of India Rule 20
- Advocate professional fees and ClaimBridge service fees are **separate invoice streams**
- `Invoice.invoice_type` distinguishes `service_fee` from `advocate_fee`
- Advocate portal requires `AdvocateClientAuthorisation` (Vakalatnama / limited / consultation-only) before document sharing
- AI draft assistant always flags output `must_be_advocate_approved: True`

### MHA SOP (2 January 2026) — Bank Lien
- `IssuingAuthority` model tracks the **actual** issuing authority (state police cyber cell, district police, bank fraud dept, court magistrate) — never "I4C"
- Lien vs freeze distinction enforced at the model level
- `BankLienCaseDetail.save()` auto-computes `available_balance_after_restriction` from restriction type

### Operational safeguards
- No false promises of recovery (Terms of Service)
- Never collect customer banking passwords, OTPs, UPI PINs
- Recovery money is **never** held in ClaimBridge's own account without escrow arrangement
- `Settlement.is_via_escrow` flag tracks escrow arrangements
- AI guardrails: AI must never auto-decide entitlement, auto-file claims, or fabricate laws

## Built-in calculators (Labour Claims)

| Calculator | Formula | Legal basis |
| --- | --- | --- |
| Salary arrears | `monthly_salary × (days / 30)` or `daily_wage × days` | Payment of Wages Act 1936 |
| Overtime | `normal_rate × 2 × hours` | Factories Act 1948 Sec 59 |
| Gratuity | `(basic + DA) × (15/26) × years` (cap ₹20 lakh) | Payment of Gratuity Act 1972 Sec 4(2) |
| Leave encashment | `(monthly_basic / 30) × leave_days` | Factories Act 1948 Sec 79 |
| Full & Final | sum of all components - authorised deductions (disputed deductions flagged separately) | Industrial Disputes Act 1947 |

## What's fully implemented vs scaffolded

**Fully implemented (end-to-end workflows + views + templates + tests):**
- Auth: OTP + JWT + MFA + onboarding
- Multi-tenant SaaS foundation
- Case lifecycle engine (transitions, activities, tasks, communications)
- **NEW:** Case intake checklist (15-item structured checklist with completion %)
- **NEW:** Internal threaded case comments (with customer-visible flag + pinning)
- **NEW:** Case transfer workflow (reassignment / workload balance / staff exit)
- **NEW:** Case closure report (closure types, customer satisfaction, final documents, approval workflow)
- **NEW:** In-app chat backend (ChatThread + ChatMessage + read receipts + polling API)
- **NEW:** Service agreement + digital consent (DPDP-compliant signing workflow)
- **NEW:** AES-256 encryption for sensitive PII at rest (bank account numbers)
- **NEW:** Celery beat tasks (8 monitoring jobs: deadline alerts, doc expiry, case health, data retention, anomaly detection, dashboard snapshots, appointment reminders, escalation overdue)
- **NEW:** Backup automation (`backup_data` management command + `scripts/backup.sh`)
- **NEW:** iCal feed for appointments (Google Calendar / Apple Calendar sync)
- **NEW:** Gupshup inbound WhatsApp webhook + MSG91 delivery reports + Twilio inbound SMS
- Labour Claims vertical (Division 01) — all 5 calculators, full API, full admin
- Bank Lien Resolution vertical (Division 02) — restriction-type logic, issuing authority directory, transactions
- Document management with secure storage + access audit
- **NEW:** OCR pipeline (Tesseract Celery task for Hindi + English) + AI field extraction
- Notification dispatcher (4 providers with retry/fallback) + inbound webhooks
- Cashfree payment integration
- AI assistant abstraction (Ollama provider) + **13 features**:
  - Standard: Complaint Assistant, Case Classifier, Eligibility, Draft, Summariser, Risk, Translate, Knowledge Search
  - **NEW:** Evidence Checker (dedicated), Timeline Builder, Follow-up Assistant, Resolution Assistant, Duplicate Case Detection
- Audit + DPDP compliance (consent, data subject requests, breach reporting, retention enforcement)
- Customer feedback + ratings
- Public website — **17 pages all implemented** (Home, About, Services, Labour, Bank Lien, **Banking Complaints, Consumer Claims, Insurance Claims, Our Professionals, Knowledge Centre, Submit Case**, How It Works, Contact, Pricing, Privacy, Terms, FAQs)
- Customer portal (HTMX templates)
- Staff CMS (HTMX templates)
- Expo customer mobile app — **17 screens** (Home, Cases, Case Detail, Documents, Payments, **NEW: Invoices, Recovery Statement, Appointments, Chat, Feedback, Bank Info, Employment Info, Callback Request**, Profile, Phone, OTP, Onboarding)

**Scaffolded (models + admin + basic API — extend with deep workflows):**
- Banking Disputes (Division 03)
- Consumer Claims (Division 04)
- Insurance Claims (Division 05)
- Loan Disputes (Division 06)
- Pension Claims (Division 07)
- Property Claims (Division 08)
- Cybercrime (Division 09)
- Other Claims (Division 10)

Each scaffold has the complete model with division-specific fields, admin, serializer, and API endpoint. Adding deep workflows is a plug-in exercise — follow the `labour_claims` pattern.

## Test coverage

```
tests/
├── conftest.py                  # Fixtures: tenant, customer_user, customer_profile, staff_user, seed_data
├── test_accounts.py             # User model, OTP creation/verification/cooldown/max-attempts
├── test_tenants.py              # Tenant scoping, membership, service offerings
├── test_cases.py                # Case lifecycle, transitions, invalid transitions, financials
├── test_labour_claims.py        # All 5 calculators (salary, overtime, gratuity, leave, F&F)
├── test_bank_lien.py            # Restriction type logic (lien vs freeze vs unknown), MHA SOP authority
├── test_notifications.py        # Dispatcher routing + provider adapters + retry logic
├── test_ai.py                   # Stub provider + guardrails + audit logging
├── test_auth_api.py             # Full OTP flow + onboarding + JWT issuance
├── test_services.py             # 10 divisions catalog integrity
└── test_new_features.py         # NEW: Encryption, chat, agreements, intake checklist, comments,
                                   transfers, closure reports, feedback, Celery tasks, new AI features,
                                   backup command, iCal feed, WhatsApp webhook
```

**94 tests passing.**

Run: `DATABASE_URL='sqlite:////tmp/claimbridge_test.db' python -m pytest tests/ -v`

## Environment variables

See `.env.example` for the full list. Critical ones:

- `DATABASE_URL` — Postgres URL (or SQLite for dev)
- `REDIS_URL` / `CELERY_BROKER_URL` — Redis connection
- `DJANGO_SECRET_KEY` — set to a 50+ char random string in production
- `MSG91_AUTH_KEY` — MSG91 SMS/OTP provider
- `GUPSHUP_API_KEY` — WhatsApp Business API
- `SES_ACCESS_KEY_ID` / `SES_SECRET_ACCESS_KEY` — Amazon SES
- `CASHFREE_APP_ID` / `CASHFREE_SECRET_KEY` — Cashfree payments
- `OLLAMA_HOST` — self-hosted Ollama endpoint (default `http://ollama:11434`)
- `OLLAMA_MODEL` — model name (default `llama3.3:70b`)

## Deployment notes

### Production self-hosted (Docker Compose)

1. Provision a Linux VPS (8+ vCPU, 32+ GB RAM recommended for Llama 70B)
2. Install Docker + Docker Compose + (optional) NVIDIA Container Toolkit for GPU
3. Clone the repo, copy `.env.example` → `.env`, fill in secrets
4. For HTTPS: drop SSL certs into `docker/nginx/ssl/` and uncomment the SSL block in `docker/nginx/claimbridge.conf`
5. `docker-compose up -d`
6. First boot will pull the Llama 3.3 70B model (~140 GB) — schedule this during low-traffic hours
7. Run migrations + seed + create superuser

### GPU requirement for Llama 70B
- Minimum 2× A100 80GB or 4× A6000 48GB for usable latency
- If you don't have GPU infra, set `OLLAMA_HOST=` (empty) in `.env` to fall back to the Stub provider, and switch to a managed LLM API later

### Backup strategy
- Postgres: `pg_dump` daily, retain 30 days, offsite copy
- Media (S3 bucket): enable versioning + cross-region replication
- Audit log: export monthly to cold storage (DPDP retention 7 years)

## Roadmap (post Phase 1)

- Phase 2: Deep workflows for Banking Disputes, Consumer Claims, Insurance, Loan Disputes
- Phase 3: Pension, Property, Cybercrime, Other Claims deep workflows
- Phase 4: Advocate portal web UI, partner portal web UI
- Phase 5: WhatsApp two-way chat, voice complaint transcription (regional languages)
- Phase 6: Multi-branch operations, partner network SaaS onboarding

## License

Proprietary — ClaimBridge Recovery Services Pvt. Ltd.

## Disclaimer

This software handles sensitive financial, employment, identity, and legal data. Deploy only with proper legal review for your jurisdiction. The calculators implement statutory formulas but are not a substitute for professional legal advice. AI outputs are drafts for human review — never auto-act on AI recommendations.
