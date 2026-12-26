"""Plain data shapes shared by the collector, judge and runner.

A hole is one old security problem that was already fixed in public.
Nothing in here talks to the network or runs package code.
"""
from dataclasses import dataclass, field


@dataclass
class Range:
    """One affected stretch of versions, from OSV range events.

    ``introduced`` is the first bad version, or "0" for "from the start".
    ``fixed`` is the first good version after it, or None if OSV lists
    no fix for this stretch. ``last_affected`` is the last bad version
    when OSV gives that instead of a fix.
    """

    introduced: str = "0"
    fixed: str | None = None
    last_affected: str | None = None


@dataclass
class Hole:
    """One hole, after records that share an alias are joined."""

    id: str
    aliases: list[str] = field(default_factory=list)
    summary: str = ""
    details: str = ""
    ranges: list[Range] = field(default_factory=list)
    versions: list[str] = field(default_factory=list)
    severity: str | None = None
    fix_links: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    published: str | None = None
    modified: str | None = None


@dataclass
class Pair:
    """One test pair: the last bad version and the fixed version."""

    bad: str
    fixed: str
    bad_installable: bool = True
    fixed_installable: bool = True

    @property
    def installable(self) -> bool:
        return self.bad_installable and self.fixed_installable


@dataclass
class Reading:
    """What one check said about one version, one time."""

    state: str  # "open", "closed" or "cannot_test"
    control: bool = False
    saw: str = ""
