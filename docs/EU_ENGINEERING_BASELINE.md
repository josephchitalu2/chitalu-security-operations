# European engineering baseline — scope and evidence

This repository uses selected European legal and technical materials as engineering
references. It is a student portfolio project, not a legal applicability assessment,
certification or compliance attestation.

## References and limits

- **GDPR Article 25:** apply privacy by design/default when personal-data processing
  is within GDPR scope. Prefer synthetic fixtures, minimise data fields and access,
  keep real evidence outside public Git, and define retention/deletion before any
  real-data pilot.
- **NIS2 Directive and Implementing Regulation (EU) 2024/2690:** use risk assessment,
  incident handling, supply-chain security, secure development, vulnerability
  management and effectiveness testing as design prompts. Legal duties depend on
  entity/sector scope and national transposition; a student repo is not automatically
  an in-scope entity.
- **Cyber Resilience Act (EU) 2024/2847:** use secure-by-design, vulnerability
  handling and product lifecycle support as engineering prompts if a product is
  later made available on the EU market. Reporting obligations began on
  11 September 2026; the main obligations apply from 11 December 2027. Product
  classification, manufacturer status and exclusions require separate assessment.
- **ENISA June 2025 NIS2 technical implementation guidance:** non-binding guidance
  for relevant in-scope entities; useful for risk, supply-chain, testing and
  vulnerability-management procedures.
- **GitHub Actions secure-use guidance:** pin actions to full commit SHAs, review
  third-party action source and grant the minimum permissions needed.

## Repository execution controls

1. Use synthetic training data by default. Real personal data, private logs, victim
   information and live evidence remain outside public Git and public AI sessions.
2. Record purpose, owner, source, access, retention and deletion rules before any
   authorised real-data processing.
3. Validate untrusted inputs, bound resource use, test malformed and denied paths,
   and distinguish observation from conclusion.
4. Keep CI read-only unless one job needs a specific write permission; scope that
   permission to that job. Do not expose write credentials to untrusted PR code.
5. Review dependencies and workflow actions; record the tested commit and CI run.
6. Maintain a private vulnerability-reporting channel, supported-version statement,
   remediation record and release notes.
7. Passing tests proves only the behaviours those tests cover. It does not establish
   legal compliance, certification, production security or operational resilience.

## Current project boundaries

Live telemetry, malware execution, external-system response and multi-tenant case
storage are not implied by the existing synthetic/local exercises. Add those
capabilities only with an approved scope, tested isolation, data-handling policy,
access controls, monitoring and recovery plan.
