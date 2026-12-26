# Safety

Checks run only in a sealed container: no network, read-only code,
dropped capabilities, time limit. The pull request code is never run
on the runner itself.

Known limit: a pull request can edit the workflow file itself. The
owner of a project should require review for changes to `.github/`
and `.relapse/`, and make the Relapse check a required status check.

Relapse is for accidents, not attackers. The check and the pull request
code run in the same Python process inside the container, so a hostile
change could print a fake "closed". Require review for changes to
`.github/` and `.relapse/`.
