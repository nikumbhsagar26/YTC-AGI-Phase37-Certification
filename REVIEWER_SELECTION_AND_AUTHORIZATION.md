# YTC-AGI Independent Reviewer Selection and Authorization Policy

## 1. Purpose

This policy defines how the Founder selects, authorizes, scopes, and evaluates independent reviewers for work proposed for the official YTC-AGI repository. It separates technical review from project authority.

## 2. Core principles

- The Founder retains project ownership, work authorization, and final merge authority.
- A reviewer provides an independent assessment; review status does not confer repository ownership, write access, administrative access, or merge authority.
- Reviewers receive only the information and access necessary for the assigned review.
- Review depth must be proportionate to technical, security, privacy, and research risk.
- A review is evidence of scrutiny, not a guarantee that software is defect-free or research claims are true.
- No person should review their own contribution or a change where their impartiality is materially compromised.

## 3. Reviewer eligibility and selection criteria

The Founder should assess a candidate against the following criteria before appointment:

1. **Relevant competence:** demonstrable experience in the specific domain being reviewed (for example Python/runtime engineering, operating-system reliability, security, machine learning, cognitive architectures, evaluation methodology, or scientific research).
2. **Evidence of work:** public code, technical writing, research publications, professional experience, reproducible projects, or references that can reasonably support the claimed expertise.
3. **Review capability:** ability to explain findings clearly, distinguish confirmed defects from hypotheses, and provide reproducible evidence.
4. **Independence:** not the PR author; disclose material collaboration, financial interest, personal relationship, or other conflict relevant to the change.
5. **Security and confidentiality:** willingness to avoid requesting secrets or unnecessary private data and to report vulnerabilities responsibly.
6. **Availability and scope fit:** ability to complete the assigned review within the agreed scope and time window.

A title, employer, follower count, GitHub stars, or self-description alone is not sufficient evidence of competence.

## 4. Risk-based reviewer matching

| Change category | Reviewer profile | Minimum review focus |
|---|---|---|
| Documentation / project claims | Technical editor or relevant subject-matter expert | Accuracy, evidence, clear status labels, no unsupported claims |
| Python bug fix / runtime | Experienced Python engineer | Correctness, edge cases, tests, compatibility |
| OS / CI / process reliability | Engineer familiar with the affected operating system and CI environment | Reproduction, process lifecycle, filesystem and permission behavior |
| Security / privacy / access controls | Independent security practitioner | Threat model, privilege boundaries, secrets, abuse cases, least privilege |
| YTC-IQ / scoring / evaluation | Measurement, psychometrics, statistics, or evaluation specialist as appropriate | Construct validity, scoring reliability, bias, reproducibility, limitations |
| Memory / reasoning / learning architecture | Relevant ML, systems, or cognitive-architecture specialist | Architecture assumptions, interfaces, evaluation, failure modes |
| High-impact architecture change | Two or more reviewers with complementary expertise where practical | Design rationale, alternatives, safety, tests, long-term maintainability |

The Founder may require more than one reviewer when a change crosses multiple high-risk domains.

## 5. Reviewer authorization procedure

Reviewer authorization is specific to a person, pull request, scope, and time period. It is not a standing grant.

1. The Founder identifies the PR and the questions that need independent review.
2. The candidate provides a short capability statement and relevant evidence, and discloses conflicts of interest.
3. The Founder records an authorization comment in the PR or linked tracking Issue containing:
   - reviewer GitHub account / identity;
   - PR number and exact review scope;
   - requested review questions and evidence expected;
   - access granted, if any, and why it is necessary;
   - start date and review deadline or check-in;
   - confidentiality and responsible-disclosure expectations, where relevant.
4. The reviewer confirms acceptance of the scope and conflict disclosure.
5. The reviewer submits findings in the PR or an agreed written report.
6. The Founder records whether the review is accepted, additional review is required, or the reviewer authorization is closed.

A review request, invitation, public comment, or informal conversation is not authorization to access private materials or repository write controls.

## 6. Access and permission boundaries

- Prefer public, read-only review of the PR diff and its public evidence.
- Do not grant Repository Admin access for review.
- Do not grant write access merely to obtain a formal GitHub approval. An external expert may provide an advisory review in comments or a written report.
- If GitHub formal approval is required, the Founder should use the narrowest suitable repository permission and verify the reviewer's actual access scope before granting it.
- Never share personal access tokens, passwords, recovery codes, secrets, signing keys, private datasets, or production credentials with a reviewer.
- Private or sensitive material must not be shared unless there is a documented need, suitable legal/privacy basis, and an approved secure channel.
- Remove temporary access when the review is complete or authorization is revoked.

## 7. Review outcomes and decision rights

A reviewer should classify findings as:

- **Approve:** no blocking issue found within the assigned review scope; state what was and was not examined.
- **Request changes:** one or more material issues should be addressed before merge.
- **Comment / Advisory:** observations or suggestions that are not a formal approval.

The reviewer should report:
- files, components, versions, and commit SHA examined;
- review scope and exclusions;
- tests or experiments performed and exact environment;
- findings with severity, reproduction steps, and supporting evidence;
- unresolved questions and limitations;
- conflict-of-interest declaration.

The Founder decides whether findings are resolved and whether the PR is accepted. A GitHub approval is not a substitute for the Founder's final decision. An administrative bypass, if used, must be recorded as a governance exception and must never be described as an independent review.

## 8. Reviewer conduct and revocation

The Founder may pause or revoke reviewer authorization if scope is exceeded, conflicts are undisclosed, confidential information is mishandled, findings are misrepresented, or access is misused. Revocation does not erase the review record. The Founder should document the reason and remove any temporary permissions.

## 9. Current implementation status

This policy is a documented, Founder-managed process. It does not automatically verify credentials, enforce reviewer independence, assign reviewers, or grant/revoke GitHub permissions. Those actions remain manual.

No GitHub Actions workflow, bot, token, or automated permission system is created by this policy. Any future automation must be separately designed, security-reviewed, and explicitly approved by the Founder before implementation.

## 10. Reviewer authorization record template

The Founder may copy and complete this record in the relevant PR or Issue:

- **PR / Issue:**
- **Reviewer identity / GitHub account:**
- **Relevant expertise and evidence checked:**
- **Conflict-of-interest disclosure:**
- **Authorized review scope:**
- **Questions to answer:**
- **Commit SHA / files to examine:**
- **Access granted and justification (if any):**
- **Authorization date:**
- **Review deadline / check-in:**
- **Expected report format:**
- **Authorization status:** Pending / Active / Completed / Revoked
- **Founder's closing decision:**
