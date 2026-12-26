# Safety

Checks run only in a sealed container: no network, read-only code,
dropped capabilities, time limit. The pull request code is never run
on the runner itself.

Known limit: a pull request can edit the workflow file itself. The
owner of a project should require review for changes to `.github/`
and `.relapse/`, and make the Relapse check a required status check.
