# Territory validation

465 account records (383 countable, 82 allocated children), $73.78M ARR.

| Check | Result | Count | Detail |
|---|---|---:|---|
| States in the data with no state territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no local ent territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no federal territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no SMG core territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no SMG SD territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no SMG Edu territory | PASS | 0 | Every state with accounts is listed in a territory |
| Each of the 50 states has a territory in State, Local ENT, SMG core, SMG SD and SMG Edu | PASS | 0 | No state is without a territory (DC is Federal) |
| AE seats the territories plan for | INFO | 65 | State AE 14, State SAM 5, Local ENT AE 13, SMG core 24, SMG SD 7, SMG Edu 2 |
| States assigned to more than one territory in the same book | PASS | 0 |  |
| Named-account overlay resolves by account, not by state | INFO | 5 | Ben Shor (SAM): 2 accounts (NY, MD); declared VA state(s) with no overlay account; Bill Anderson (SAM): 14 accounts (CA, TX, CA, CA, CA, WA, WA, TX, TX, TX, TX, TX, CA, CA); declared no state(s) with no overlay account; Gil Roy (SAM): 6 accounts (LA, TX, LA, TX, TX, LA); declared AR state(s) with no overlay account; Open SAM seat (Farnham list): 26 accounts (CT, KY, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, ME, IA, OH, KY, MA); declared MI state(s) with no overlay account; TX State SAM (unconfirmed): 5 accounts (TX, TX, TX, TX, TX); declared no state(s) with no overlay account |
| Accounts that fall into no single territory | FAIL | 10 | no_book 1, substate_unassigned 9 |
| Accounts whose segment does not match the book of their territory | PASS | 0 |  |
| Accounts whose segment has no book | FAIL | 1 | KY, segment 'Private Sector' |
| Territories with zero accounts | FAIL | 1 | local_ent: NorCal, HI |
| Accounts with a blank state | PASS | 0 |  |
| XP and CSC coverage, countable accounts (current; FY2027 pipeline logos not counted) | INFO | 383 | both 72, XP only 304, CSC only 0, neither 0; 182 have no row in the CS model and no CSC on the Salesforce roster |
| CS model has_XP flag disagrees with our XP assignment (matched accounts) | PASS | 0 | plus 6 CS model rows flagged has_XP=1 that match no XP account (see data/join_review.csv) |
| Current XP and CSC come from Salesforce | INFO | 456 | 456 of 465 accounts matched the XP report of 2026-12-03 14:19; XP differs from the model's own current XP on 43; 73 have a CSC on the roster of 2026-12-03 14:19 |
| US accounts with an XP in Salesforce that the model does not have | FAIL | 28 | Federal 2, Local ENT 10, Local SMG 10, State 6 |
| Model accounts not found in the Salesforce XP report | INFO | 9 | Local ENT 1, Local SMG 1, Private Sector 1, State 6 |
| Market segment differs from Salesforce (the model's segment is kept) | INFO | 9 | model Local SMG, Salesforce Local ENT 9 |
| CSC to XP join | INFO | 156 | 156 matched of 465 XP accounts (33.6%); 309 XP and 691 CS rows unmatched; 286 Canada rows left out |

## Conflicts you already knew about

- The team's State lists left out ID, MT, WY, ND, SD, MO, AR, MS, AL, TN, GA, ME. State-segment accounts there: 49 (16 countable), $1.62M ARR. By state: ID 1, WY 1, ND 16, MO 4, AL 1, TN 1, GA 5, ME 20. No State accounts in: MT, SD, AR, MS. Still without a State territory: none. Also uncovered and not on that list: none.
- Overlay Ben Shor (SAM) takes accounts by selector person = 'Benjamin Shor': New York State Department of Labor (NY) would otherwise be st-13; Maryland Coordination Analysis Center (MD) would otherwise be st-12. Resolved by named account: True.
- Overlay Bill Anderson (SAM) takes accounts by selector person = 'Bill Anderson': California Secretary of State (CA) would otherwise be st-03; Texas Department of Insurance (TX) would otherwise be st-05; California Department of Corrections and Rehabilitation (CDCR) (CA) would otherwise be st-03; California Department of Justice (CA) would otherwise be st-03; California Department of General Services (CA) would otherwise be st-03; Washington Department of Transportation (WA) would otherwise be st-01; Washington State Department of Health (WA) would otherwise be st-01; Texas Department of Licensing and Regulation (TX) would otherwise be st-05; Texas Health & Human Services Commission (TX) would otherwise be st-05; Texas Department of Motor Vehicles (TX) would otherwise be st-05; Texas Department of Transportation (TXDOT) (TX) would otherwise be st-05; Texas Workforce Commission (TX) would otherwise be st-05; California State Teachers' Retirement System (CA) would otherwise be st-03; California Department of Public Health (CA) would otherwise be st-03. Resolved by named account: True.
- Overlay Gil Roy (SAM) takes accounts by selector person = 'Gil Roy': Louisiana Attorney General (Justice Department) (LA) would otherwise be st-11; Texas Higher Education Coordinating Board (TX) would otherwise be st-05; Louisiana Governor's Office of Homeland Security & Emergency Preparedness (LA) would otherwise be st-11; Texas Ethics Commission (TX) would otherwise be st-05; Texas Lottery Commission (TX) would otherwise be st-05; Louisiana Department of Health (LA) would otherwise be st-11. Resolved by named account: True.
- Overlay Open SAM seat (Farnham list) takes accounts by selector person = 'State SAM – Farnham seat (open)': Connecticut Department of Administrative Services (CT) would otherwise be st-14; Kentucky Commonwealth Office of Technology (KY) would otherwise be st-12; Maine (ME) would otherwise be st-14; Maine Department of Health & Human Services (ME) would otherwise be st-14; Maine Department of Environmental Protection (ME) would otherwise be st-14; Maine Department of Economic & Community Development (ME) would otherwise be st-14; Maine Bureau of Insurance (ME) would otherwise be st-14; Maine Attorney General (ME) would otherwise be st-14; Maine Department of Agriculture, Conservation and Forestry (ME) would otherwise be st-14; Maine Department of Transportation (ME) would otherwise be st-14; Maine Department of Inland Fisheries & Wildlife (ME) would otherwise be st-14; Maine Department of Marine Resources (ME) would otherwise be st-14; Maine Department of General Services (ME) would otherwise be st-14; Maine Treasurers Office (ME) would otherwise be st-14; Maine Public Safety Department (ME) would otherwise be st-14; The Independent Commission to Investigate the Facts of the Lewiston Tragedy (ME) would otherwise be st-14; Maine Office of the Governor (ME) would otherwise be st-14; Maine Office of Professional and Occupational Regulation (ME) would otherwise be st-14; Maine Emergency Management Agency (ME) would otherwise be st-14; Maine House Republicans Office (ME) would otherwise be st-14; Maine Office of Securities (ME) would otherwise be st-14; Maine State Police (ME) would otherwise be st-14; Iowa Division of Information Technology (IA) would otherwise be st-08; Ohio Workers' Compensation Bureau (OH) would otherwise be st-12; Kentucky Cabinet for Health & Family Services (CHFS) (KY) would otherwise be st-12; Massachusetts Department of Transportation (MA) would otherwise be st-14. Resolved by named account: True.
- Overlay TX State SAM (unconfirmed) takes accounts by selector person = 'TX State SAM (unconfirmed)': Texas Division of Emergency Management (TX) would otherwise be st-05; Texas Board of Nursing (TX) would otherwise be st-05; Texas Charitable Bingo (TX) would otherwise be st-05; Texas Department of Public Safety (TX) would otherwise be st-05; Texas Commission on Law Enforcement (TX) would otherwise be st-05. Resolved by named account: True.

## Coverage gaps by book

- state: none
- local_ent: none
- federal: none
- local_mm: none

## Unassigned accounts

| Account | State | Book | ARR | Why |
|---|---|---|---:|---|
| Sonoma County CA | CA | local_ent | $353K | substate_unassigned (lent-02, lent-03) |
| Oakland, CA | CA | local_ent | $417K | substate_unassigned (lent-02, lent-03) |
| Kentucky Tourism, Arts and Heritage Cabinet | KY | (none) | $0K | no_book |
| Glendale, CA | CA | local_ent | $171K | substate_unassigned (lent-02, lent-03) |
| Los Angeles County CA, Board of Supervisors | CA | local_ent | $305K | substate_unassigned (lent-02, lent-03) |
| Greater Los Angeles County Vector Control District CA | CA | local_ent | $219K | substate_unassigned (lent-02, lent-03) |
| Los Angeles County Sanitation District | CA | local_ent | $101K | substate_unassigned (lent-02, lent-03) |
| Placer County CA | CA | local_ent | $151K | substate_unassigned (lent-02, lent-03) |
| Los Angeles, CA | CA | local_ent | $1.77M | substate_unassigned (lent-02, lent-03) |
| Riverside County CA | CA | local_ent | $217K | substate_unassigned (lent-02, lent-03) |

## Coverage by territory (current: XP today, CSC today)

| Territory | Book | Accts | ARR | Both | XP only | CSC only | Neither | Neither ARR | No CS row |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AK, WA | state | 3 | $396K | 0 | 3 | 0 | 0 | $0K | 3 |
| OR, ID, NV | state | 8 | $484K | 0 | 8 | 0 | 0 | $0K | 8 |
| CA, HI | state | 14 | $1.51M | 4 | 6 | 0 | 0 | $0K | 9 |
| AZ, UT | state | 8 | $694K | 1 | 7 | 0 | 0 | $0K | 7 |
| NM, TX | state | 7 | $384K | 2 | 5 | 0 | 0 | $0K | 5 |
| CO, WY, MT | state | 5 | $308K | 1 | 3 | 0 | 0 | $0K | 4 |
| KS, NE, OK, ND, SD | state | 7 | $842K | 1 | 6 | 0 | 0 | $0K | 6 |
| MN, WI, IA | state | 6 | $190K | 0 | 6 | 0 | 0 | $0K | 6 |
| MO, IL, AR | state | 5 | $203K | 0 | 4 | 0 | 0 | $0K | 5 |
| GA, AL, TN, MS, NC, SC | state | 7 | $648K | 2 | 5 | 0 | 0 | $0K | 5 |
| FL, LA | state | 4 | $505K | 1 | 3 | 0 | 0 | $0K | 3 |
| KY, MI, OH, IN, WV, VA, MD, DE, PA | state | 3 | $218K | 0 | 3 | 0 | 0 | $0K | 3 |
| NY, NJ | state | 3 | $259K | 1 | 2 | 0 | 0 | $0K | 2 |
| CT, MA, RI, VT, NH, ME | state | 3 | $139K | 0 | 3 | 0 | 0 | $0K | 3 |
| Ben Shor (SAM) | state | 2 | $1.60M | 0 | 1 | 0 | 0 | $0K | 2 |
| Bill Anderson (SAM) | state | 14 | $3.94M | 4 | 10 | 0 | 0 | $0K | 10 |
| Gil Roy (SAM) | state | 6 | $307K | 0 | 6 | 0 | 0 | $0K | 6 |
| Open SAM seat (Farnham list) | state | 8 | $2.61M | 0 | 8 | 0 | 0 | $0K | 8 |
| TX State SAM (unconfirmed) | state | 4 | $326K | 0 | 4 | 0 | 0 | $0K | 4 |
| AK, WA, OR | local_ent | 1 | $230K | 0 | 1 | 0 | 0 | $0K | 1 |
| SoCal, AZ, NV, NM | local_ent | 4 | $456K | 1 | 3 | 0 | 0 | $0K | 2 |
| CO, UT, ID, MT, WY | local_ent | 2 | $702K | 0 | 2 | 0 | 0 | $0K | 1 |
| ND, SD, NE, KS, OK | local_ent | 2 | $329K | 0 | 2 | 0 | 0 | $0K | 2 |
| MN, WI, IA | local_ent | 6 | $923K | 0 | 6 | 0 | 0 | $0K | 1 |
| IL, IN, MI | local_ent | 6 | $2.23M | 0 | 6 | 0 | 0 | $0K | 3 |
| OH, WV, VA, DE, MD, KY | local_ent | 8 | $2.94M | 1 | 7 | 0 | 0 | $0K | 2 |
| NY, NJ, PA, CT, RI, MA, VT, NH, ME | local_ent | 5 | $391K | 1 | 4 | 0 | 0 | $0K | 1 |
| FL, GA | local_ent | 12 | $2.85M | 1 | 11 | 0 | 0 | $0K | 4 |
| NC, SC | local_ent | 3 | $440K | 1 | 2 | 0 | 0 | $0K | 1 |
| LA, MO, MS, AL, TN, AR | local_ent | 8 | $1.96M | 2 | 6 | 0 | 0 | $0K | 3 |
| TX | local_ent | 8 | $2.61M | 3 | 5 | 0 | 0 | $0K | 0 |
| Federal | federal | 10 | $21.81M | 10 | 0 | 0 | 0 | $0K | 0 |
| CA | local_mm | 36 | $3.72M | 6 | 30 | 0 | 0 | $0K | 5 |
| WA, AK | local_mm | 7 | $760K | 3 | 4 | 0 | 0 | $0K | 3 |
| OR, ID, NV, HI | local_mm | 4 | $528K | 0 | 4 | 0 | 0 | $0K | 1 |
| AZ, UT | local_mm | 7 | $556K | 1 | 6 | 0 | 0 | $0K | 1 |
| CO, WY, MT, NM | local_mm | 7 | $602K | 3 | 4 | 0 | 0 | $0K | 2 |
| TX, OK, AR, LA | local_mm | 10 | $961K | 2 | 8 | 0 | 0 | $0K | 4 |
| KS, NE, SD, ND | local_mm | 5 | $712K | 1 | 4 | 0 | 0 | $0K | 1 |
| MN, IA, WI | local_mm | 6 | $563K | 0 | 6 | 0 | 0 | $0K | 1 |
| IL, MO, IN | local_mm | 17 | $1.06M | 4 | 13 | 0 | 0 | $0K | 7 |
| MI, OH | local_mm | 7 | $367K | 2 | 5 | 0 | 0 | $0K | 3 |
| GA, AL, MS | local_mm | 9 | $687K | 2 | 7 | 0 | 0 | $0K | 1 |
| FL | local_mm | 23 | $2.31M | 6 | 17 | 0 | 0 | $0K | 6 |
| NC, SC, KY, WV, VA, TN | local_mm | 5 | $438K | 0 | 5 | 0 | 0 | $0K | 2 |
| Northeast | local_mm | 6 | $595K | 1 | 5 | 0 | 0 | $0K | 4 |
| CA, HI | local_mm | 9 | $468K | 3 | 6 | 0 | 0 | $0K | 5 |
| West | local_mm | 1 | $181K | 0 | 1 | 0 | 0 | $0K | 0 |
| South Central | local_mm | 3 | $577K | 0 | 3 | 0 | 0 | $0K | 3 |
| Midwest | local_mm | 4 | $347K | 0 | 4 | 0 | 0 | $0K | 1 |
| Southeast | local_mm | 4 | $500K | 0 | 4 | 0 | 0 | $0K | 3 |
| Northeast | local_mm | 4 | $213K | 0 | 4 | 0 | 0 | $0K | 4 |
| Edu West | local_mm | 6 | $366K | 0 | 6 | 0 | 0 | $0K | 3 |
| Edu East | local_mm | 2 | $120K | 1 | 1 | 0 | 0 | $0K | 1 |
| **All countable** | | 383 | $73.74M | 72 | 304 | 0 | 0 | $0K | 182 |

## CSC join

Matched 156 of 465 XP accounts (33.6%), {'exact': 155, 'normalized': 1}. Unmatched: 309 XP rows, 691 CS rows in scope. 286 Canada rows are left out.

ARR disagreements (59), CS minus XP:

| Account | State | XP ARR | CS ARR | Delta |
|---|---|---:|---:|---:|
| La Crosse, WI | WI | $79,726 | $80,997 | +1,271 |
| Horizon City, TX | TX | $60,642 | $63,666 | +3,024 |
| Hillsborough County FL | FL | $60,043 | $62,947 | +2,904 |
| Newport Beach, CA | CA | $107,892 | $108,810 | +918 |
| Reeves County TX | TX | $28,371 | $69,988 | +41,617 |
| Waco, TX | TX | $354,166 | $365,530 | +11,364 |
| Mountain View, CA | CA | $148,851 | $156,009 | +7,158 |
| St. Paul MN | MN | $225,711 | $230,563 | +4,852 |
| Ocala, FL | FL | $209,306 | $198,247 | -11,059 |
| Laredo, TX | TX | $207,803 | $209,005 | +1,202 |
| Gresham, OR | OR | $151,800 | $153,013 | +1,213 |
| City of Napa, CA | CA | $161,064 | $161,394 | +330 |
| Mendocino County CA | CA | $145,975 | $148,985 | +3,010 |
| Encinitas, CA | CA | $103,721 | $108,816 | +5,095 |
| Upper Macungie, PA | PA | $72,999 | $73,612 | +613 |
| Littleton, CO | CO | $60,794 | $65,185 | +4,391 |
| Wyandotte-Kansas City, KS | KS | $371,877 | $375,693 | +3,816 |
| Clearwater, FL | FL | $354,938 | $334,774 | -20,164 |
| Milwaukee, WI | WI | $171,842 | $199,422 | +27,580 |
| Bloomington IL | IL | $160,027 | $160,407 | +380 |
| Shelby County TN | TN | $128,491 | $137,195 | +8,704 |
| Miami-Dade County FL | FL | $124,583 | $108,937 | -15,646 |
| Oakland, CA | CA | $417,353 | $415,680 | -1,673 |
| Allegheny County Treasurer Office | PA | $87,338 | $112,542 | +25,204 |
| Salem, OR | OR | $226,615 | $227,584 | +969 |
| Glendale, CA | CA | $170,762 | $171,425 | +663 |
| Coral Gables, FL | FL | $119,640 | $120,609 | +969 |
| Pinecrest, FL | FL | $97,249 | $100,164 | +2,915 |
| Dallas Area Rapid Transit (DART) | TX | $464,655 | $487,663 | +23,008 |
| Livermore, CA | CA | $179,614 | $181,414 | +1,800 |
| Culver City, CA | CA | $105,170 | $115,132 | +9,962 |
| Pembroke Pines, FL | FL | $102,077 | $107,180 | +5,103 |
| Dunedin, FL | FL | $80,438 | $83,184 | +2,746 |
| Lemont, IL | IL | $58,862 | $59,861 | +999 |
| Santa Margarita Water District | CA | $19,819 | $63,619 | +43,800 |
| Houston Independent School District | TX | $133,796 | $140,269 | +6,473 |
| Naperville, IL | IL | $101,785 | $106,498 | +4,713 |
| Golden, CO | CO | $79,299 | $78,198 | -1,101 |
| Sunrise, FL | FL | $183,988 | $103,677 | -80,311 |
| Johns Creek, GA | GA | $105,608 | $74,339 | -31,269 |
| Venice, FL | FL | $94,950 | $99,533 | +4,583 |
| Lewis County, WA | WA | $68,815 | $70,315 | +1,500 |
| Manhattan Beach, CA | CA | $217,314 | $209,122 | -8,192 |
| Frederick County MD | MD | $129,967 | $113,724 | -16,243 |
| Buckeye, AZ | AZ | $123,357 | $125,725 | +2,368 |
| Martin County FL | FL | $82,822 | $85,284 | +2,462 |
| New Braunfels, TX | TX | $69,040 | $72,540 | +3,500 |
| Canton, GA | GA | $56,213 | $61,762 | +5,549 |
| Yavapai County AZ | AZ | $143,595 | $160,875 | +17,280 |
| Doral, FL | FL | $139,441 | $148,779 | +9,338 |
| Pedernales Electric Cooperative | TX | $131,088 | $146,093 | +15,005 |
| Los Angeles, CA | CA | $1,766,256 | $1,611,132 | -155,124 |
| Sarasota, FL | FL | $289,757 | $256,778 | -32,979 |
| Cook County, IL | IL | $1,110,948 | $1,110,930 | -18 |
| San Antonio, TX | TX | $756,412 | $767,171 | +10,759 |
| Prince William County VA | VA | $328,705 | $290,506 | -38,199 |
| Cleveland, OH | OH | $292,463 | $300,758 | +8,295 |
| Riverside County CA | CA | $216,678 | $219,028 | +2,350 |
| Miami FL | FL | $305,301 | $310,280 | +4,979 |
