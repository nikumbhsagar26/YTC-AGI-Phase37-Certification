# YTC-AGI
### Research and Development Project — Phase 37 Native Platform Certification

**Repository:** `YTC-AGI-Phase37-Certification`  
**Default branch:** `main`  
**Long-term direction:** Research and engineering toward Artificial General Intelligence (AGI)

> **Status:** Experimental research and development. YTC-AGI is not presented as a completed AGI system, a production-ready autonomous agent, or a scientifically validated measure of general intelligence. Statements below distinguish existing work, ongoing work, and future research.

## 1. About YTC-AGI

YTC-AGI is a long-term independent research and engineering project exploring foundations for increasingly capable, reliable, memory-enabled and reasoning-oriented AI systems. Its long-term ambition is AGI research; this is a research direction, not a claim that AGI has been achieved.

The project explores engineering reliability, memory/runtime experiments, IQ-related evaluation work, and future research into reasoning, learning, planning and agent capabilities.

## 2. What this repository contains

This public repository is specifically the **Phase 37 Native Platform Certification and Cross-Platform Testing** repository. It is a focused reliability/certification snapshot, not a single integrated implementation of every YTC-AGI research component.

Visible Phase 37 code includes:

- `phase35_migration_validation.py`
- `phase36_security_hardening.py`
- `phase37_ci_runner.py`
- `phase37_crash_recovery.py`
- `phase37_integration_smoke.py`
- `phase37_process_contention_certification.py`
- Windows owner-diagnostic code
- `run_phase37_tests.py`
- Test code and GitHub Actions workflow configuration under `.github/workflows/`

## 3. Development represented in the project

The project materials and the separately supplied prototype archive reviewed during documentation include the following workstreams. The prototype archive is not part of this Phase 37 GitHub repository unless its files are separately committed. Their presence as code, specifications or test assets does not automatically mean every component is integrated into this repository or has passed independent end-to-end validation.

### 3.1 Engineering and reliability foundations

Prototype work includes data-contract and migration components, migration edge-case tests, integrity-management experiments, versioned backup/recovery components, failure-injection tests and crash-consistency testing.

### 3.2 YTC-IQ — Active Development / Research

**YTC-IQ is an active development and research workstream.** The project materials include staged work such as:

- IQ1A — schema/specification and validation assets.
- IQ1B — scoring-rubric and rubric-validator assets.
- IQ1C — test-bank, answer-key and validator assets.
- IQ1D — validation and audit assets.
- IQ1E — engine design and integrity-design revisions.
- IQ1F — rubric compatibility, scoring anchors, source audit, remediation and release-gate materials.
- YTC-IQ runtime candidate versions and verification/checklist materials.

Work on YTC-IQ is ongoing. The current integration, runtime maturity and release status of each component must be confirmed against the latest code and test evidence before being described as complete. These are experimental evaluation components—not proof of human-level IQ, general intelligence or a scientifically validated universal intelligence score.

### 3.3 Memory/runtime experiments

The supplied project materials include YIQ-A-MEM-001 and YIQ-A-MEM-002 workstreams, including functional/runtime adapter candidates, prompt-response scoring and edge-case test runners, integration test assets and supporting outputs. The maturity and integration status of each candidate must be assessed separately.

## 4. Phase 37 — current certification status

Phase 37 focuses on native-platform reliability and cross-platform certification, including migration validation, security hardening, crash recovery, process contention and integration smoke tests.

### Known issues from the latest reviewed audit

| Area | Finding | Current interpretation |
|---|---|---|
| macOS temporary paths | Strict symlink validation rejects a `/var` path that resolves through `/private/var` | Test path handling needs a safe, test-scoped correction and revalidation |
| macOS process contention | Contention tests failed before intended lock/concurrency behavior could be fully demonstrated | Concurrency correctness remains unproven on this path |
| Windows process identity | Native process inspection encountered `WaitForSingleObject` access-denied behavior (`WinError 5`) | Windows owner-identity/recovery path needs investigation |
| Windows child-process diagnostic | A diagnostic run stopped after the child-process start checkpoint; the precise `Popen` failure was not captured | Better exception and OS-error capture is required |

Within the reviewed Batch 26 evidence, Ubuntu Python 3.11 and Python 3.13 each recorded 5/5 passing test cases. This result applies only to those recorded jobs and test scopes; it does not establish full platform certification. Platform-specific failures remain, and not all historical artifacts have been independently rescanned to the same depth.

**Audit limitation:** The reviewed artifact inventory contained 462 artifacts. The reconciled unique-ID coverage recorded in the previous audit was 150 of 462 (32.47%). This is not a claim that all 462 artifacts, all source files or the entire repository have been fully audited. Historical batches were not all independently rechecked to an identical standard.

**Phase 37 status: In Progress — cross-platform certification is not complete.**

## 5. Current development priorities

1. Investigate and safely address the macOS temporary-path/symlink test failure without weakening production security checks.
2. Re-run relevant macOS contention tests after isolating the path issue.
3. Investigate Windows native process identity and access-denied behavior.
4. Capture the exact Windows child-process creation exception and OS error.
5. Revalidate crash recovery, process contention and integration behavior on supported platforms.
6. Reconcile test evidence and publish a platform-by-platform certification report.
7. Open a documented architecture research track comparing custom neural-network, broader cognitive-architecture and hybrid approaches.

## 6. Architecture research direction — an open question

A major YTC-AGI research and design question remains open:

**Should YTC eventually develop its own neural-network architecture (potentially comparable in role to Transformer-based architectures), or use existing neural-network/Transformer models as components within a broader cognitive architecture?**

These are different directions. The project has not yet declared either one as its final architecture. Research should compare:

1. **Custom neural-network direction:** feasibility of researching and building a trainable YTC neural architecture, including required capabilities, data, compute, training methods and evaluation.
2. **Broader cognitive-architecture direction:** integrating existing or future neural models with explicit memory, reasoning, planning, tools, learning, verification and control components.
3. **Hybrid direction:** using existing models initially while researching specialized YTC neural components over time.

This decision requires documented requirements, literature review, prototype comparisons, measurable evaluation criteria, resource estimates and technical review. No claim is made that YTC currently has a Transformer replacement, proprietary foundation model or complete cognitive architecture.

**Status: Open Research / Planned Design Work.**

## 7. Planned research and development roadmap

The following are future objectives, not claims of completed functionality.

### Reasoning and problem solving
- Multi-step reasoning and task decomposition.
- Evidence-aware answers and uncertainty handling.
- Error detection, correction and self-evaluation.
- Evaluation across diverse task types.

### Memory and knowledge
- Short-term and long-term memory designs.
- Memory retrieval, updating and provenance.
- Conflict handling, retention and forgetting policies.
- Accuracy and resistance-to-corruption testing.

### Learning and adaptation
- Controlled learning from feedback and experience.
- Regression-safe updates.
- Generalization and catastrophic-forgetting evaluation.
- Human oversight for consequential changes.

### Planning and task execution
- Goal decomposition and planning.
- Tool orchestration with permission boundaries.
- Monitoring, recovery and auditable execution.
- Safe stopping and escalation when confidence is insufficient.

### Multi-agent collaboration
- Specialized agents working on bounded tasks.
- Coordination, shared context and conflict resolution.
- Permission and approval workflows.
- Independent evaluation of collaboration quality.

### Evaluation and scientific validation
- Reproducible benchmarks and datasets.
- Baselines and comparison methodology.
- Independent review and documented limitations.
- Separation between prototype results and validated claims.

## 8. Progress status vocabulary

| Status | Meaning |
|---|---|
| **Completed** | Implementation work is finished, with scope stated |
| **Validated** | The stated behavior passed the specified validation |
| **In Progress** | Active development or investigation |
| **Blocked** | Work cannot proceed until a blocker is resolved |
| **Pending** | Identified work not yet started or completed |
| **Planned** | Future objective, not yet implemented |
| **Research** | Under investigation; outcome not established |

A component may be implemented but not validated. A test passing on one operating system does not establish cross-platform correctness. Reports should identify version, environment, test scope and evidence.

## 9. Collaboration and contribution

YTC-AGI welcomes research discussion and contributions from developers and researchers worldwide.

- Public visibility allows people to inspect this repository.
- Interested contributors can discuss issues and propose changes through GitHub.
- Changes intended for `main` are governed by the repository's active branch rules and Pull Request review requirements.
- Repository access and merge permissions are controlled by the repository owner.
- The project owner's intended collaboration policy is that contributors obtain explicit permission before beginning assigned project work.
- A separate pre-work authorization workflow enforcing that policy is **not yet implemented**. A Pull Request approval rule is not the same as pre-work authorization, and public repository visibility cannot prevent people from independently forking or experimenting with their own copies.

Before starting substantial work intended for the official project, contributors should open an issue describing the proposed task and wait for explicit permission from the project owner. Until a dedicated workflow exists, this is a human-managed coordination process, not an automated access-control mechanism.

## 10. Research integrity and limitations

- Planned capabilities are not described as implemented capabilities.
- Prototype code is not described as production-ready without appropriate evidence.
- Test results are reported with their platform and scope.
- Known failures and unresolved risks are disclosed.
- IQ-related tools are experimental evaluation components, not validated measures of general intelligence.
- AGI remains the long-term research objective; no AGI-achievement claim is made.

## 11. Getting started

This repository is currently a Phase 37 certification snapshot, not a packaged end-user YTC-AGI application.

For initial exploration:

1. Browse the Phase 37 Python source files.
2. Review tests and workflow definitions under `.github/workflows/`.
3. Read relevant source and test files before running anything.
4. Check the known issues above before interpreting test results.

A verified, supported end-user installation procedure has not yet been established for this repository snapshot, so no one-command setup instructions are provided here.

## 12. Ownership, licensing and use

No `LICENSE` file was found in the repository's `main` branch when this README revision was reviewed. This README does not add or select an open-source license, grant additional usage rights or create a new collaboration agreement. Public visibility by itself should not be assumed to grant broad reuse or redistribution rights. The project owner should obtain appropriate legal guidance and add an explicit license if reuse or contribution terms are to be defined.

## 13. Project direction

YTC-AGI aims to progress through disciplined engineering, transparent research, reproducible testing and responsible collaboration. The immediate focus is to establish reliable foundations and document what works, what remains unresolved and what evidence is still needed. The long-term direction is to investigate whether these foundations can support increasingly general and capable AI systems.

---

**Repository:** https://github.com/nikumbhsagar26/YTC-AGI-Phase37-Certification  
**Documentation status:** Initial project overview. Detailed architecture decision records, YTC-IQ progress reports, research records, test reports and roadmap documents should be maintained separately as verified.
