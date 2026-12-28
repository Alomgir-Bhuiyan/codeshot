# Security Policy

## Supported Versions

Only the latest release line of `codeshot` receives security updates.

| Version | Supported |
| --- | --- |
| 1.0.x | Yes |
| < 1.0 | No |

## Reporting a Vulnerability

Please **do not** open a public issue for security problems.

Use GitHub's private vulnerability reporting on this repository:
**Security tab → Report a vulnerability** (opens a private advisory to the maintainers).

If private reporting is unavailable, email the maintainer directly at
alomgirbhuiyan16@gmail.com with "codeshot security" in the subject line.

Include as much of the following as you can:

- A description of the vulnerability and its potential impact
- The affected version of `codeshot`, Python, Pillow, and Pygments
- Steps to reproduce, including a minimal JSON config if relevant
- Any suggested mitigation or fix

## Response Timeline

- **Acknowledgement**: within 48 hours of receiving the report.
- **Triage and status update**: within 7 days, including whether the issue is accepted.
- **Fix and coordinated disclosure**: we will work with the reporter on a fix, publish a
  patched release, and credit the reporter in the release notes unless anonymity is requested.

## Scope and Notes

`codeshot` is an offline CLI/library that reads user-supplied JSON and image/font files using
Pillow and Pygments. Potential issues of interest include unsafe file/path handling, arbitrary
code execution through crafted config values, resource exhaustion from extreme image dimensions,
and vulnerabilities in pinned dependencies.

Please avoid submitting reports that only describe missing security headers on static GitHub Pages
or generic dependency scanner findings without a reproducible impact on this project.
