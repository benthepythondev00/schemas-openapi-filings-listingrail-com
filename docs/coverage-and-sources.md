# FilingWire coverage and official sources

FilingWire is configured for 18 US state registries across 18 states and 21 official state and municipal source datasets. Texas, Pennsylvania and California each publish two sources in the feed. Each row carries the `source_agency` and `source_dataset` URL of its official record, and `source_id` identifies the registry source in REST API and webhook rows.

## Current counts

Snapshot from `GET https://filings.listingrail.com/health` on 2026-12-24:

| Field | Value |
| --- | ---: |
| `states_configured` | 18 |
| `states_with_data` | 17 |
| `total_filings` | 19,127 |
| `last_7d` | 4,480 |
| `latest_sync_at` | `2026-12-24T11:01:13Z` |

Iowa is configured but had no synced rows on that date, so it was not counted as active. Run `GET https://filings.listingrail.com/health` for live values. Counts change with each daily 7:00 AM ET sync.

## Configured registries

| `source_id` | State | `filing_kind` | Publishing agency | Official dataset URL | License note |
| --- | --- | --- | --- | --- | --- |
| `TX_SALES_TAX` | TX | `sales_tax_permit` | Texas Comptroller of Public Accounts | https://data.texas.gov/dataset/Active-Sales-Tax-Permit-Holders/jrea-zgmq | Texas Open Data Portal public domain. |
| `TX_FRANCHISE` | TX | `sos_entity` | Texas Comptroller / Secretary of State | https://data.texas.gov/dataset/Active-Franchise-Tax-Permit-Holders/9cir-efmm | Texas Open Data Portal public domain. |
| `NY_DOS` | NY | `sos_entity` | New York Department of State | https://data.ny.gov/Economic-Development/Active-Corporations-Beginning-1800/n9v6-gdp6 | Open Data NY public record. |
| `CO_SOS` | CO | `sos_entity` | Colorado Secretary of State | https://data.colorado.gov/Business/Business-Entities-in-Colorado/4ykn-tg5h | Colorado Information Marketplace public domain. |
| `CT_SOS` | CT | `sos_entity` | Connecticut Secretary of the State | https://data.ct.gov/Business/Business-Master/n7gp-d28j | CT Open Data public record. |
| `OR_SOS` | OR | `sos_entity` | Oregon Secretary of State | https://data.oregon.gov/Business/Active-Businesses/tckn-sxa6 | Oregon Open Data public record. |
| `PA_SALES_TAX` | PA | `sales_tax_permit` | Pennsylvania Department of Revenue | https://data.pa.gov/dataset/Sales-Use-Hotel-Occupancy-Tax-Licenses-and-Certifi/ugeq-ckxd | OpenDataPA public record. |
| `PA_DOS` | PA | `sos_entity` | Pennsylvania Department of State | https://data.pa.gov/dataset/Registered-Businesses-in-PA-Current-by-County/xvd7-5r2c | OpenDataPA public record. |
| `FL_SUNBIZ` | FL | `sos_entity` | Florida Division of Corporations (Sunbiz) | https://dos.fl.gov/sunbiz/other-services/data-downloads/ | Florida public record daily workday SFTP. |
| `IA_SOS` | IA | `sos_entity` | Iowa Secretary of State | https://data.iowa.gov/ | Iowa Open Data public record. |
| `DE_REV` | DE | `business_license` | Delaware Division of Revenue | https://data.delaware.gov/Economy-and-Workforce/Delaware-Business-Licenses/5zy2-grhr | Delaware Open Data public record. |
| `CA_LA` | CA | `business_license` | Los Angeles Office of Finance | https://data.lacity.org/Administration-Finance/Listing-of-Active-Businesses/6rrh-rzua | City of Los Angeles Open Data. |
| `CA_SF` | CA | `business_license` | San Francisco Treasurer & Tax Collector | https://data.sfgov.org/Economy-and-Community/Registered-Business-Locations-San-Francisco/g8m3-pdis | DataSF public domain. |
| `WA_SEATTLE` | WA | `business_license` | City of Seattle Open Data | https://cos-data.seattle.gov/dataset/Active-Business-License-Tax-Certificate/wnbq-64tb | Seattle Open Data public record. |
| `IL_CHICAGO` | IL | `business_license` | City of Chicago BACP | https://data.cityofchicago.org/Community-Economic-Development/Business-Licenses/r5kz-chrr | Chicago Data Portal public record. |
| `LA_NOLA` | LA | `business_license` | New Orleans Bureau of Revenue | https://data.nola.gov/Economy-and-Workforce/Occupational-Business-Licenses/hjcd-grvu | Data NOLA public record. |
| `MO_KC` | MO | `business_license` | Kansas City Finance Department | https://data.kcmo.org/Finance/Business-License-Holders/pnm4-68wg | Open Data KC public record. |
| `VA_NORFOLK` | VA | `business_license` | Norfolk Commissioner of the Revenue | https://data.norfolk.gov/Business/Business-Licenses/dpi6-sct5 | Norfolk Open Data public record. |
| `NJ_SAVI` | NJ | `business_license` | New Jersey Department of the Treasury | https://data.nj.gov/dataset/NJSAVI/tfhb-8beb | NJ Open Data public record. |
| `MA_CAMBRIDGE` | MA | `sos_entity` | City of Cambridge Open Data | https://data.cambridgema.gov/dataset/Non-Profit-Corporations/qyv9-s3hq | Cambridge Open Data public record. |
| `OH_CINCINNATI` | OH | `business_license` | City of Cincinnati Open Data | https://data.cincinnati-oh.gov/dataset/Business-Licenses/7dk3-gngs | Open Data Cincy public record. |

## State coverage

Configured states: CA, CO, CT, DE, FL, IA, IL, LA, MA, MO, NJ, NY, OH, OR, PA, TX, VA, WA. On 2026-12-24, 17 of the 18 configured states had synced rows; Iowa was configured without synced rows.

## Filing kinds

- `sales_tax_permit`: state sales-tax or similar permit and license files, including Texas Comptroller Active Sales Tax Permit Holders with 6-digit NAICS codes and first sales dates, and Pennsylvania Department of Revenue tax license files.
- `sos_entity`: Secretary of State or Comptroller business entity and franchise tax registrations, plus the Florida Sunbiz daily workday SFTP drop.
- `business_license`: state and municipal business license datasets from Delaware, Los Angeles, San Francisco, Seattle, Chicago, New Orleans, Kansas City, Norfolk, New Jersey and Cincinnati.

## Field coverage by source

Coverage and fields vary by source. Some sources publish NAICS codes or descriptions, others do not. Some publish filing dates, registered agents or county names, others publish none of those fields. Missing values are `null` in JSON and empty in CSV; they are not guessed or imputed. A registration does not establish an opening date, revenue or active operation.

## Refresh and delivery

FilingWire syncs the official datasets daily and delivers at 7:00 AM ET as CSV email, JSON webhooks on Pro and Agency plans and the REST API on the Agency plan. Official public records remain subject to each source agency's terms. See [https://filings.listingrail.com/terms](https://filings.listingrail.com/terms) for the FilingWire terms of use.
