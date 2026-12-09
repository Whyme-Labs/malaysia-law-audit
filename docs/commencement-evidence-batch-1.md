# Commencement evidence batch 1

Based on validated v0.7 result commit cc9c600. The 255 `section_schedule_unverified` operations span 40 amending Acts. Two published gazettes appoint a single whole-Act commencement date even though the enabling clauses allow phased commencement. Registry entries deliberately cover only the amending sections represented in the deferred operation report.

| Act | Gazette | Date | Amending sections in report | Operations |
| --- | --- | --- | --- | ---: |
| A1534 | [P.U.(B) 466/2017](https://themalaysianlawyer.com/wp-content/uploads/2016/11/pub_20171005_P.U.20B20466.pdf#page=2) | 2017-10-06 | 8, 16, 18, 25, 27, 31, 37, 48 | 29 |
| A1604 | [P.U.(B) 248/2020](https://jtksm.mohr.gov.my/sites/default/files/2022-11/warta%20akta%20standard%20minimum%20perumahan%20dan%20kemudahan%20pekerja%20pindaan%202019.pdf#page=2) | 2020-06-01 | 13, 15, 16, 17, 18 | 19 |

A1534: gazette page 2 inspected visually. A1604: official JTKSM-hosted gazette page 2 text inspected; screenshot retrieval failed. The [AGC Act 446 reprint amendment list, p41](https://lom.agc.gov.my/ilims/upload/portal/akta/outputaktap/1678637_BI/Act%20446%20-%20Reprint%202021.pdf#page=41) corroborates the A1604 date. Source clauses are pinned to corpus e2e0370cae38ddf8a944581bbabdbce4c56377a6. Dates are not proof of applicability to specific persons or locations.

Expected change, not a completed rerun: 48 operations become eligible for normal snapshot screening; 207 remain in the schedule queue if no other inputs change. The resulting classifications must be measured, not assumed to be clean. A1594 and A1489 have AGC register corroboration but their original notices were not retrieved; they remain deferred in this patch. In particular A1489 permits different commencement by classes of persons and products, which requires care.

Run `python3 -m unittest -v test_whole_act_commencement` and rerun amendment_audit.py against the existing pinned checkout. Do not overwrite historical results. No raw law is redistributed.
