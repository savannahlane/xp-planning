# Proposed territories (a guess, for review)

Written by `scripts/propose_territories.py`. Not read by the page or the pipeline. `data/territories.json` is unchanged.

## Headcount

| Book | Role | Target | Proposed | |
|---|---|---:|---:|---|
| state | AE | 14 | 14 | OK |
| state | SAM | 5 | 5 | OK |
| local_ent | AE | 13 | 13 | OK |
| local_mm | AE | 24 | 24 | OK |
| local_mm | SD | 7 | 7 | OK |
| local_mm | Edu | 2 | 2 | OK |

## Every state has a territory

| Book | Rule | States with no territory | States in 2+ territories |
|---|---|---|---|
| State AE | all 50 states | none | none  |
| Local ENT | all 50 states | none | CA  |
| SMG core | all 50 states | none | AZ, CA, FL, GA, IL, TX shared by design (accounts split by list, not by state) |
| SMG SD | all 50 states | none | CA shared by design (accounts split by list, not by state) |
| SMG Edu | all 50 states | none | none  |

DC is Federal (`fed`). Federal and DC are not part of the 50-state test.

## State AE territories (14)

| Territory | States | State accounts held by AEs | Of which no accounts today |
|---|---|---:|---|
| st-a01 | AK, WA | 3 | AK |
| st-a02 | ID, NV, OR | 8 | - |
| st-a03 | CA, HI | 14 | HI |
| st-a04 | AZ, UT | 8 | - |
| st-a05 | NM, TX | 7 | TX |
| st-a06 | CO, MT, WY | 5 | MT |
| st-a07 | KS, ND, NE, OK, SD | 7 | NE, SD |
| st-a08 | IA, MN, WI | 6 | IA |
| st-a09 | AR, IL, MO | 5 | AR |
| st-a10 | AL, GA, MS, NC, SC, TN | 7 | MS, NC, SC |
| st-a11 | FL, LA | 4 | LA |
| st-a12 | DE, IN, KY, MD, MI, OH, PA, VA, WV | 3 | DE, IN, MD, MI, PA, VA, WV |
| st-a13 | NJ, NY | 3 | - |
| st-a14 | CT, MA, ME, NH, RI, VT | 3 | MA, ME, NH, RI, VT |

State SAM seats (data, not guessed): SAM: Ben Shor (MD, NY, VA); SAM: open seat (Farnham list) (CT, IA, KY, ME, MA, MI, OH); SAM: Gil Roy (AR, LA, TX); SAM: Bill Anderson (CA, TX, WA); SAM: TX State SAM (unconfirmed) (TX).

Reading the loads: the SAM accounts are removed first, so an AE territory's number is what is left for its AE. California is one state with 14 AE-held accounts, so any territory that holds it is heavy; splitting it needs a county or city rule the data does not have.

### What changed from the team's State lists

- Added, because no list had them: AL, AR, GA, ID, IL, ME, MO, MS, MT, ND, SD, TN, WY.
- Ohio was in two lists (IA KY MI OH and OH IN PA). It stays with KY MI OH IN here.
- Iowa moves from IA KY MI OH to MN WI IA. Arizona, New Mexico and Nevada are split three ways (AZ UT, NM TX, OR ID NV) because AZ NM NV held 17 accounts.
- TX joins NM so Texas has an AE territory; every TX State account is SAM-held today.
- Allocated child accounts are left out of the loads; they follow their parent agreement.
- Virginia, Maryland, West Virginia, the Carolinas and Pennsylvania had no AE-held State accounts. NC and SC go with GA AL TN MS; VA WV MD DE PA go with KY MI OH IN.

## Local ENT (13, unchanged) and Local SMG: accounts per territory today

| Territory | Book | Role | Accounts |
|---|---|---|---:|
| AK, WA, OR | local_ent | AE | 1 |
| NorCal, HI | local_ent | AE | 0 |
| SoCal, AZ, NV, NM | local_ent | AE | 4 |
| CO, UT, ID, MT, WY | local_ent | AE | 2 |
| ND, SD, NE, KS, OK | local_ent | AE | 2 |
| MN, WI, IA | local_ent | AE | 6 |
| IL, IN, MI | local_ent | AE | 6 |
| OH, WV, VA, DE, MD, KY | local_ent | AE | 8 |
| NY, NJ, PA, CT, RI, MA, VT, NH, ME | local_ent | AE | 5 |
| FL, GA | local_ent | AE | 12 |
| NC, SC | local_ent | AE | 3 |
| LA, MO, MS, AL, TN, AR | local_ent | AE | 8 |
| TX | local_ent | AE | 8 |
| SMG 1 | local_mm | AE | 7 |
| SMG 2 | local_mm | AE | 4 |
| SMG 3 | local_mm | AE | 7 |
| SMG 4 | local_mm | AE | 7 |
| SMG 5 | local_mm | AE | 7 |
| SMG 6 | local_mm | AE | 7 |
| SMG 7 | local_mm | AE | 7 |
| SMG 8 | local_mm | AE | 3 |
| SMG 9 | local_mm | AE | 7 |
| SMG 10 | local_mm | AE | 7 |
| SMG 11 | local_mm | AE | 7 |
| SMG 12 | local_mm | AE | 5 |
| SMG 13 | local_mm | AE | 6 |
| SMG 14 | local_mm | AE | 7 |
| SMG 15 | local_mm | AE | 7 |
| SMG 16 | local_mm | AE | 5 |
| SMG 17 | local_mm | AE | 3 |
| SMG 18 | local_mm | AE | 6 |
| SMG 19 | local_mm | AE | 7 |
| SMG 20 | local_mm | AE | 7 |
| SMG 21 | local_mm | AE | 7 |
| SMG 22 | local_mm | AE | 7 |
| SMG 23 | local_mm | AE | 6 |
| SMG 24 | local_mm | AE | 6 |
| SD 1 | local_mm | SD | 2 |
| SD 2 | local_mm | SD | 4 |
| SD 3 | local_mm | SD | 4 |
| SD 4 | local_mm | SD | 3 |
| SD 5 | local_mm | SD | 4 |
| SD 6 | local_mm | SD | 4 |
| SD 7 | local_mm | SD | 4 |
| Edu 1 | local_mm | Edu | 4 |
| Edu 2 | local_mm | Edu | 4 |

## Local SMG: states added so every state has an owner

- **SMG Core**: smg-03 +HI, smg-08 +ID/NV/WY, smg-12 +OK, smg-13 +ND, smg-14 +AR, smg-17 +MS, smg-18 +IN/KY, smg-19 +AL, smg-23 +SC/WV, smg-24 +DE/NH/NY/RI/VT
- **SMG SD**: sd-01 +AK/ID/MT/NV/WA/WY, sd-02 +AZ/HI/UT, sd-04 +AR/CO/KS/LA/NM/OK, sd-05 +IA/IN/MO/ND/NE/OH/SD/WI, sd-06 +AL/GA/KY/MS/SC/TN, sd-07 +CT/DE/MD/ME/NH/RI/VA/VT/WV
- **SMG Edu**: edu-01 +AL/AR/CT/DE/GA/IA/IL/IN/KS/KY/LA/MA/MD/ME/MI/MN/MO/MS/NC/ND/NE/NH/NJ/NY/OH/OK/PA/RI/SD/TN/VA/VT/WI/WV, edu-02 +AK/AZ/CO/HI/ID/MT/NM/NV/OR/UT/WA/WY

## Assumptions to confirm

- The State AE grouping is a guess. Loads count State accounts per state today; they do not know how hard each state is to cover.
- Starting point is the team's own State lists. The OH conflict is resolved by keeping OH with KY MI IN IL, which is a choice, not data.
- SMG territories are groups of accounts, not states. Adding an empty state to the nearest territory only says who owns an account that appears there later.
- SD and Edu are read from account names (school, college and similar are Edu; water, transit, fire, housing, port and similar are SD). That reading is an assumption.
- Local ENT and Federal are as they are in `data/territories.json`.
