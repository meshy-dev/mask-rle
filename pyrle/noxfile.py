import os

import nox
from nox import Session
from nox.command import CommandFailed

os.environ.update({"PDM_IGNORE_SAVED_PYTHON": "1"})


@nox.session(python=False)
def shell_completion(session: Session):
    shell = os.getenv("SHELL")
    if shell is None or "bash" in shell:
        session.log('eval "$(register-python-argcomplete nox)"')
    elif "zsh" in shell:
        session.log("autoload -U bashcompinit")
        session.log("bashcompinit")
        session.log('eval "$(register-python-argcomplete nox)"')
    elif "tcsh" in shell:
        session.log("eval `register-python-argcomplete --shell tcsh nox`")
    elif "fish" in shell:
        session.log("register-python-argcomplete --shell fish nox | .")
    else:
        session.log('eval "$(register-python-argcomplete nox)"')


@nox.session(python=False)
def clean(session: Session):
    session.run(
        "rm",
        "-rf",
        ".mypy_cache",
        ".pytype",
        ".pytest_cache",
        ".pytype_output",
        ".ruff_cache",
        "build",
        "dist",
        "html_cov",
        "html_doc",
        "logs",
        external=True,
    )
    session.run(
        "sh",
        "-c",
        "find . | grep -E '(__pycache__|\.pyc|\.pyo$$)' | xargs rm -rf",
        external=True,
    )


SOURCES = ["noxfile.py", "src"]
SOURCES_WITH_TESTS = ["tests", *SOURCES]


@nox.session(python=False)
def format(session: Session):
    try:
        session.run("taplo", "format", "pyproject.toml", external=True)
    except CommandFailed:
        session.warn(
            "Seems that `taplo` is not found, skip formatting `pyproject.toml`. "
            "(Refer to https://taplo.tamasfe.dev/ for information on how to install "
            "`taplo`)"
        )
    session.run("autoflake", "--version")
    session.run("autoflake", *SOURCES_WITH_TESTS)
    session.run("ruff", "--version")
    session.run("ruff", "check", "--select", "I", "--fix", *SOURCES_WITH_TESTS)
    session.run("ruff", "format", *SOURCES_WITH_TESTS)


@nox.session(python=False)
def format_check(session: Session):
    try:
        session.run("taplo", "lint", "pyproject.toml", external=True)
    except CommandFailed:
        session.warn(
            "Seems that `taplo` is not found, skip checking `pyproject.toml`. "
            "(Refer to https://taplo.tamasfe.dev/ for information on how to install "
            "`taplo`)"
        )
    session.run("autoflake", "--version")
    session.run("autoflake", "--check-diff", *SOURCES_WITH_TESTS)
    session.run("ruff", "--version")
    session.run("ruff", "check", "--select", "I", "--diff", *SOURCES_WITH_TESTS)
    session.run("ruff", "format", "--check", "--diff", *SOURCES_WITH_TESTS)


@nox.session(python=False)
def lint(session: Session):
    session.run("pyright", "--version")
    session.run("pyright", *SOURCES)
    format_check(session)
