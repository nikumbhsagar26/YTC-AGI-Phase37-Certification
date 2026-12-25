# YTC-AGI Contribution and Authorization Policy

## 1. Authority and project boundary

YTC-AGI is a Founder-led research and engineering project. The project owner (Founder) retains authority over official project scope, assignment of work, acceptance of contributions, collaborator access, and merging into the `main` branch.

Public repository visibility permits people to inspect the project and work independently in their own forks. It does not grant permission to represent independent work as an authorized YTC-AGI task, nor does it grant write or administrative access to this repository.

## 2. Mandatory proposal-before-work process

**Do not begin work intended for the official YTC-AGI project until the Founder has explicitly authorized it in the proposal Issue.**

1. Open a **Work Proposal** Issue using the repository's proposal form.
2. Describe the objective, proposed approach, exact files or components affected, risks, dependencies, validation plan, and expected effort.
3. Wait for the Founder to review the proposal.
4. Work is authorized only after the Founder posts an explicit authorization comment in that Issue that identifies:
   - the approved scope and deliverables;
   - the authorized contributor or GitHub account;
   - the permitted branch or fork approach;
   - constraints, exclusions, and validation requirements;
   - an expiry or review point, where appropriate.
5. A proposal submission, acknowledgement, discussion, label, silence, or general positive feedback is **not** authorization. If the scope changes, stop and request renewed approval before proceeding.

The Founder may decline, defer, narrow, or revoke authorization. Do not assume authorization transfers to another person or another task.

## 3. Implementation and repository access

- Contributors should work in a dedicated branch or their own fork, as specified by the Founder.
- Do not push directly to `main`.
- Do not request or use Administrator access for ordinary contribution work.
- Write access is granted only when the Founder determines it is necessary; a fork-based contribution is preferred.
- Do not modify secrets, credentials, repository settings, branch rules, workflows, release settings, or security controls unless the Founder has explicitly authorized that exact change.
- Do not add, enable, or run GitHub Actions workflows as part of a contribution unless the Founder separately authorizes it.
- Keep changes limited to the approved scope. Ask before adding dependencies, changing public interfaces, deleting files, or expanding the task.

## 4. Pull Request requirements

Every contribution to the official repository must be submitted as a Pull Request targeting `main`, unless the Founder documents a different target.

A PR must:
- link the Founder-authorized proposal Issue;
- quote or link the explicit authorization comment;
- explain what changed and why;
- list every materially affected file or component;
- include tests and results, or explain why tests were not run;
- disclose known risks, limitations, and follow-up work;
- confirm that no secrets, private data, or unrelated files are included.

A PR without a valid prior authorization reference may be closed without review. Opening a PR does not itself authorize work or guarantee acceptance.

## 5. Review and merge authority

- The Founder controls final acceptance and merge decisions.
- Contributors must respond to review comments and resolve requested changes.
- Required repository branch protections remain in force.
- No contributor may merge their own contribution unless the Founder has explicitly granted that authority for the specific PR.
- Approval of a proposal is not approval of the resulting code. Code review and final merge are separate decisions.

## 6. Current enforcement limits

This policy is currently a **manual, Founder-managed process**. The Issue form and PR template collect information and make the rules visible; they do not technically prevent someone from forking the public repository, creating a branch, or opening an unsolicited PR.

GitHub branch protection governs changes to protected branches; it does not stop independent work in forks. Until a separately reviewed automation or access-control design is implemented, the Founder must record authorization decisions in proposal Issues and enforce this policy through repository permissions and PR review.

No new GitHub Actions workflow is introduced by this policy. Existing workflows are not changed or triggered by these documentation templates.

## 7. Contributor acknowledgement

By submitting a proposal or PR, you acknowledge that:
- you will wait for explicit Founder authorization before starting official project work;
- you will stay within the approved scope;
- you will not claim independent work is officially accepted or integrated until the Founder merges it;
- you will disclose limitations and test evidence honestly.
