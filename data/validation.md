# Territory validation

465 account records (383 countable, 82 allocated children), $73.78M ARR.

| Check | Result | Count | Detail |
|---|---|---:|---|
| States in the data with no state territory | FAIL | 9 | 50 accounts, $1.69M ARR in AL, GA, ID, IL, ME, MO, ND, TN, WY |
| States in the data with no local ent territory | PASS | 0 | Every state with accounts is listed in a territory |
| States in the data with no federal territory | PASS | 0 | Every state with accounts is listed in a territory |
| States assigned to more than one territory in the same book | FAIL | 1 | OH is listed in [IA, KY, MI, OH] and in [OH, IN, PA] (2 accounts) |
| Named-account overlay resolves by account, not by state | INFO | 1 | NY, VA, MD (Ben's SAM accounts): 2 accounts (NY, MD); declared VA state(s) with no overlay account |
| Accounts that fall into no single territory | FAIL | 62 | $5.60M ARR. ambiguous 2, no_book 1, none 50, substate_unassigned 9 |
| Accounts whose segment does not match the book of their territory | PASS | 0 |  |
| Accounts whose segment has no book | FAIL | 1 | Kentucky Tourism, Arts and Heritage Cabinet (KY, segment 'Private Sector', $0K) |
| Territories with zero accounts | FAIL | 3 | state: OH, IN, PA; state: VA, MD, WV, NC, SC; local_ent: NorCal, HI |
| Accounts with a blank state | PASS | 0 |  |
| XP and CSC coverage, countable accounts (current; FY2027 pipeline logos not counted) | INFO | 383 | both 28, XP only 348, CSC only 0, neither 0 ($0K); 227 have no row in the CS model |
| CS model has_XP flag disagrees with our XP assignment (matched accounts) | PASS | 0 | plus 6 CS model rows flagged has_XP=1 that match no XP account (see data/join_review.csv) |
| CSC to XP join | INFO | 156 | 156 matched of 465 XP accounts (33.6%); 309 XP and 691 CS rows unmatched; 59 ARR disagreements; 286 Canada rows left out |

## Conflicts you already knew about

- STATE book does not list ID, MT, WY, ND, SD, MO, AR, MS, AL, TN, GA, ME. State-segment accounts there: 49 (16 countable), $1.62M ARR. By state: ID 1, WY 1, ND 16, MO 4, AL 1, TN 1, GA 5, ME 20. No State accounts in: MT, SD, AR, MS. Also uncovered and not on your list: IL.
- OH is listed in [IA, KY, MI, OH] and in [OH, IN, PA] (state book): 2 accounts, not assigned to either.
- Overlay NY, VA, MD (Ben's SAM accounts) takes accounts by selector person = 'Benjamin Shor': New York State Department of Labor (NY) would otherwise be st-13; Maryland Coordination Analysis Center (MD) would otherwise be st-11. Resolved by named account: True.

## Coverage gaps by book

- state: AL (1, $75K), GA (5, $328K), ID (1, $89K), IL (1, $76K), ME (20, $356K), MO (4, $127K), ND (16, $399K), TN (1, $244K), WY (1, $0K)
- local_ent: none
- federal: none

## Unassigned accounts

| Account | State | Book | ARR | Why |
|---|---|---|---:|---|
| Sonoma County CA | CA | local_ent | $353K | substate_unassigned (lent-02, lent-03) |
| Georgia Office of the Commissioner of Insurance and Safety Fire | GA | state | $70K | none |
| Georgia Bureau of Investigation | GA | state | $63K | none |
| Alabama Department of Education | AL | state | $75K | none |
| Oakland, CA | CA | local_ent | $417K | substate_unassigned (lent-02, lent-03) |
| North Dakota Information Technology Department | ND | state | $360K | none |
| Maine | ME | state | $289K | none |
| Maine Department of Health & Human Services | ME | state | $67K | none |
| North Dakota Workforce Safety & Insurance | ND | state | $19K | none |
| North Dakota Department of Health and Human Services | ND | state | $11K | none |
| North Dakota Department of Commerce | ND | state | $4K | none |
| North Dakota Retirement and Investment Office | ND | state | $4K | none |
| Kentucky Tourism, Arts and Heritage Cabinet | KY | (none) | $0K | no_book |
| Maine Department of Environmental Protection | ME | state | $0K | none |
| Maine Department of Economic & Community Development | ME | state | $0K | none |
| Maine Bureau of Insurance | ME | state | $0K | none |
| Maine Attorney General | ME | state | $0K | none |
| Maine Department of Agriculture, Conservation and Forestry | ME | state | $0K | none |
| Maine Department of Transportation | ME | state | $0K | none |
| Maine Department of Inland Fisheries & Wildlife | ME | state | $0K | none |
| Maine Department of Marine Resources | ME | state | $0K | none |
| Maine Department of General Services | ME | state | $0K | none |
| Maine Treasurers Office | ME | state | $0K | none |
| Maine Public Safety Department | ME | state | $0K | none |
| The Independent Commission to Investigate the Facts of the Lewiston Tragedy | ME | state | $0K | none |
| Maine Office of the Governor | ME | state | $0K | none |
| Maine Office of Professional and Occupational Regulation | ME | state | $0K | none |
| Maine Emergency Management Agency | ME | state | $0K | none |
| Maine House Republicans Office | ME | state | $0K | none |
| Maine Office of Securities | ME | state | $0K | none |
| Maine State Police | ME | state | $0K | none |
| North Dakota Department of Career and Technical Education | ND | state | $0K | none |
| North Dakota Department of Agriculture | ND | state | $0K | none |
| North Dakota Department of Emergency Services | ND | state | $0K | none |
| North Dakota Department of Public Instruction | ND | state | $0K | none |
| North Dakota Department of Environmental Quality | ND | state | $0K | none |
| North Dakota Ethics Commission | ND | state | $0K | none |
| North Dakota Housing Finance Agency | ND | state | $0K | none |
| North Dakota Securities Department | ND | state | $0K | none |
| North Dakota Office of Management and Budget | ND | state | $0K | none |
| North Dakota Insurance Department | ND | state | $0K | none |
| North Dakota State Library | ND | state | $0K | none |
| Glendale, CA | CA | local_ent | $171K | substate_unassigned (lent-02, lent-03) |
| Los Angeles County CA, Board of Supervisors | CA | local_ent | $305K | substate_unassigned (lent-02, lent-03) |
| Greater Los Angeles County Vector Control District CA | CA | local_ent | $219K | substate_unassigned (lent-02, lent-03) |
| Los Angeles County Sanitation District | CA | local_ent | $101K | substate_unassigned (lent-02, lent-03) |
| Georgia Department of Community Affairs | GA | state | $40K | none |
| Tennessee General Assembly | TN | state | $244K | none |
| Georgia Department of Natural Resources | GA | state | $130K | none |
| Missouri State Treasurer | MO | state | $29K | none |
| Illinois Department of Financial and Professional Regulation | IL | state | $76K | none |
| Ohio Department of Natural Resources | OH | state | $51K | ambiguous (st-07, st-09) |
| Missouri Public Service Commission | MO | state | $27K | none |
| Georgia Environmental Protection Division | GA | state | $25K | none |
| Placer County CA | CA | local_ent | $151K | substate_unassigned (lent-02, lent-03) |
| Missouri Department of Elementary and Secondary Education | MO | state | $71K | none |
| Idaho Labor Department | ID | state | $89K | none |
| Los Angeles, CA | CA | local_ent | $1.77M | substate_unassigned (lent-02, lent-03) |
| Riverside County CA | CA | local_ent | $217K | substate_unassigned (lent-02, lent-03) |
| Ohio Workers' Compensation Bureau | OH | state | $155K | ambiguous (st-07, st-09) |
| Missouri Department of Social Services | MO | state | $0K | none |
| Wyoming Department of Environmental Quality | WY | state | $0K | none |

## Coverage by territory (current: XP today, CSC today)

| Territory | Book | Accts | ARR | Both | XP only | CSC only | Neither | Neither ARR | No CS row |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AK, WA, OR | state | 9 | $1.23M | 0 | 9 | 0 | 0 | $0K | 9 |
| CA, HI | state | 20 | $3.30M | 0 | 16 | 0 | 0 | $0K | 20 |
| AZ, NM, NV | state | 17 | $1.15M | 0 | 17 | 0 | 0 | $0K | 17 |
| CO, UT | state | 5 | $403K | 0 | 5 | 0 | 0 | $0K | 5 |
| KS, NE, OK | state | 6 | $482K | 0 | 6 | 0 | 0 | $0K | 6 |
| WI, MN | state | 6 | $190K | 0 | 6 | 0 | 0 | $0K | 6 |
| IA, KY, MI, OH | state | 5 | $1.45M | 0 | 5 | 0 | 0 | $0K | 5 |
| TX | state | 13 | $2.01M | 0 | 13 | 0 | 0 | $0K | 13 |
| FL, LA | state | 7 | $664K | 0 | 7 | 0 | 0 | $0K | 7 |
| NY, VA, MD (Ben's SAM accounts) | state | 2 | $1.60M | 0 | 1 | 0 | 0 | $0K | 2 |
| NY, NJ, DE, MA, RI, VT, CT, NH | state | 8 | $1.22M | 0 | 8 | 0 | 0 | $0K | 8 |
| AK, WA, OR | local_ent | 1 | $230K | 0 | 1 | 0 | 0 | $0K | 1 |
| SoCal, AZ, NV, NM | local_ent | 4 | $456K | 0 | 4 | 0 | 0 | $0K | 3 |
| CO, UT, ID, MT, WY | local_ent | 2 | $702K | 0 | 2 | 0 | 0 | $0K | 1 |
| ND, SD, NE, KS, OK | local_ent | 2 | $329K | 0 | 2 | 0 | 0 | $0K | 2 |
| MN, WI, IA | local_ent | 6 | $923K | 0 | 6 | 0 | 0 | $0K | 1 |
| IL, IN, MI | local_ent | 6 | $2.23M | 0 | 6 | 0 | 0 | $0K | 3 |
| OH, WV, VA, DE, MD, KY | local_ent | 8 | $2.94M | 1 | 7 | 0 | 0 | $0K | 2 |
| NY, NJ, PA, CT, RI, MA, VT, NH, ME | local_ent | 5 | $391K | 1 | 4 | 0 | 0 | $0K | 1 |
| FL, GA | local_ent | 12 | $2.85M | 1 | 11 | 0 | 0 | $0K | 4 |
| NC, SC | local_ent | 3 | $440K | 0 | 3 | 0 | 0 | $0K | 2 |
| LA, MO, MS, AL, TN, AR | local_ent | 8 | $1.96M | 1 | 7 | 0 | 0 | $0K | 4 |
| TX | local_ent | 8 | $2.61M | 3 | 5 | 0 | 0 | $0K | 0 |
| Federal | federal | 10 | $21.81M | 0 | 10 | 0 | 0 | $0K | 10 |
| SMG 1 | local_mm | 7 | $760K | 2 | 5 | 0 | 0 | $0K | 4 |
| SMG 2 | local_mm | 4 | $528K | 0 | 4 | 0 | 0 | $0K | 1 |
| SMG 3 | local_mm | 7 | $728K | 2 | 5 | 0 | 0 | $0K | 1 |
| SMG 4 | local_mm | 7 | $772K | 1 | 6 | 0 | 0 | $0K | 1 |
| SMG 5 | local_mm | 7 | $661K | 0 | 7 | 0 | 0 | $0K | 1 |
| SMG 6 | local_mm | 7 | $858K | 0 | 7 | 0 | 0 | $0K | 1 |
| SMG 7 | local_mm | 7 | $599K | 1 | 6 | 0 | 0 | $0K | 3 |
| SMG 8 | local_mm | 3 | $326K | 0 | 3 | 0 | 0 | $0K | 0 |
| SMG 9 | local_mm | 7 | $522K | 1 | 6 | 0 | 0 | $0K | 4 |
| SMG 10 | local_mm | 7 | $500K | 1 | 6 | 0 | 0 | $0K | 2 |
| SMG 11 | local_mm | 7 | $837K | 1 | 6 | 0 | 0 | $0K | 3 |
| SMG 12 | local_mm | 5 | $661K | 0 | 5 | 0 | 0 | $0K | 3 |
| SMG 13 | local_mm | 6 | $552K | 0 | 6 | 0 | 0 | $0K | 1 |
| SMG 14 | local_mm | 7 | $615K | 1 | 6 | 0 | 0 | $0K | 3 |
| SMG 15 | local_mm | 7 | $326K | 0 | 7 | 0 | 0 | $0K | 5 |
| SMG 16 | local_mm | 5 | $310K | 0 | 5 | 0 | 0 | $0K | 3 |
| SMG 17 | local_mm | 3 | $396K | 0 | 3 | 0 | 0 | $0K | 1 |
| SMG 18 | local_mm | 6 | $289K | 0 | 6 | 0 | 0 | $0K | 3 |
| SMG 19 | local_mm | 7 | $572K | 2 | 5 | 0 | 0 | $0K | 1 |
| SMG 20 | local_mm | 7 | $626K | 0 | 7 | 0 | 0 | $0K | 5 |
| SMG 21 | local_mm | 7 | $608K | 0 | 7 | 0 | 0 | $0K | 1 |
| SMG 22 | local_mm | 7 | $713K | 5 | 2 | 0 | 0 | $0K | 1 |
| SMG 23 | local_mm | 6 | $498K | 0 | 6 | 0 | 0 | $0K | 2 |
| SMG 24 | local_mm | 6 | $595K | 1 | 5 | 0 | 0 | $0K | 4 |
| SD 1 | local_mm | 2 | $214K | 0 | 2 | 0 | 0 | $0K | 1 |
| SD 2 | local_mm | 4 | $111K | 0 | 4 | 0 | 0 | $0K | 4 |
| SD 3 | local_mm | 4 | $324K | 2 | 2 | 0 | 0 | $0K | 1 |
| SD 4 | local_mm | 3 | $577K | 0 | 3 | 0 | 0 | $0K | 3 |
| SD 5 | local_mm | 4 | $347K | 0 | 4 | 0 | 0 | $0K | 1 |
| SD 6 | local_mm | 4 | $500K | 0 | 4 | 0 | 0 | $0K | 3 |
| SD 7 | local_mm | 4 | $213K | 0 | 4 | 0 | 0 | $0K | 4 |
| Edu 1 | local_mm | 4 | $206K | 1 | 3 | 0 | 0 | $0K | 3 |
| Edu 2 | local_mm | 4 | $281K | 0 | 4 | 0 | 0 | $0K | 1 |
| **All countable** | | 383 | $73.74M | 28 | 348 | 0 | 0 | $0K | 227 |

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
