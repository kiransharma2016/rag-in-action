# RAG test questions: 4 PDFs × 4 questions

All four documents are US government (NIST) publications, which are public domain. Every answer below was checked against the text of the PDF. Page numbers are **PDF page numbers** (what a PDF viewer shows). Where the printed page number differs, it is given as "printed p. N".

Question types:
- **Fact**: one fact from one chunk
- **Multi-part**: several facts that sit close together
- **Multi-hop**: facts from two or more sections or pages
- **Needle**: one small fact in a very large document
- **Negative**: tests whether the system says what the document does *not* do

---

## 1. Zero Trust Architecture: `NIST.SP.800-207.pdf` (NIST SP 800-207, August 2020, 59 pages)

### Q1.1 (Fact)
**What two logical components make up the policy decision point (PDP) in a zero trust architecture, and which one makes the access decision?**

**Expected answer:** The policy engine (PE) and the policy administrator (PA). The policy engine makes and logs the decision to grant, deny or revoke access; the policy administrator executes it by setting up or shutting down the communication path through the policy enforcement point.
**Source:** p. 18 (printed p. 9), section 3
**Must contain:** `policy engine`, `policy administrator`

### Q1.2 (Multi-part)
**How many basic tenets of zero trust does SP 800-207 list, and what does it say about trusting a device because of its network location?**

**Expected answer:** Seven tenets. Tenet 2: all communication is secured regardless of network location; network location alone does not imply trust, and requests from inside the enterprise network must meet the same security requirements as any other.
**Source:** p. 15–16 (printed p. 6–7), section 2.1
**Must contain:** `seven` (or 7), `network location`

### Q1.3 (Multi-hop)
**What approaches to building a zero trust architecture does SP 800-207 describe?**

**Expected answer:** ZTA using enhanced identity governance; ZTA using micro-segmentation; ZTA using network infrastructure and software defined perimeters.
**Source:** p. 20–22 (printed p. 11–13), sections 3.1.1–3.1.3
**Must contain:** `identity governance`, `micro-segmentation`, `software defined perimeter`

### Q1.4 (Negative)
**Is zero trust a single architecture that can be put in place by replacing technology all at once?**

**Expected answer:** No. Zero trust is not a single architecture but a set of guiding principles for workflow, system design and operations. Moving to it is a journey that cannot be done with a wholesale replacement of technology; most enterprises will operate in a hybrid zero trust/perimeter-based mode.
**Source:** p. 10 (printed p. 1), section 1
**Must contain:** `guiding principles`

---

## 2. Cybersecurity Framework 2.0: `NIST.CSWP.29.pdf` (NIST CSWP 29, February 26, 2024, 32 pages)

### Q2.1 (Fact)
**What are the six Functions of the NIST Cybersecurity Framework 2.0, and which one is at the center of the wheel?**

**Expected answer:** Govern, Identify, Protect, Detect, Respond and Recover. Govern is at the center of the wheel because it informs how an organization implements the other five Functions.
**Source:** p. 8–9, section 2 and Fig. 2
**Must contain:** all six Function names

### Q2.2 (Multi-part)
**What are the CSF Tiers, in order from 1 to 4?**

**Expected answer:** Partial (Tier 1), Risk Informed (Tier 2), Repeatable (Tier 3) and Adaptive (Tier 4).
**Source:** p. 12, section 3
**Must contain:** `partial`, `risk informed`, `repeatable`, `adaptive`

### Q2.3 (Negative)
**Does the CSF tell organizations exactly how to achieve its outcomes?**

**Expected answer:** No. The CSF does not prescribe how outcomes should be achieved. It links to online resources that give guidance on practices and controls.
**Source:** p. 2, abstract
**Must contain:** "not prescribe" (or an equivalent)

### Q2.4 (Fact)
**When was CSF 2.0 published?**

**Expected answer:** February 26, 2024.
**Source:** p. 1, title page
**Must contain:** `February 26, 2024`

---

## 3. NIST AI Risk Management Framework 1.0: `NIST.AI.100-1.pdf` (January 2023)

### Q3.1 (Fact)
**What are the four functions of the AI RMF Core, and which one is cross-cutting?**

**Expected answer:** GOVERN, MAP, MEASURE and MANAGE. GOVERN is the cross-cutting function: it informs and is built into the other three.
**Source:** p. 25 (printed p. 20), section 5 and Fig. 5; also p. 8 (printed p. 3)
**Must contain:** `GOVERN`, `MAP`, `MEASURE`, `MANAGE`, GOVERN = cross-cutting

### Q3.2 (Multi-part)
**List the characteristics of trustworthy AI in the AI RMF. Which one is the base for the others?**

**Expected answer:** Valid and reliable; safe; secure and resilient; accountable and transparent; explainable and interpretable; privacy-enhanced; fair with harmful bias managed. **Valid & reliable** is a necessary condition and the base for the others. Accountable & transparent relates to all the other characteristics.
**Source:** p. 17 (printed p. 12), section 3 and Fig. 4
**Must contain:** all 7 characteristics; "valid and reliable" as the base

### Q3.3 (Negative + follow-up)
**Does the AI RMF set an acceptable level of risk (risk tolerance) for organizations? What should happen if a system presents unacceptable negative risk?**

**Expected answer:** No. The AI RMF can be used to prioritize risk, but it does **not prescribe risk tolerance**. Risk tolerance (the organization's readiness to bear risk to reach its objectives) is contextual and specific to the use case. Where significant negative impacts are imminent, severe harms are occurring, or catastrophic risks are present, development and deployment should stop in a safe manner until the risks can be managed.
**Source:** p. 12 (printed p. 7), section 1.2.2; p. 13 (printed p. 8), section 1.2.3
**Must contain:** "does not prescribe", stop / cease safely

### Q3.4 (Fact, front matter)
**When does NIST expect a formal review of the AI RMF, and how are versions numbered?**

**Expected answer:** A review with formal input from the AI community is expected no later than 2028. Versions use a two-number system: the first number is the generation (e.g. 1.0) and changes only with major revisions; minor revisions are tracked as ".n".
**Source:** p. 3 (unnumbered front matter, before the table of contents)
**Must contain:** `2028`, two-number versioning

---

---

## 4. Security and Privacy Controls: `NIST.SP.800-53r5.pdf` (NIST SP 800-53 Rev. 5, 492 pages)

### Q4.1 (Fact)
**How many control families does SP 800-53 Rev. 5 have, and how is each family identified?**

**Expected answer:** 20 families. A unique two-character identifier marks each family (for example PS for Personnel Security).
**Source:** p. 35 (printed p. 8), section 2.2 and Table 1
**Must contain:** `20`, `two-character`

### Q4.2 (Multi-part)
**Which three control families address federal requirements that emerged after FIPS 200?**

**Expected answer:** Program Management (PM), PII Processing and Transparency (PT), and Supply Chain Risk Management (SR). The other 17 families align with the FIPS 200 minimum security requirements.
**Source:** p. 35 (printed p. 8), footnote 25
**Must contain:** `program management`, `PII processing`, `supply chain` (or PM, PT, SR)

### Q4.3 (Needle)
**Under control AC-7, what must a system do when the maximum number of unsuccessful logon attempts is exceeded?**

**Expected answer:** Automatically lock the account or node for an organization-defined time period, or lock it until an administrator releases it, delay the next logon prompt, notify the system administrator, or take another organization-defined action.
**Source:** p. 66, control AC-7
**Must contain:** `lock`

### Q4.4 (Needle)
**Which control requires an insider threat program, and what team must the program include?**

**Expected answer:** PM-12 Insider Threat Program. It must include a cross-discipline insider threat incident handling team.
**Source:** p. 236, control PM-12
**Must contain:** `PM-12`, `incident handling team`
