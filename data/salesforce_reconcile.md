# Salesforce reconciliation

XP report Account_Team-Experience_Partners-2026-12-03-14-19-37_42c7.xlsx (as of 2026-12-03 14:19); CSC roster Acct_Roster-For_Updating_Territories-2026-12-03-14-19-51_185d.xlsx (as of 2026-12-03 14:19).

- Model accounts matched to Salesforce: 456 of 465 (name_state 451, federal_name 5).
- Current XP now follows Salesforce. It differs from the model's `cur` on 43 accounts.
- Matched accounts with a CSC on the Salesforce roster: 73.
- Market segment differs on 9 accounts. Not changed; the model's segment decides the book.
- In the model, not found in the Salesforce XP report: 9.
- In the Salesforce XP report (US), not in the model: 28. Not added: the model has no AE for them.
- Non-US accounts in the XP report, left out: 48.

## XP moves (model `cur` to Salesforce)

| From | To | Accounts |
|---|---|---:|
| Brooke Minichino | Halena Martin | 10 |
| Kristen Murphy | Ricardo Castro | 7 |
| Brooke Minichino | Andy O'Brien | 6 |
| Ashley Hill | Luis Aguilar | 5 |
| Ashley Hill | Tatiana Montero | 4 |
| Jr Wycinsky | Wendy Bhagat | 3 |
| Jake Sager | Savannah Lane | 2 |
| Kristen Murphy | Andrés Pérez | 2 |
| Andrés Pérez | Carlos Torres | 1 |
| Jake Sager | Kristen Murphy | 1 |
| Jake Sager | Ricardo Castro | 1 |
| Open XP2 (PT) | Paige Wendle | 1 |

## Accounts whose XP differs

| Account | State | Model cur | Salesforce | Model proposed |
|---|---|---|---|---|
| Perris, CA | CA | Andrés Pérez | Carlos Torres | Marcy Castro |
| Galveston County Consolidated Drainage District | TX | Ashley Hill | Luis Aguilar | Luis Aguilar |
| Tyler, TX | TX | Ashley Hill | Luis Aguilar | Luis Aguilar |
| Fort Collins, CO | CO | Ashley Hill | Tatiana Montero | Kerrian Dailey |
| Arizona Department of Environmental Quality | AZ | Ashley Hill | Tatiana Montero | Cody Nichols |
| California Department of Developmental Services | CA | Ashley Hill | Tatiana Montero | Open XP2 (PT) |
| Orland Park, IL | IL | Ashley Hill | Luis Aguilar | Andrés Pérez |
| Kansas State Department of Education | KS | Ashley Hill | Luis Aguilar | Alejandro Solano |
| Connecticut Public Utilities Regulatory Authority [PURA], | CT | Ashley Hill | Luis Aguilar | Halena Martin |
| Milton, WA | WA | Ashley Hill | Tatiana Montero | David Treminio |
| Wayne County MI | MI | Brooke Minichino | Andy O'Brien | Brooke Minichino |
| New Orleans LA | LA | Brooke Minichino | Halena Martin | Alejandro Solano |
| Capital Metropolitan Transportation Authority TX | TX | Brooke Minichino | Halena Martin | Luis Aguilar |
| Texas Department of Insurance | TX | Brooke Minichino | Andy O'Brien | Paige Wendle |
| Richland County SC | SC | Brooke Minichino | Andy O'Brien | Andy O'Brien |
| Washington County OR | OR | Brooke Minichino | Halena Martin | Paige Wendle |
| St. Paul MN | MN | Brooke Minichino | Andy O'Brien | Brooke Minichino |
| Ocala, FL | FL | Brooke Minichino | Halena Martin | Ricardo Castro |
| Laredo, TX | TX | Brooke Minichino | Halena Martin | Steffany Amador |
| Ramsey County MN | MN | Brooke Minichino | Andy O'Brien | Brooke Minichino |
| Florida Department of Law Enforcement | FL | Brooke Minichino | Halena Martin | Carolina Cambronero |
| Palm Beach County FL Sheriff’s Office | FL | Brooke Minichino | Andy O'Brien | Carolina Cambronero |
| Gresham, OR | OR | Brooke Minichino | Halena Martin | David Treminio |
| Alabama Department of Education | AL | Brooke Minichino | Halena Martin | Taylor Roman |
| Metropolitan Public Transportation Authority (MPTA) | NC | Brooke Minichino | Halena Martin | Ricardo Castro |
| Montgomery, AL | AL | Brooke Minichino | Halena Martin | Taylor Roman |
| California Department of State Hospitals | CA | Jake Sager | Savannah Lane | Open XP2 (PT) |
| South Sioux City, NE | NE | Jake Sager | Kristen Murphy | Kerrian Dailey |
| New York Office of the Inspector General | NY | Jake Sager | Savannah Lane | Taylor Roman |
| West Chicago, IL | IL | Jake Sager | Ricardo Castro | Andrés Pérez |
| Sunrise, FL | FL | Kristen Murphy | Ricardo Castro | Natalia Sanchez |
| Burbank CA | CA | Kristen Murphy | Andrés Pérez | Marcy Castro |
| Catoosa County GA | GA | Kristen Murphy | Ricardo Castro | Ricardo Castro |
| Johns Creek, GA | GA | Kristen Murphy | Ricardo Castro | Ricardo Castro |
| Fauquier County, VA | VA | Kristen Murphy | Ricardo Castro | Eduardo Ruiz |
| Venice, FL | FL | Kristen Murphy | Andrés Pérez | Ricardo Castro |
| Delray Beach, FL | FL | Kristen Murphy | Ricardo Castro | Natalia Sanchez |
| Polk State College | FL | Kristen Murphy | Ricardo Castro | Ricardo Castro |
| Palmetto Bay, FL | FL | Kristen Murphy | Ricardo Castro | Natalia Sanchez |
| Department of Veterans Affairs (VA) | DC | Jr Wycinsky | Wendy Bhagat | Jr Wycinsky |
| Department of Homeland Security (DHS) | DC | Jr Wycinsky | Wendy Bhagat | Jr Wycinsky |
| Office of the Assistant Secretary for Health (HHS OASH) | DC | Jr Wycinsky | Wendy Bhagat | Jr Wycinsky |
| California Franchise Tax Board | CA | Open XP2 (PT) | Paige Wendle | Open XP2 (PT) |

## Segment differs

| Account | State | Model | Salesforce |
|---|---|---|---|
| Hillsborough County FL, Environmental Protection Commission | FL | Local SMG | Local ENT |
| Housing Authority of the City of Pittsburgh | PA | Local SMG | Local ENT |
| North Central Texas Council of Governments | TX | Local SMG | Local ENT |
| Sarasota County/Clerk of the Circuit Court - FL | FL | Local SMG | Local ENT |
| North Collier Fire Control and Rescue District | FL | Local SMG | Local ENT |
| Metropolitan Water District of Southern California | CA | Local SMG | Local ENT |
| Houston Independent School District | TX | Local SMG | Local ENT |
| North Jersey Transportation Planning Authority | NJ | Local SMG | Local ENT |
| Tri-County Metropolitan Transportation District of Oregon (TriMet) | OR | Local SMG | Local ENT |

## In the model, not in the Salesforce XP report

| Account | State | Segment | Model cur |
|---|---|---|---|
| UTIMCO | TX | Local SMG | Ashley Hill |
| Virginia Beach, VA | VA | Local ENT | Carolina Cambronero |
| Kentucky Tourism, Arts and Heritage Cabinet | KY | Private Sector | Carolina Prieto |
| Missouri Department of Social Services | MO | State | Marcy Castro |
| Maryland Coordination Analysis Center | MD | State | Taylor Roman |
| Wyoming Department of Environmental Quality | WY | State | Carolina Prieto |
| California Department of Social Services | CA | State | Open XP2 (PT) |
| California Department of Transportation (Caltrans) | CA | State | Open XP2 (PT) |
| California Department of Water Resources | CA | State | Open XP2 (PT) |

## In Salesforce, not in the model

| Account | State | Segment | XP | CSC |
|---|---|---|---|---|
| Philadelphia Capital Program | PA | Local ENT | Andrew OBrien | Gar Haywood |
| Credit River, MN | MN | Local SMG | Ashley Hill | Fernando Carrillo |
| Virginia Department of General Services | VA | State | Brooke Minichino | - |
| Virginia Beach Planning, VA | VA | Local ENT | Carolina Cambronero | - |
| North Dakota Department of Transportation | ND | State | Carolina Prieto | - |
| North Dakota Highway Patrol | ND | State | Carolina Prieto | - |
| North Dakota Game & Fish Department | ND | State | Carolina Prieto | - |
| North Dakota Public Employees Retirement System | ND | State | Carolina Prieto | - |
| Glenwood Springs, CO | CO | Local SMG | Cody Nichols | - |
| Deltona, FL | FL | Local SMG | Eduardo Ruiz | Natalia Rodriguez |
| Brevard County FL | FL | Local ENT | Halena Martin | Megan Boven |
| Arkansas Department of Transportation | AR | State | Halena Martin | Carly Weigel |
| Santa Clara Valley Transportation Authority (VTA) | CA | Local ENT | Kristen Murphy | Zury Molina |
| North Port, FL | FL | Local SMG | Kristen Murphy | Natalia Rodriguez |
| Henrico County VA | VA | Local ENT | Kristen Murphy | Kayla Azofeifa |
| San Marcos, CA | CA | Local SMG | Kristen Murphy | Alejandro Jimenez |
| Rock Hill, SC | SC | Local SMG | Kristen Murphy | Luisana Durán |
| Jefferson County WA | WA | Local SMG | Kristen Murphy | Cameron Pfeiffer |
| Conroe Independent School District | TX | Local SMG | Kristen Murphy | Pablo Pena |
| Bexar County TX | TX | Local ENT | Luis Aguilar | Jose Moya |
| DuPage County IL | IL | Local ENT | Luis Aguilar | Matt Pesek |
| Park Ridge, IL | IL | Local SMG | Luis Aguilar | Tawny Evans |
| Center for Medicare & Medicaid Services (CMS) | VA | Federal | Mike Lin | Abi Falgout |
| Boulder County CO | CO | Local ENT | Ogi Micic | Jose Munoz |
| Sacramento, CA | CA | Local ENT | Ogi Micic | Alejandro Jimenez |
| Surfside, FL | FL | Local SMG | Ricardo Castro | Jerson Fallas |
| San Luis Obispo County CA | CA | Local ENT | Tatiana Montero | Rafael Sequeira |
| Financial Crimes Enforcement Network (FinCEN) | VA | Federal | Wendy Bhagat | Andree Beals |
