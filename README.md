# BCH Case Review App

A Django web application for clinicians to securely log in, view assigned patient cases, and review interactive 3D anatomy. Developed as a take-home project for the **Applications Development Specialist** position at Boston Children's Hospital.

## Setup

**Requirements:** Python 3.12

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open **http://127.0.0.1:8000/**.

To run automated tests:

```bash
python manage.py test
```

To access Django Admin, run `python manage.py createsuperuser`, then visit `/admin/`.

**Local development:** The default settings use `DEBUG=True`. Keep debugging enabled when running the local demo. Setting `DJANGO_DEBUG=0` enables HTTPS redirects and disables Django's development static-file serving; production use requires a real secret key, configured hosts, HTTPS, and static-file hosting. Do not deploy with development defaults.

## Demo Accounts

| Username | Email | Password | Role | Assigned Cases |
|---|---|---|---|---|
| `alice` | `alice@example.com` | `demo-pass-123` | Radiologist | MRN-1001–1003 |
| `bob` | `bob@example.com` | `demo-pass-123` | Orthopedic Surgeon | MRN-2001–2002 |

MRN-1003 and MRN-2002 use the ankle model; the other cases use the knee.

Log in using either username or email and the corresponding password. All patient records are fictional.

## Features

- **Authentication and profile:** Username/email login, logout, and a profile displaying name, username, email, and role. Users can edit their names.
- **Case management:** Each clinician sees only assigned cases, with patient name, ID, age, status, a status badge and a Review button.
- **Owner-only access:** Case details, review updates, marker operations, and history are restricted server-side to the assigned clinician. Unauthorized case access returns 404 without confirming the case exists.
- **Interactive 3D viewer:** BodyParts3D knee and ankle anatomy with rotate, zoom, pan, reset, individual bone visibility, opacity adjustment, and click-to-place markers.
- **Persistence and history:** Notes, status, and markers persist in SQLite across sessions. Case changes record the acting user, previous and updated values, and timestamp. Marker events are retained but excluded from the visible clinical change history.
- **Testing and CI:** Django tests cover authentication, authorization, CSRF, validation, persistence, and cross-user isolation. GitHub Actions runs tests on pull requests.
- **Clinical interface:** A single stylesheet (`static/css/app.css`) gives every page a consistent layout: card-based pages, colored status badges, the 3D viewer beside its tools, a timeline-style change history, and a "Saved." confirmation next to the review form.

## Design Decisions

- **Django 5.2 + SQLite:** Server-rendered pages and Django's built-in authentication, sessions, ORM, and CSRF protection keep the application straightforward and maintainable.
- **Custom user model:** Extends Django authentication with a clinician role.
- **Server-side ownership checks:** Queries use `owner=request.user`; access control never depends solely on hiding frontend links.
- **Transactional changes:** Note/status updates and corresponding history entries are committed atomically. History is read-only through Django Admin.
- **Model-space markers:** Marker coordinates are stored relative to the knee model and transformed into world coordinates for display.
- **Offline-ready viewer:** Three.js 0.170.0 and anatomical OBJ assets are vendored locally. Simplified geometry provides a fallback if anatomical files fail to load.
- **Development workflow:** GitHub issues, feature branches, pull requests, and CI-supported testing.
- **Anatomy models per case:** Each case links to an `AnatomyModel` row that stores a folder under `static/models/` and its part names, never the mesh files themselves. The viewer builds its part toggles from that list, and the server only accepts markers on that model's parts. Adding a model means adding a folder of OBJ files and one admin row.
- **Admin for data entry:** After `python manage.py createsuperuser`, `/admin/` is used to add clinicians (with role) and cases, and to assign each case to a clinician and an anatomy model.

## Limitations and Improvements

This is a local prototype, **not a production clinical system**. All cases share generic reference anatomy rather than patient-specific scans. Patient IDs are globally unique, case lists lack pagination, and authorized admin staff can access all cases. SQLite does not guarantee the 100-marker limit under concurrent requests, and simultaneous note edits follow last-write-wins behavior.

Usernames must not contain `@`, because input containing `@` is treated as an email address.

Future work would include uploading patient-specific scans into protected per-case model storage, PostgreSQL with appropriate concurrency controls, paginated case lists, improved accessibility and browser testing, and production deployment hardening. The marker API currently returns a login redirect on session expiry, which the frontend detects as a failed request.

## Credits and Licensing

- **Anatomical meshes:** [BodyParts3D](https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/README_e.html), © The Database Center for Life Science, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Uses generic right femur, tibia, fibula, patella, talus, and calcaneus anatomy.
- **3D rendering:** [Three.js](https://threejs.org/), MIT License.
- **Patient data:** Fictional demonstration records only.

## AI Usage

**Claude Code (VSCode)** was used as research, documentation, and quality-assurance aids.

- **Research and planning:**  Identifying the BodyParts3D dataset, selecting anatomical models, and preparing asset extraction steps.
- **Implementation guidance:** Suggested debugging approaches, security improvements, viewer interaction fixes, and marker-persistence edge cases.
- **Code review and testing:** Django settings, CSRF, API validation, audit history, 3D rendering, and regression-test coverage.
- **Independent QA:** Claude Code (VScode) ran automated tests, exercised application workflows in Chrome, and reported potential defects which i manually rechecked and fixed bugs.
- **Documentation:** Claude Code (VSCode) assisted in organizing, and refining this README

AI recommendations and documentation were reviewed for accuracy against the implementation. Functionality was validated using Django tests, manual browser checks, and GitHub Actions CI. I reviewed the application code and can explain, troubleshoot, and modify its implementation.