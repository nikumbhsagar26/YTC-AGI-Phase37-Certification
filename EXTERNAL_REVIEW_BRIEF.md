# YTC-AGI External Independent Review Brief

## Purpose

YTC-AGI is seeking independent, evidence-based feedback on three separate work areas. This is a request for review, not a claim of endorsement, certification, partnership, or employment by any company or institution.

The project is Founder-led. Reviewers are invited to provide scoped findings; the Founder retains authority over project decisions and repository merges.

## Review package A — YTC-AGI architecture

**Suitable expertise:** AI systems architecture, machine learning systems, cognitive architectures, agentic systems, software architecture, and research methodology.

**Questions for the reviewer**
1. Is the current architecture description internally coherent and technically specific?
2. Which capabilities are implemented, prototyped, planned, or only research hypotheses?
3. What are the key architectural gaps, dependencies, and untested assumptions?
4. Should the project pursue a custom neural-network direction, a broader cognitive architecture using existing models as components, or a hybrid approach? What evidence would decide this?
5. What minimal experiments would distinguish these alternatives?
6. What safety, reliability, evaluation, and scaling risks should be addressed before expanding the system?

**Expected output:** written architecture critique, evidence gaps, prioritized experiments, and a risk-ranked recommendation. Do not assume AGI capability has been demonstrated.

## Review package B — YTC-IQ research

**Suitable expertise:** psychometrics, educational and psychological measurement, statistics, test design, item-response theory, construct validity, reliability analysis, fairness, and AI evaluation.

**Questions for the reviewer**
1. Are the intended constructs clearly defined and operationalized?
2. Do the schema, rubric, test bank, answer key, and validators align?
3. Is there evidence for content validity, construct validity, reliability, fairness, and reproducibility?
4. Are scoring rules and anchors sufficiently specified to avoid ambiguous or circular scoring?
5. What sample design, baselines, statistical analyses, and independent replication would be required?
6. What claims are justified now, and which must remain explicitly unvalidated?

**Expected output:** measurement-methodology review, validity/reliability gaps, recommended analyses and studies, and a list of claims that should not yet be made. YTC-IQ must not be described as a validated universal human IQ measure without appropriate evidence.

## Review package C — Phase 37 technical reliability

**Suitable expertise:** senior Python engineering, CI systems, Windows/macOS/Linux process management, filesystem security, concurrency, crash recovery, and software testing.

**Known investigation areas**
- macOS temporary-directory and /var symlink path handling.
- macOS contention test where workers did not produce the expected winner.
- Windows process identity / WaitForSingleObject access-denied behavior.
- Windows child-process diagnostic where process creation evidence was incomplete.

**Questions for the reviewer**
1. Can each reported failure be reproduced from the exact source revision and environment?
2. Are root causes correctly distinguished from symptoms?
3. Are proposed fixes safe across supported operating systems and Python versions?
4. Do tests cover race conditions, cleanup ownership, crash recovery, permissions, and failure injection?
5. What evidence is required before claiming cross-platform certification?
6. Are security boundaries and fail-closed behaviors correct?

**Expected output:** reproduction notes, root-cause analysis, severity-ranked findings, test recommendations, and a clear pass/fail/blocked assessment per platform. Do not infer full certification from partial passing jobs.

## Evidence and access boundaries

Before a review begins, the Founder must provide a versioned review packet containing the exact commit or archive, relevant source files, test logs, environment details, known limitations, and review questions. Reviewers should not infer that all project materials are present in the public Phase 37 repository.

- Review only the materials explicitly supplied for the assigned scope.
- Do not request passwords, access tokens, signing keys, production credentials, or unnecessary personal data.
- Do not make changes to the official repository unless separately authorized in writing.
- Do not run workflows, consume paid CI resources, or trigger expensive infrastructure without explicit approval.
- Report any suspected vulnerability privately to the Founder before public disclosure.
- Disclose conflicts of interest and distinguish verified findings from hypotheses.

## Review process

1. The Founder selects a candidate based on relevant, verifiable expertise.
2. The candidate discloses conflicts and confirms availability.
3. The Founder posts a written authorization naming the reviewer, scope, exact materials/commit, access level, and deadline.
4. The reviewer confirms the scope and performs a read-only review by default.
5. The reviewer submits a written report with evidence, methods, limitations, and prioritized findings.
6. The Founder records acceptance, follow-up work, or closure. A review is not an endorsement or certification.

## Outreach priority

The initial search prioritizes US-based experts and institutions, while remaining open to qualified reviewers worldwide. Academic labs, independent researchers, and company researchers may be approached. A company employee cannot represent their employer or commit company resources without appropriate authorization.

## Status

**Reviewers not yet appointed. No external review, endorsement, partnership, or certification is claimed by this document.**
