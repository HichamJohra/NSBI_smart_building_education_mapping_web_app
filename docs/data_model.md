# Data model

All data is in `data/smart_building_education_dataset.xlsx`. The app reads it with
`components/data.py::get_data()`.

## Sheets

| Sheet | One row per | Purpose |
|---|---|---|
| `README` | – | Short instructions inside the workbook |
| `courses` | educational offer | Programme, course or module, PhD course, summer school, MOOC, training… |
| `data_dictionary` | column of `courses` | Label, unit, group, type (dtype), description and hover flag |
| `vocabulary` | value | Harmonised values of categorical and multi-valued columns (`column, value, description`) |
| `sources` | reference | Bibliographic sources (`source_id, reference, url, used_for`) |

## Column groups in `courses`

| Group | Columns |
|---|---|
| Identity | `course_id` (unique key), `short_name`, `title`, `course_code`, `offer_type`, `parent_programme_id`, `institution`, `provider_type`, `department`, `url`, `joint_offer`, `partner_institutions`*, `network`* |
| Location | `campus_address`, `city`, `country`, `region`, `latitude`, `longitude`, `location_precision` |
| Level and format | `level`, `eqf_level`, `ects`, `workload_hours`, `duration_weeks`, `pace`, `delivery_mode`, `language`*, `teaching_period`*, `frequency` |
| Access | `fee_category`, `tuition_fee_eur`, `open_to_external`, `target_audience`*, `prerequisites`, `credential` |
| Content | `topics`*, `main_topic`, `n_topics` (computed), `smart_building_relevance`, `disciplines`*, `standards_and_frameworks`*, `software_tools`*, `teaching_methods`*, `hands_on`, `industry_involvement`, `learning_outcomes`, `description` |
| Metadata | `status`, `last_checked`, `data_source_type`, `validation_status`, `notes` |
| References | `main_reference`, `main_reference_url`, `syllabus_url` |

\* multi-valued (dtype `multi`): several values separated by semicolons, e.g. `English; Norwegian`.

Units: ECTS credits, hours, weeks, EUR, degrees (coordinates). An empty cell means *not known*; a free offer has
`tuition_fee_eur` = 0.

Computed by the app (not in the Excel sheet): `n_topics` (number of topics); `region` is filled from `country`
when empty (Nordic, Baltic, Rest of Europe, Outside Europe).

## `data_dictionary`

Columns: `column, label, unit, group, dtype, description, hover`.

| dtype | Meaning | Where it appears |
|---|---|---|
| `numeric` | number | Numeric filters, bubble size and colour, compare bars |
| `categorical` | one value per offer | Category filters, bubble colour, breakdown charts, coverage matrix |
| `multi` | several values separated by `;` | Category filters ("contains any"), breakdown charts, coverage matrix |
| `text`, `url`, `date` | free text, link, date (YYYY-MM-DD) | Tables and compare page only |

Parameters without any value yet are listed with "(no data yet)" and cannot be selected. `hover` = `Y` marks the
parameters always shown in the map pop-ups. `group` orders the variables (About page, compare table).
The `description` is shown as hover text everywhere: write it so that a user unfamiliar with the field understands
what the parameter means.

## `vocabulary`

Harmonised values of categorical and multi-valued columns, with a description. The app uses the sheet order for
filters, charts and colours, shows the descriptions on hover and lists the vocabulary on the About page.
`main_topic` uses the `topics` vocabulary. In Excel, the single-valued categorical columns of `courses` have a
drop-down list from this sheet (a warning is shown for other values). Lists that are open by nature (language,
network, partner institutions, standards and frameworks, software and tools) accept new values; keep the spelling
consistent.

The 15 topics: building automation and control (BACS/BMS); HVAC control and optimisation; IoT, sensors and networks;
data analytics and AI for buildings; digital twins and BIM; building energy modelling and simulation; energy
flexibility and grid interaction; renewables, storage and e-mobility; fault detection, commissioning and
monitoring; indoor environment and occupants; Smart Readiness Indicator, policy and regulation; interoperability,
semantics and cybersecurity; smart districts and energy communities; operation, facility management and business
models; life cycle assessment and costing (LCA/LCC, added December 2026).

## Programme or specialisation?

`offer_type` separates a **Full degree programme** (you apply to it directly; it leads to a degree) from a
**Specialisation within a programme** (a specialisation, track, study line or profile chosen inside a degree
programme after admission; it leads to that programme's degree). For a specialisation, `ects` is the size of the
specialisation if stated (empty otherwise) and `notes` names the programme and its size. Both count as
programmes in the KPIs.

## Information validation status

`validation_status` (same feature as in the NSBI Smart Building Mapping app) says how far each entry has been
checked: `Incomplete`, `Incorrect`, `Extracted by AI`, `Validated by AI`, `Validated by provider`,
`Validated by external human validator`. It is required for every offer. Entries added by an AI assistant start as
`Extracted by AI`. It is a categorical column, so it can be used as a filter, as bubble colour and in the charts.

## Adding data

- **New offer:** add a row to `courses` with a unique `course_id` (country code + number, e.g. `NO-001`; offers of
  the same institution get consecutive numbers, a programme before its modules),
  `latitude`/`longitude` and a `validation_status`. Modules of a programme in the dataset get the programme's id in `parent_programme_id`.
- **New parameter:** add a column to `courses` and a row to `data_dictionary`; for a categorical or multi-valued
  parameter, add its values to `vocabulary`.
- Write descriptions in your own words; no personal data (no names or e-mails of teachers).
- Save, close Excel (the `~$` lock file is git-ignored), refresh the browser.

## Current content

44 offers in Denmark, Norway, Sweden, Finland and Estonia (checked 2026-11-09/10 and 2026-12-07/08, from official web pages, course
catalogues and, for the AAU programmes and modules, information from the AAU teachers). IDs are grouped by
institution: DK-001 – DK-004 DTU, DK-005 – DK-016 AAU (each programme followed by its modules), DK-017 SDU; NO-001 – NO-002 SINTEF, NO-003 – NO-006 NemiTek, NO-007 Nordland fagskole,
NO-008 – NO-009 NTNU, NO-010 – NO-018 OsloMet, NO-019 – NO-020 HiØ:

| ID | Offer | Institution |
|---|---|---|
| DK-001 | Energy management with embedded systems (46035), bachelor course | DTU, Lyngby |
| DK-002 | MSc Sustainable Energy Systems – specialisation Energy-efficient Building Systems (specialisation within a programme) | DTU, Lyngby |
| DK-003 | High performance buildings (41463), master course (part of DK-002) | DTU, Lyngby |
| DK-004 | Smart Buildings in Operation, new 5 ECTS master course (special course spring 2027, DTU Course Base from autumn 2027) | DTU, Lyngby |
| DK-005 | BSc Civil Engineering, specialisation Indoor Environmental and Energy Engineering (Byggeri og anlæg), in Danish | AAU, Aalborg |
| DK-006 | MSc in Engineering Indoor Environmental and Energy Engineering | AAU, Aalborg |
| DK-007 | Control and Analysis of Building Energy Systems (B-BED-K3-14), course of DK-006 | AAU, Aalborg |
| DK-008 | Fault Detection and Diagnosis in Buildings (B-IE-K3-12), course of DK-006 | AAU, Aalborg |
| DK-009 | Modelling and Design Optimisation by Sensitivity and Uncertainty Analysis (B-IE-K2-10A), course of DK-006 | AAU, Aalborg |
| DK-010 | MSc in Technology Building Energy Design (last admission February 2027) | AAU, Aalborg |
| DK-011 | Energy Producing and Energy Converting Systems (B-BED-K3-16), course of DK-010 | AAU, Aalborg |
| DK-012 | BSc Sustainable Building Processes (Bæredygtige byggeprocesser), in Danish | AAU, Copenhagen |
| DK-013 | MSc in Engineering Sustainable Building Processes, in Danish | AAU, Copenhagen |
| DK-014 | Commissioning and Facility Management (B-BB-K2-2), course of DK-013 | AAU, Copenhagen |
| DK-015 | Analysis and Optimisation of Sustainable Building Operations (B-BB-K2-1), 20 ECTS project module of DK-013 | AAU, Copenhagen |
| DK-016 | Advanced Control for Building Applications (B-EVU-ACB-26), continuing education | AAU, Copenhagen |
| DK-017 | IoT and Cloud based energy solutions (T610032101), status unknown (last description 2022) | SDU, Odense |
| NO-001 | Systematic fault detection and optimisation of ventilation systems, half-day course (last held September 2025) | SINTEF Community, Oslo |
| NO-002 | Veien til smarte bygg (The road to smart buildings), one-day seminar with NemiTek at the ZEB Laboratory (June 2025) | SINTEF Community, Trondheim |
| NO-003 | From faults to insight: practical use of FDD with AI, recorded talk with SINTEF researchers | NemiTek (online) |
| NO-004 | Solving physical faults in technical building systems (KNX), recorded half-day course | NemiTek (online) |
| NO-005 | User control of technical building systems, recorded half-day course | NemiTek (online) |
| NO-006 | Controlling indoor climate and energy use with sensor technology, recorded course | NemiTek (online) |
| NO-007 | SRI: Smartklarindikatoren, 5-credit fagskole course, online, spring 2027 | Nordland fagskole (online) |
| NO-008 | Smart and Sustainable Buildings (BYGA2352), 7.5 ECTS bachelor course | NTNU, Ålesund |
| NO-009 | Introduction to machine learning and the semantic web for construction (VB6115), continuing education, last run 2022 | NTNU VIDERE (online) |
| NO-010 | MSc Civil Engineering – specialisation Building Technology (digital twins, predictive maintenance, AI, LCA) | OsloMet, Oslo |
| NO-011 | Digital Twin-Driven AI for Sustainable Building Design (MABY4600), 10 ECTS master course | OsloMet, Oslo |
| NO-012 | MSc Energy and Environment in Buildings | OsloMet, Oslo |
| NO-013 | Automation in Building (MAEN4400), 10 ECTS, course of NO-012 | OsloMet, Oslo |
| NO-014 | Building Energy and Environmental Assessment (MAEN4200), 10 ECTS master course | OsloMet, Oslo |
| NO-015 | Advanced Topics in Building Services Engineering (PENG9530), 10 ECTS PhD course | OsloMet, Oslo |
| NO-016 | BSc in Engineering Energy and Environment in Buildings, in Norwegian | OsloMet, Oslo |
| NO-017 | Building Simulation (EMPE2500), 10 ECTS bachelor course of NO-016, in Norwegian | OsloMet, Oslo |
| NO-018 | Electrical Engineering and Building Automation (EMFE2700), 10 ECTS bachelor course of NO-016, in Norwegian | OsloMet, Oslo |
| NO-019 | Materials for Energy Efficient Buildings (IRMGR42718), 10 ECTS continuing-education course | HiØ, Fredrikstad |
| NO-020 | Smart Sustainable Envelopes for an Energy Efficient Built Environment, summer school (June 2026, 2 ECTS workload) | HiØ, Fredrikstad |
| SE-001 | Smart buildings (AF2513), 7.5 ECTS master course | KTH, Stockholm |
| SE-002 | Sustainable Buildings – Concept, Design, Construction and Operation (AF2507), 7.5 ECTS master course | KTH, Stockholm |
| SE-003 | Smart Building and Smart Cities (BTA317), 7.5 ECTS master course, new in autumn 2026 | MDU, Västerås |
| FI-001 | Design of Energy Efficient Buildings D (CIV-E3020), 5 ECTS master course, autumn | Aalto University, Espoo |
| EE-001 | Building automation and HVAC (Hooneautomaatika ja tehnosüsteemid), 18 ECTS micro-credential, in Estonian | TalTech, Tallinn |
| EE-002 | Buildings' electricity and automation technology (Hoonete elektri- ja automaatikatehnika), 24 ECTS micro-credential, in Estonian | TalTech, Tallinn |
| EE-003 | MSc Hardware Development and Programming (IACM23) – building automation study path (specialisation within a programme), in Estonian | TalTech, Tallinn |

## Guest-lecture dataset (`data/guest_lectures_dataset.xlsx`)

Separate workbook of the **Guest lecturers** page, read by `components/lectures_data.py`.

| Sheet | One row per | Purpose |
|---|---|---|
| `README` | – | Instructions and privacy rules inside the workbook |
| `lectures` | guest lecture | `lecture_id` (GL-001…), linked to its lecturer by `lecturer_id` |
| `lecturers` | lecturer | `lecturer_id` (LEC-001…), name, position, institution, contact, location, consent |
| `data_dictionary` | column of both sheets | `column, label, unit, group, dtype, description, hover, sheet` |
| `vocabulary` | value | Harmonised values; the 15 topics are the same as in the education dataset |

| Group | Columns |
|---|---|
| Identity | `lecture_id`, `short_name`, `title`, `lecturer_id` |
| Content | `abstract`, `topics`*, `main_topic`, `keywords`* (open list), `prerequisites` |
| Format | `lecture_format`, `length_minutes`, `level`*, `audience`*, `language`* |
| Availability | `delivery_mode`, `travel_area`, `fee`, `availability` |
| References | `materials_url` |
| Metadata | `status` (Available / Temporarily unavailable / Example), `last_updated`, `validation_status`, `notes` |
| Lecturer | `lecturer_name`, `position`, `institution`, `institution_type`, `department`, `expertise` |
| Contact | `email` (dtype `email`), `profile_url` |
| Location | `city`, `country`, `region` (computed when empty), `latitude`, `longitude`, `location_precision` |
| Publication | `consent_publication` (Yes/No), `consent_date` – not shown in the app |

\* multi-valued (several values separated by semicolons).

**Personal data.** The lecturers give their name, professional e-mail and public professional details themselves
and agree to publication. Record `consent_publication = Yes` and the `consent_date`; lecturers without `Yes` are
hidden with their lectures. When a lecturer withdraws consent, delete the row (and their lectures). No private
addresses, private phone numbers or other personal details.

**Current content:** eleven lectures by three lecturers.

| IDs | Lecturer | Lectures |
|---|---|---|
| GL-001 – GL-003 | LEC-001 (SINTEF) | Dummy examples (status *Example*, validation *Incorrect*) to illustrate the page; delete them when enough real lectures are listed |
| GL-004 – GL-006 | LEC-002 (IVL Swedish Environmental Research Institute) | LCA at the building level; LCA for building materials and installations; whole LCA and LCC for buildings (validation *Incomplete*: length, level, format, delivery and language not yet given) |
| GL-007 – GL-011 | LEC-003 (OsloMet) | Digital twins; BIM, IoT and operational data integration; AI-driven energy and comfort optimisation; automated fault detection and diagnostics; predictive maintenance of HVAC systems (status *Temporarily unavailable* until September 2027; validation *Incomplete*; e-mail not yet given) |

Both datasets use the same 15 topics, including *Life cycle assessment and costing (LCA/LCC)*. Only the lecture
title, topics and status are
required; unknown length, level or delivery are left empty (the entry is then marked *Incomplete*).
