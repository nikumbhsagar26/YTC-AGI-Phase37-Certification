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

## 5. Roles and decision rights

### Developer / Contributor
- Proposes work and waits for explicit Founder authorization before starting official project work.
- Implements only the approved scope and provides reproducible validation evidence.
- Responds to review findings and does not approve or merge their own PR.

### Independent Reviewer
- Is selected or accepted by the Founder for the specific PR based on relevant technical or research competence.
- Must not be the PR author and should disclose conflicts of interest or material involvement in the change.
- Independently examines the change within the assigned review scope, including correctness, tests, security, reproducibility, and limitations as relevant.
- Records findings as **Approve**, **Request changes**, or **Comment** and explains material concerns.
- Provides advice and review evidence only. A reviewer does not receive merge authority or Repository Admin access by virtue of reviewing.
- An external expert without repository review permission may provide an advisory review in the PR discussion. GitHub's required formal approval may need a reviewer with suitable repository access; the Founder must not grant broad write/admin access solely to obtain a review.

### Founder / Project Owner
- Approves, rejects, narrows, or revokes proposed work.
- Selects reviewers and defines their review scope.
- Resolves disagreements and decides whether review findings have been adequately addressed.
- Retains final acceptance and merge authority for `main`.
- May use an applicable administrative bypass only as a documented exception; bypassing a required approval is not evidence of independent review.

## 6. Review model and risk levels

The default model is **Developer → Independent Reviewer → Founder**. Review depth should be proportionate to risk:

| Change category | Expected review | Final decision |
|---|---|---|
| Documentation / low-risk metadata | Founder review; independent review when claims or policy are consequential | Founder |
| Small isolated bug fix | Independent technical review where practical, plus test evidence | Founder |
| Core runtime, IQ, memory, reasoning, learning, or architecture | Independent technical review and relevant tests; research claims need evidence review | Founder |
| Security, privacy, permissions, credentials, or repository controls | Independent security review before merge; no routine bypass | Founder |
| Major architectural or high-impact changes | More than one relevant expert review where practical, documented rationale and validation | Founder |

For high-risk changes, the Founder should not use an approval bypass to substitute for the independent review. If a suitable reviewer is unavailable, defer the merge or document a deliberate risk exception and its rationale; do not describe the change as independently reviewed.

A review approval is an input to the decision, not a guarantee of correctness and not permission to merge. The Founder may request additional review or reject a PR despite an approval.

For reviewer eligibility, authorization records, access boundaries, and review outcomes, see [Reviewer Selection and Authorization Policy](REVIEWER_SELECTION_AND_AUTHORIZATION.md).\n\n## 7. Review and merge authority

- The Founder controls final acceptance and merge decisions.
- Contributors must respond to review comments and resolve requested changes.
- Required repository branch protections remain in force.
- No contributor may merge their own contribution unless the Founder has explicitly granted that authority for the specific PR.
- Approval of a proposal is not approval of the resulting code. Code review and final merge are separate decisions.

## 8. Current enforcement limits

This policy is currently a **manual, Founder-managed process**. The Issue form and PR template collect information and make the rules visible; they do not technically prevent someone from forking the public repository, creating a branch, or opening an unsolicited PR.

GitHub branch protection governs changes to protected branches; it does not stop independent work in forks. Until a separately reviewed automation or access-control design is implemented, the Founder must record authorization decisions in proposal Issues and enforce this policy through repository permissions and PR review.

No new GitHub Actions workflow is introduced by this policy. Existing workflows are not changed or triggered by these documentation templates.

## 9. Contributor acknowledgement

By submitting a proposal or PR, you acknowledge that:
- you will wait for explicit Founder authorization before starting official project work;
- you will stay within the approved scope;
- you will not claim independent work is officially accepted or integrated until the Founder merges it;
- you will disclose limitations and test evidence honestly.
