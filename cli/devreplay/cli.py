import json
import os
import re
from pathlib import Path
from platform import python_version, system

import httpx
import keyring
import typer

app = typer.Typer(help="DevReplay AI command-line debugging tools")
SERVICE_NAME = "devreplay-ai"
ACCESS_TOKEN_KEY = "access-token"
REFRESH_TOKEN_KEY = "refresh-token"


def api_url() -> str:
    return os.getenv("DEVREPLAY_API_URL", "http://localhost:8000").rstrip("/")


def load_token(key: str = ACCESS_TOKEN_KEY) -> str:
    env_token = os.getenv("DEVREPLAY_TOKEN")
    if key == ACCESS_TOKEN_KEY and env_token:
        return env_token
    try:
        return keyring.get_password(SERVICE_NAME, key) or ""
    except keyring.errors.KeyringError as exc:
        typer.echo(f"Secure credential storage is unavailable: {exc}", err=True)
        raise typer.Exit(code=1) from exc


def headers() -> dict[str, str]:
    token = load_token()
    return {"Authorization": f"Bearer {token}"} if token else {}


def redact(text: str) -> str:
    text = re.sub(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s]+", r"\1=<redacted>", text)
    text = re.sub(r"(?i)bearer\s+[A-Za-z0-9._-]+", "Bearer <redacted>", text)
    text = re.sub(r"(?i)(postgres(?:ql)?://)[^/\s]+@", r"\1<credentials>@", text)
    return text


def check_response(response: httpx.Response) -> None:
    if response.status_code >= 400:
        typer.echo(f"API error ({response.status_code}): {response.text}", err=True)
        raise typer.Exit(code=1)


@app.command()
def analyze(file: Path) -> None:
    """Analyze a local error log after redacting common secrets."""
    if not file.is_file():
        raise typer.BadParameter(f"File not found: {file}")
    text = redact(file.read_text(errors="replace")[:500_000])
    if not typer.confirm("Upload the redacted log to your DevReplay account?"):
        raise typer.Abort()
    response = httpx.post(
        f"{api_url()}/api/v1/analysis/explain",
        json={"error_text": text},
        headers=headers(),
        timeout=30,
    )
    check_response(response)
    typer.echo(json.dumps(response.json(), indent=2))


@app.command()
def capture(project: Path = typer.Option(..., "--project", exists=True, file_okay=False, dir_okay=True)) -> None:
    """Capture an error for a project; no project files are scanned."""
    project_path = project.resolve()
    title = typer.prompt("Short error title")
    language = typer.prompt("Language", default="Python")
    error_text = redact(typer.prompt("Paste error message"))
    stack_trace = redact(typer.prompt("Stack trace (optional)", default=""))
    include_runtime = typer.confirm("Include this CLI's OS and Python version?")
    environment = (
        json.dumps({"os": system(), "python": python_version()})
        if include_runtime
        else None
    )
    if not typer.confirm("Upload this sanitized debugging session?"):
        raise typer.Abort()
    response = httpx.post(
        f"{api_url()}/api/v1/sessions",
        headers=headers(),
        json={
            "project_name": project_path.name,
            "title": title,
            "language": language,
            "error_text": error_text,
            "stack_trace": stack_trace or None,
            "environment": environment,
        },
        timeout=30,
    )
    check_response(response)
    item = response.json()
    typer.echo(f"Captured session {item['id']}: {item['title']}")


@app.command()
def history() -> None:
    """List debugging sessions."""
    response = httpx.get(f"{api_url()}/api/v1/sessions", headers=headers(), timeout=30)
    check_response(response)
    for item in response.json():
        typer.echo(f"{item['id']}  {item['status']:<8} {item['title']}")


@app.command()
def search(query: str) -> None:
    """Search the engineering knowledge base."""
    response = httpx.get(
        f"{api_url()}/api/v1/knowledge/search",
        params={"q": query},
        headers=headers(),
        timeout=30,
    )
    check_response(response)
    for item in response.json():
        verified = "verified" if item["verified"] else "unverified"
        typer.echo(f"{item['id']}  {verified:<10} {item['title']}")


@app.command()
def report(session_id: str, output: Path = typer.Option(Path("devreplay-report.md"), "--output")) -> None:
    """Generate an instruction-only report package for a session."""
    session_response = httpx.get(
        f"{api_url()}/api/v1/sessions/{session_id}",
        headers=headers(),
        timeout=30,
    )
    check_response(session_response)
    item = session_response.json()
    steps = typer.prompt("Reproduction steps to include", default="Not provided")
    job_response = httpx.post(
        f"{api_url()}/api/v1/reproduction/create",
        headers=headers(),
        json={
            "session_id": session_id,
            "reproduction_steps": redact(steps),
            "environment_metadata": {},
        },
        timeout=30,
    )
    check_response(job_response)
    job_id = job_response.json()["id"]
    response = httpx.get(
        f"{api_url()}/api/v1/reproduction/{job_id}/report",
        headers=headers(),
        timeout=30,
    )
    check_response(response)
    output.write_text(response.text, encoding="utf-8")
    typer.echo(f"Report saved to {output.resolve()}. No test command was executed.")


@app.command()
def login(email: str, password: str = typer.Option(..., prompt=True, hide_input=True)) -> None:
    """Authenticate and store tokens using the operating system keyring."""
    response = httpx.post(
        f"{api_url()}/api/v1/auth/login",
        json={"email": email, "password": password},
        timeout=30,
    )
    check_response(response)
    data = response.json()
    try:
        keyring.set_password(SERVICE_NAME, ACCESS_TOKEN_KEY, data["access_token"])
        keyring.set_password(SERVICE_NAME, REFRESH_TOKEN_KEY, data["refresh_token"])
    except keyring.errors.KeyringError as exc:
        typer.echo(f"Could not store credentials securely: {exc}", err=True)
        raise typer.Exit(code=1) from exc
    typer.echo("Authenticated. Tokens are stored in the OS credential vault.")


@app.command()
def logout() -> None:
    """Revoke this CLI session and remove its credentials."""
    access = load_token()
    refresh = load_token(REFRESH_TOKEN_KEY)
    if access:
        response = httpx.post(
            f"{api_url()}/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {access}"},
            json={"refresh_token": refresh},
            timeout=30,
        )
        check_response(response)
    for key in (ACCESS_TOKEN_KEY, REFRESH_TOKEN_KEY):
        try:
            keyring.delete_password(SERVICE_NAME, key)
        except keyring.errors.PasswordDeleteError:
            pass
    typer.echo("Logged out.")
