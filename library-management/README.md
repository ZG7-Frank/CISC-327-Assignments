# Library Management System (LMS)

A small Flask REST API for tracking books, members, and loans. Data is stored
**in memory** (plain Python objects, no database) and is reset every time the
app restarts — this project is meant to run before you've covered databases.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`.

## Web UI

Open `http://127.0.0.1:5000/` in a browser for a basic HTML front end (plain
forms and tables, no JavaScript) to add/delete books and members, and check
books in/out:

| Page | Path |
|---|---|
| Home | `/` |
| Books | `/ui/books` |
| Members | `/ui/members` |
| Loans | `/ui/loans` |

This UI is separate from the JSON API below — it's there so you can see the
app working without a REST client, and calls the same in-memory store.

## Entities

- **Book**: `id, title, author, isbn, total_copies, available_copies`
- **Member**: `id, name, email, membership_date`
- **Loan**: `id, book_id, member_id, loan_date, due_date, return_date`

## JSON API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/books` | List all books |
| POST | `/books` | Create a book |
| GET | `/books/<id>` | Get one book |
| PUT | `/books/<id>` | Update a book |
| DELETE | `/books/<id>` | Delete a book |
| GET | `/members` | List all members |
| POST | `/members` | Create a member |
| GET | `/members/<id>` | Get one member |
| PUT | `/members/<id>` | Update a member |
| DELETE | `/members/<id>` | Delete a member |
| POST | `/loans` | Check out a book (`book_id`, `member_id`); returns 400 when no copies are available |
| PUT | `/loans/<id>/return` | Return a loaned book |
| GET | `/loans?member_id=&book_id=` | Look up loans |
| POST | `/loans/<id>/reminder` | Request a simulated reminder for an active loan due in 1–3 days. Returns `loan_id` and `notified`. |

If the simulator reports a failed send, the endpoint returns "notified": false and leaves the loan unchanged.

### Loan filtering

Use `GET /loans?member_id=2` to retrieve loans belonging to member 2, or `GET /loans?book_id=3` to retrieve loans for book 3.

When both parameters are supplied, a loan must match both values. A lookup with no matching loans returns HTTP 200 with `[]`. Results include both active and returned loans.

These filters use internal member IDs. They do not provide library-card authentication or access control.



### Checkout availability

Both `POST /loans` and the checkout form at `/ui/loans` require at least one available copy. When `available_copies <= 0`, checkout returns HTTP 400, creates no loan, and leaves book availability unchanged.

The JSON API returns `{"error": "No copies available"}`. The web form displays `No copies available`. Successful API checkouts return HTTP 201, and successful form checkouts redirect to the Loans page.

## Testing prerequisites

Run the following commands from the `library-management` directory.

For local execution and browser testing, use Python 3.12 or newer and
activate the project's virtual environment:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```

For container execution, install and start Docker Desktop.

The application uses port 5000. Stop any existing local Flask server before
starting a container on that port. On macOS, AirPlay Receiver may also occupy
port 5000; temporarily disable it in System Settings if necessary.

## E2E tests against the local application

In one terminal, activate the virtual environment and start Flask:

```bash
source .venv/bin/activate
python run.py
```

In another terminal, activate the same environment and run:

```bash
source .venv/bin/activate
python -m pytest tests/e2e -v --headed
```

The four scenarios cover:

- Adding and deleting a book.
- Rejecting member registration with an invalid email.
- Checking out and returning a book.
- Rejecting checkout when no copies are available.

Each scenario creates its own required data through the web interface.
Tests use unique names and do not depend on records created by other tests.

To run the complete test suite while the application is running:

```bash
python -m pytest -q
```

## Build and run with Docker

Stop the local Flask server with Control+C before starting the container.

Build the image:

```bash
docker build -t cisc327-a4 .
```

Start the container:

```bash
docker run --rm -d --name cisc327-a4-app -p 5000:5000 cisc327-a4
```

Flask listens on `0.0.0.0:5000` inside the container. The port mapping makes
the application accessible at http://127.0.0.1:5000 on the host.

Verify container execution and HTTP access:

```bash
docker ps
curl -I http://127.0.0.1:5000/
```

With the host virtual environment active, run the unchanged E2E suite:

```bash
python -m pytest tests/e2e -v --headed
```

Stop the container:

```bash
docker stop cisc327-a4-app
```

## Published Docker image

Docker Hub repository:
https://hub.docker.com/r/frankzg7/cisc327-a4

Download and run the published image:

```bash
docker pull frankzg7/cisc327-a4:latest
docker run --rm -d --name cisc327-a4-hub -p 5000:5000 frankzg7/cisc327-a4:latest
```

Open http://127.0.0.1:5000 to use the application.

Stop it with:

```bash
docker stop cisc327-a4-hub
```

## Data lifetime

Books, members, loans, reservations, and simulated notification history
are stored in memory. Data is lost when the application process stops.
Starting a new container does not restore previous records.

The `--rm` option removes the container after it stops. The built image
remains available.

## Assignment 4 verification

The same four E2E scenarios passed against both environments:

| Environment | Result |
|---|---|
| Local Flask application | 4 passed |
| Containerized Flask application | 4 passed |

The full local suite produced 65 passed and 3 expected failures. The expected
failures document existing defects retained from previous assignments.