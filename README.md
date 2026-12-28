# Does a software bill of materials describe the system that's running?

**Status:** done, 28 December 2026

A lab that returns to control C16 from my master's dissertation (verify the container images and keep a software bill of materials). In the dissertation, C16 was specified but not applied. This lab uses the same Odoo 17.0, PostgreSQL 16.4 and nginx images, pinned by digest.

## Question

If I build a bill of materials from the Odoo image, does it tell me which Odoo modules are actually running?

## Stages

| # | Stage | Status |
|---|---|---|
| 1 | Build a bill of materials for each image | Done, 28 December 2026 |
| 2 | List the modules on disk and the modules switched on in the database | Done, 28 December 2026 |
| 3 | Compare the three lists with a script | Done, 28 December 2026 |
| 4 | Switch on one more module and see what notices | Done, 28 December 2026 |
| 5 | Check image provenance and known vulnerabilities | Done, 28 December 2026 |

## Results

### Stage 1: what the bill of materials contains

Built with Syft 1.58.0 in CycloneDX format. Image digests are in [`evidence/images.txt`](evidence/images.txt).

| Image | Software components | File entries |
|---|---|---|
| Odoo 17.0 | 416 (330 Ubuntu packages, 72 Python, 14 npm) | 57,517 |
| PostgreSQL 16.4 | 148 | 7,636 |
| nginx 1.27 (alpine) | 68 | 1,236 |

- Odoo is listed as a component twice, once as an Ubuntu package and once as a Python package. It's the same software.
- None of the 641 Odoo modules in the image is listed as a component. Their files are there, including all 641 manifests, but only as file paths with nothing to say they are modules.

### Stage 2: what is on disk and what is running

I copied the database from the dissertation deployment and queried only the copy, with no network access.

| List | Modules |
|---|---|
| On disk in the image | 641 |
| Switched on in the database | 61 |

The 61 names match Table C.1 in the dissertation exactly.

### Stage 3: comparing them

Output of [`compare.py`](compare.py), saved in [`evidence/comparison.txt`](evidence/comparison.txt):

| Check | Modules |
|---|---|
| Running and named as a component in the bill of materials | 0 of 61 |
| On disk but not running | 580 |
| Running but not on disk | 0 |

The file paths in the bill of materials reveal which modules are available. Nothing in it separates the 61 that are running from the 580 that aren't.

### Stage 4: changing the system

I switched on one module, CRM, in the copy, then listed the running modules and built the bill of materials again.

| | Before | After |
|---|---|---|
| Running modules | 61 | 70 |
| Bill of materials contents (SHA-256) | `41e949b4…` | `41e949b4…` |

One choice switched on nine modules: `calendar`, `calendar_sms`, `contacts`, `crm`, `crm_iap_enrich`, `crm_iap_mine`, `crm_sms`, `iap_crm` and `sale_crm`. The image didn't change, so the bill of materials didn't either.

The two files are compared by content (type, name and version of every entry), because each file also carries its own creation time and serial number.

### Stage 5: where the image came from, and known vulnerabilities

**Provenance.** The image carries a build record ([`evidence/provenance.json`](evidence/provenance.json)): built by the Docker Official Images project on 9 September 2026, from commit `d9c2d8d` of Odoo's Docker repository, and not marked as reproducible.

**A second bill of materials.** The publisher attaches its own, made with Docker Scout. It lists 603 packages where Syft lists 416, for the same image and the same 57,517 files. It doesn't name any of the running modules either.

**Vulnerability scan.** Grype 0.124.0 returned 1,565 matches (13 critical, 106 high, 1,212 medium, 215 low, 19 negligible), covering 830 different vulnerability IDs. Several packages can match the same vulnerability, so 1,565 isn't a count of separate problems.

**The 18 matches for Odoo itself** needed checking by hand:

| Matches | What they concern | Relevant to this Odoo 17.0 build? |
|---|---|---|
| 16 | Odoo 15.0 or earlier, according to the NVD records | No, wrong release |
| 1 (CVE-2022-31129) | Moment.js, a JavaScript library | Not checked |
| 1 (CVE-2024-36259) | The `mail` module in Odoo 17.0 | Right release, but Odoo's advisory from February 2025 says the current 17.0 series contains the fix, and this build is from September 2026 |

CVE-2024-36259 is the one eligible record from my dissertation. The scan found it, but not by checking the version. All 18 matches have the version constraint `none (unknown)`, so any version of a package called "odoo" would match.

**Why it happened.** Syft labels the package `pkg:deb/ubuntu/odoo` because the image is based on Ubuntu. The image's Dockerfile downloads it from `nightly.odoo.com` instead. Grype therefore used Ubuntu's security data, where the record I checked (CVE-2024-36259) is still waiting for triage and gives no version. A wrong origin in the bill of materials led to false alarms in the scan.

## Conclusion

The bill of materials is accurate about the image: which packages and files it contains. It can't say which Odoo modules are running, and it doesn't change when they do. It also records the wrong origin for the main application, and that affects every check built on top of it. To support a compliance claim, it would need to be compared regularly with the running system, and the origin of each component would need checking too.

## What broke

- **A log line that wasn't true.** While installing CRM, Odoo logged several emails as "successfully sent". The database copy and Odoo were running with no network, so nothing could leave the machine. A log entry isn't proof that something happened.

## Limits

- One image, one application and one laptop. The database holds demonstration data, not real records.
- I read the build record but didn't verify a signature on it.
- I didn't test whether any vulnerability can be exploited. The fix for CVE-2024-36259 is inferred from the advisory and build dates.
- In `evidence/vulnerabilities.json`, my home folder path is shortened to `~`. Nothing else in the scan output was changed.
- I scanned the image. A tool that understands Odoo's module manifests could name the available modules, but it would still need the database to know which are running.
