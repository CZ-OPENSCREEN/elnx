To report a security vulnerability privately, open the ELNX Security tab and select "Report a vulnerability".

https://github.com/CZ-OPENSCREEN/elnx/security

Include the affected ELNX version or commit, the steps you took, and the impact you observed.

---

## ELNX threat model

- Confidentiality, integrity, and persistent outages are in scope. Denial of service alone is out of scope if rebooting and restricting network access resolves it.
- Only authenticated and activated users with active accounts may access protected ELNX data and functions. Bypassing an authentication factor is in scope.
- All active users are trusted within ELNX. Bypassing roles or object permissions alone is currently out of scope.
- All users (including superusers) are confined to ELNX. Executing arbitrary code on the server through ELNX is in scope.
- Version, configuration, or source code disclosure is not in scope. User enumeration is not in scope.

Even if a vulnerability is not in scope, we will consider fixing it as an ordinary bug.
Please report it as GitHub issue: https://github.com/CZ-OPENSCREEN/elnx/issues

