# Old addresses on staging: 2026-11-24-retest

295 addresses tried. Passed: 78.

| Scenario | Passed | Tried | Not run yet | Failures |
|---|---|---|---|---|
| UAT sheet samples | 11 | 25 | 0 | wrong page 10, not found 4 |
| Version landing pages | 2 | 5 | 0 | not found 3 |
| Topic pages | 0 | 5 | 0 | wrong page 3, not redirected 1, not found 1 |
| Topic links with # (browser) | 2 | 5 | 0 | not found 2, wrong page 1 |
| Each help format | 4 | 12 | 0 | wrong page 5, not found 3 |
| PDF and text files | 2 | 6 | 0 | not found 2, wrong page 2 |
| /emp/ and /dyno/ addresses | 1 | 8 | 0 | wrong page 3, not redirected 2, not found 2 |
| Shortened product folders | 0 | 4 | 0 | not found 4 |
| Old product names with _ | 0 | 4 | 0 | not found 3, wrong page 1 |
| Old pages with no redirect row | 1 | 4 | 0 | not found 3 |
| API reference | 2 | 3 | 0 | not found 1 |
| Old product pages | 0 | 7 | 0 | not found 7 |
| ibi and translated help | 2 | 7 | 0 | not found 2, wrong page 2, not redirected 1 |
| Versions not on the new site | 0 | 1 | 0 | not found 1 |
| Address variations | 3 | 9 | 0 | wrong page 4, not redirected 2 |
| Go URLs | 4 | 8 | 0 | not found 4 |
| Landing pages, doc/<sub>/html/ | 2 | 8 | 0 | not found 6 |
| Topics, doc/<sub>/html/ | 1 | 5 | 0 | not found 3, wrong page 1 |
| Product that never existed | 1 | 2 | 0 | wrong page 1 |
| Version that never existed | 2 | 2 | 0 | – |
| Page that never existed | 2 | 2 | 0 | – |
| Page under the wrong version | 1 | 2 | 0 | wrong page 1 |
| Address on the wrong site | 1 | 2 | 0 | wrong page 1 |
| Attempts to leave the site | 5 | 5 | 0 | – |
| Malformed addresses | 6 | 6 | 0 | – |
| Help buttons | 12 | 124 | 0 | wrong page 81, not found 27, not redirected 4 |
| Help buttons, bad identifiers | 11 | 24 | 0 | wrong page 13 |

## How addresses were redirected

- version fallback: 107
- site-wide rule (no match): 56
- site-wide rule: 37
- none: 25
- Go rule, then site-wide rule (no match): 19
- 301.yml: 14
- product fallback: 10
- Go rule, then version fallback: 10
- CSH map: 8
- Go rule, then CSH map: 4
- site-wide rule, then 301.yml: 2
- Go rule, then product fallback: 2
- Go rule: 1

## Bad addresses: 21 of 21 handled safely


## Help buttons by product

- ibi-webfocus-client 9.3.1: 8 of 12 passed
- ibi-webfocus-client 9.3.6: 0 of 6 passed
- tibco-businessconnect-container-edition 1.7.0: 0 of 12 passed
- tibco-businessconnect-services-plug-in 6.3.0: 0 of 6 passed
- tibco-bw-plugin-activespaces 8.1.1: 0 of 12 passed
- tibco-bw-plugin-ai 6.0.1: 0 of 12 passed
- tibco-bw-plugin-sftp 6.2.0: 0 of 12 passed
- tibco-bw-plugin-siebel 7.3.0: 0 of 12 passed
- tibco-bw-plugin-tibco-ftl 6.7.1: 0 of 12 passed
- tibco-bw-plugin-tibco-patterns 6.1.2: 0 of 12 passed
- tibco-control-plane 1.17.0: 0 of 12 passed
- tibco-flogo 2.26.8: 4 of 4 passed

## Failures by kind

- **Help buttons: wrong page** (version fallback), 66:
  - `https://stg-docs.tibco.com/content/tibco/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/csh#cshid=bw_siebel_bw_siebel_InvokeWorkflow` → `https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/home.html` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/invoke-business-object-activity.html#invoke-workflow-activity)
  - `https://stg-docs.tibco.com/tibco/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/csh#cshid=bw_siebel_bw_siebel_InvokeWorkflow` → `https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/home.html` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/invoke-business-object-activity.html#invoke-workflow-activity)
  - `https://stg-docs.tibco.com/content/tibco/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/csh#cshid=bw.siebel_bw.siebel.SiebelEventProcess` → `https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/home.html` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/eventprocess-activity.html#eventprocess-activity)
- **Help buttons: not found** (Go rule, then site-wide rule (no match)), 15:
  - `https://docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html#cshid=bw_siebel_bw_siebel_InvokeWorkflow` → `https://stg-docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html?resolutionError=GO_URLS&resolutionReason=MAPPING_NOT_FOUND#cshid=bw_siebel_bw_siebel_InvokeWorkflow` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/invoke-business-object-activity.html#invoke-workflow-activity)
  - `https://docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html#cshid=bw.siebel_bw.siebel.SiebelEventProcess` → `https://stg-docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html?resolutionError=GO_URLS&resolutionReason=MAPPING_NOT_FOUND#cshid=bw.siebel_bw.siebel.SiebelEventProcess` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/eventprocess-activity.html#eventprocess-activity)
  - `https://docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html#cshid=bw_siebel_bw_siebel_SiebelEventProcess` → `https://stg-docs.tibco.com/go/bwpluginsiebel/7.0.0/doc/html?resolutionError=GO_URLS&resolutionReason=MAPPING_NOT_FOUND#cshid=bw_siebel_bw_siebel_SiebelEventProcess` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/eventprocess-activity.html#eventprocess-activity)
- **Help buttons, bad identifiers: wrong page** (site-wide rule), 13:
  - `https://stg-docs.ibi.com/ibi/es/es/ibi-webfocus-client/online-help/9-3-6/csh#cshid=no-such-id-x` → `https://stg-docs.ibi.com/` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-6.html)
  - `https://stg-docs.ibi.com/ibi/es/es/ibi-webfocus-client/online-help/9-3-6/csh#cshid=` → `https://stg-docs.ibi.com/` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-6.html)
  - `https://stg-docs.tibco.com/tibco/us/en/tibco-flogo/online-help/2-26-8/csh#cshid=` → `https://stg-docs.tibco.com/` (expected https://stg-docs.tibco.com/us/en/tibco-flogo/online-help/2-26-8.html)
- **Help buttons: not found** (site-wide rule (no match)), 12:
  - `https://docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm#cshid=bw_siebel_bw_siebel_InvokeWorkflow` → `https://stg-docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm?resolutionError=YAML_CSH&resolutionReason=FILE_NOT_FOUND#cshid=bw_siebel_bw_siebel_InvokeWorkflow` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/invoke-business-object-activity.html#invoke-workflow-activity)
  - `https://docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm#cshid=bw.siebel_bw.siebel.SiebelEventProcess` → `https://stg-docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm?resolutionError=YAML_CSH&resolutionReason=FILE_NOT_FOUND#cshid=bw.siebel_bw.siebel.SiebelEventProcess` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/eventprocess-activity.html#eventprocess-activity)
  - `https://docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm#cshid=bw_siebel_bw_siebel_SiebelEventProcess` → `https://stg-docs.tibco.com/pub/bwpluginsiebel/7.3.0/doc/html/Default.htm?resolutionError=YAML_CSH&resolutionReason=FILE_NOT_FOUND#cshid=bw_siebel_bw_siebel_SiebelEventProcess` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/7-3-0/users-guide/siebel-palette/eventprocess-activity.html#eventprocess-activity)
- **Help buttons: wrong page** (Go rule, then version fallback), 9:
  - `https://docs.tibco.com/go/bcce/1.7.0/doc/html#cshid=BusinessAgreements` → `https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/tibco-businessconnect-container-edition.html` (expected https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/trading-partner-management/partners.html#business-agreement-overview)
  - `https://docs.tibco.com/go/bcce/1.7.0/doc/html#cshid=OutboundProtocol` → `https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/tibco-businessconnect-container-edition.html` (expected https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/trading-partner-management/system-settings/general.html#outbound-protocol)
  - `https://docs.tibco.com/go/bcce/1.7.0/doc/html#cshid=UserGroups` → `https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/tibco-businessconnect-container-edition.html` (expected https://stg-docs.tibco.com/us/en/tibco-businessconnect-container-edition/online-help/1-7-0/trading-partner-management/operations-editor.html#user-groups)
- **Old product pages: not found** (none), 7:
  - `https://docs.tibco.com/products/tibco-messaging-schema-repository-for-apache-kafka-enterprise-edition` → `https://stg-docs.tibco.com/products/tibco-messaging-schema-repository-for-apache-kafka-enterprise-edition` (expected https://stg-docs.tibco.com/us/en/tibco-messaging-schema-repository-kafka-ee.html)
  - `https://docs.tibco.com/products/tibco-activematrix-businessworks-plug-in-for-oracle-tuxedo` → `https://stg-docs.tibco.com/products/tibco-activematrix-businessworks-plug-in-for-oracle-tuxedo` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-oracle-tuxedo.html)
  - `https://docs.tibco.com/products/adtuxedo` → `https://stg-docs.tibco.com/products/adtuxedo` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-oracle-tuxedo.html)
- **Help buttons: wrong page** (site-wide rule), 6:
  - `https://stg-docs.ibi.com/content/ibi/es/es/ibi-webfocus-client/online-help/9-3-6/csh#cshid=admcon_source_code_management` → `https://stg-docs.ibi.com/` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-6/securityAdmin/apps_settings_910.html#configuracion-de-gestion-de-codigo-fuente)
  - `https://stg-docs.ibi.com/ibi/es/es/ibi-webfocus-client/online-help/9-3-6/csh#cshid=admcon_source_code_management` → `https://stg-docs.ibi.com/` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-6/securityAdmin/apps_settings_910.html#configuracion-de-gestion-de-codigo-fuente)
  - `https://stg-docs.ibi.com/content/ibi/es/es/ibi-webfocus-client/online-help/9-3-6/csh#cshid=foc_aggr_cnt-dst` → `https://stg-docs.ibi.com/` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-6/910-crlang/dis24.html)
- **Landing pages, doc/<sub>/html/: not found** (site-wide rule (no match)), 6:
  - `https://docs.tibco.com/pub/bwpluginsiebel/6.1.0/doc/adsbl/html/index.htm` → `https://stg-docs.tibco.com/pub/bwpluginsiebel/6.1.0/doc/adsbl/html/index.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-siebel/online-help/6-1-0.html)
  - `https://docs.tibco.com/pub/bwpluginrestjson/2.1.0/doc/bwpluginrestjson/html/index.htm` → `https://stg-docs.tibco.com/pub/bwpluginrestjson/2.1.0/doc/bwpluginrestjson/html/index.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-rest-and-json/online-help/2-1-0.html)
  - `https://docs.tibco.com/pub/bwpluginpatterns/6.1.0/doc/bwpluginpatterns/html/Default.htm` → `https://stg-docs.tibco.com/pub/bwpluginpatterns/6.1.0/doc/bwpluginpatterns/html/Default.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-tibco-patterns/online-help/6-1-0.html)
- **UAT sheet samples: wrong page** (product fallback), 5:
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/html/Default.htm` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-16-1.html)
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/html/Default.htm#getting-started/_Getting_Started.htm?TocPath=Getting%2520Started%257CTIBCO%2520ActiveMatrix%2520BusinessWorks%25E2%2584%25A2%2520Getting%2520Started%257C_____0` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-16-1/tibco-activematrix-businessworks/getting-started.html#tibco-activematrix-businessworkstm-getting-started)
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/html/concepts/Business_Integration.htm` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-16-1/tibco-activematrix-businessworks/concepts/business-integration.html#business-integration)
- **Each help format: wrong page** (version fallback), 4:
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.15.1/doc/html/tib_bw_palette_reference/palref.4.009.htm` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-1/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-1/tib_bw_palette_reference/palref.4.009.html)
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.15.1/doc/html/tib_bw_concepts/bw_concepts.3.40.htm` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-1/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-1/tib_bw_concepts/bw_concepts.3.40.html)
  - `https://docs.tibco.com/pub/str/11.1.2/doc/html/admin/cloud-envsupport.html` → `https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/admin/cloud-envsupport.html)
- **Shortened product folders: not found** (site-wide rule (no match)), 4:
  - `https://docs.tibco.com/pub/bwpluginhl7/8.2.1/doc/html/GUID-3248678D-E0D8-4359-85DA-BA320242165D.html` → `https://stg-docs.tibco.com/pub/bwpluginhl7/8.2.1/doc/html/GUID-3248678D-E0D8-4359-85DA-BA320242165D.html?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-hl7-with-fhir/online-help/8-2-1/validateresource-example.html#exporting-logs)
  - `https://docs.tibco.com/pub/bwpluginfiles/8.2.0/doc/html/GUID-2308C815-F010-41E8-AD2B-D86AC19B8B7A.html` → `https://stg-docs.tibco.com/pub/bwpluginfiles/8.2.0/doc/html/GUID-2308C815-F010-41E8-AD2B-D86AC19B8B7A.html?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-files-for-unix-and-windows/online-help/8-2-0/tibco-activematrix-businessworks-plug-files-unix-2/installation-overview.html#installation-account)
  - `https://docs.tibco.com/pub/bwdcp/5.0.0/doc/html/users-guide/latin-normalization-in-character-sets.htm` → `https://stg-docs.tibco.com/pub/bwdcp/5.0.0/doc/html/users-guide/latin-normalization-in-character-sets.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-data-conversion/online-help/5-0-0/user-guide/latin-normalization-in-character-sets.html#latin-normalization-in-character-sets)
- **Address variations: wrong page** (version fallback), 4:
  - `https://docs.tibco.com/pub/rendezvous/8.8.1/DOC/HTML/cpp-reference/Validity_of_Data_Extracted_From_Message_Fields.htm` → `https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-1/tibco-rendezvous.html` (expected https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-1/cpp-reference/data/validity-of-data-extracted-from-message-fields.html#validity-of-data-extracted-from-message-fields)
  - `https://docs.tibco.com/pub/rendezvous/8.8.1/doc/html/cpp-reference/Validity_of_Data_Extracted_From_Message_Fields.htm/` → `https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-1/tibco-rendezvous.html` (expected https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-1/cpp-reference/data/validity-of-data-extracted-from-message-fields.html#validity-of-data-extracted-from-message-fields)
  - `https://docs.tibco.com/pub/business-studio-bpm-edition/5.6.0/DOC/HTML/modeling-guide/creating-dynamic-sub-processes-1.html` → `https://stg-docs.tibco.com/us/en/tibco-business-studio-bpm-edition/online-help/5-6-0/tibco-business-studio-bpm-edition.html` (expected https://stg-docs.tibco.com/us/en/tibco-business-studio-bpm-edition/online-help/5-6-0/modeling-guide/bpm-packages-and-processes/activities/sub-process-call-tasks/inline-sub-process-in-detail.html#creating-dynamic-sub-processes)
- **Go URLs: not found** (Go rule, then site-wide rule (no match)), 4:
  - `https://docs.tibco.com/go/bwplugindynamicscrm/6.8.0/doc/html` → `https://stg-docs.tibco.com/go/bwplugindynamicscrm/6.8.0/doc/html?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-microsoft-dynamics-crm.html)
  - `https://docs.tibco.com/go/bcce-rn/1.7.0/doc/html` → `https://stg-docs.tibco.com/go/bcce-rn/1.7.0/doc/html?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-businessconnect-ce-rosettanet-protocol/online-help/1-7-0.html)
  - `https://docs.tibco.com/go/bwpluginawsm/6.4.0/doc/html` → `https://stg-docs.tibco.com/go/bwpluginawsm/6.4.0/doc/html?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-amazon-sqs-and-sns.html)
- **Help buttons: not redirected** (none), 4:
  - `https://docs.tibco.com/pub/wf-wf/9.3.1/doc/html/Default.htm#cshid=admcon_parameter_prompting` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.1/doc/html/Default.htm#cshid=admcon_parameter_prompting` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-1/security-and-administration/configuration-settings/application-settings.html#parameter-prompting-settings)
  - `https://stg-docs.ibi.com/content/ibi/us/en/ibi-webfocus-client/online-help/9-3-1/csh#cshid=admcon_legacy_cluster` → `https://stg-docs.ibi.com/content/ibi/us/en/ibi-webfocus-client/online-help/9-3-1/csh#cshid=admcon_legacy_cluster` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-1/security-and-administration/configuring-the-ibi-webfocus-client/configuring-and-customizing-your-environment.html#managing-legacy-cluster-configurations)
  - `https://stg-docs.ibi.com/ibi/us/en/ibi-webfocus-client/online-help/9-3-1/csh#cshid=admcon_legacy_cluster` → `https://stg-docs.ibi.com/ibi/us/en/ibi-webfocus-client/online-help/9-3-1/csh#cshid=admcon_legacy_cluster` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-1/security-and-administration/configuring-the-ibi-webfocus-client/configuring-and-customizing-your-environment.html#managing-legacy-cluster-configurations)
- **UAT sheet samples: wrong page** (site-wide rule), 3:
  - `https://docs.tibco.com/dyno/flogo/2.26.9/TIB_flogo_2.26.9_readme.txt` → `https://stg-docs.tibco.com/us/en/tibco-flogo/online-help/2-26-9/tibco-flogo.html` (expected https://stg-docs.tibco.com/us/en/tibco-flogo.html)
  - `https://docs.tibco.com/pub/flogo/2.26.9/doc/pdf/TIB_flogo_2.26.9_security-guide.pdf?id=4` → `https://stg-docs.tibco.com/us/en/tibco-flogo/online-help/2-26-9/tibco-flogo.html` (expected https://stg-docs.tibco.com/us/en/tibco-flogo.html)
  - `https://docs.tibco.com/pub/wf-as/9.3.7/doc/html/en-us/Default.htm#maintain-data-get-started/04cpt29.htm#` → `https://stg-docs.ibi.com/us/en/ibi-webfocus-app-studio/online-help/9-3-7/maintain-data-getting-started/app-studio-maintain-data-concepts/forms-and-event-driven-processing.html#` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-app-studio/online-help/9-3-7.html)
- **UAT sheet samples: not found** (none), 3:
  - `https://docs.tibco.com/products/tibco-streaming-11-1-2` → `https://stg-docs.tibco.com/products/tibco-streaming-11-1-2` (expected product_page)
  - `https://docs.tibco.com/products/ibi` → `https://stg-docs.tibco.com/products/ibi` (expected product_page)
  - `https://docs.tibco.com/products/ibi-webfocus-dsml-services-container-edition-latest` → `https://stg-docs.tibco.com/products/ibi-webfocus-dsml-services-container-edition-latest` (expected product_page)
- **Version landing pages: not found** (site-wide rule (no match)), 3:
  - `https://docs.tibco.com/pub/bwpluginpatterns/6.1.0/doc/bwpluginpatterns/html/Default.htm` → `https://stg-docs.tibco.com/pub/bwpluginpatterns/6.1.0/doc/bwpluginpatterns/html/Default.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-tibco-patterns/online-help/6-1-0.html)
  - `https://docs.tibco.com/pub/adswift/5.25.0/doc/adswift/html/Default.htm` → `https://stg-docs.tibco.com/pub/adswift/5.25.0/doc/adswift/html/Default.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-swift/online-help/5-25-0.html)
  - `https://docs.tibco.com/pub/bwmi/6.4.0/doc/html/Default.htm` → `https://stg-docs.tibco.com/pub/bwmi/6.4.0/doc/html/Default.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-mobile-integration/online-help/6-4-0.html)
- **Each help format: not found** (site-wide rule (no match)), 3:
  - `https://docs.tibco.com/pub/fsp_edisim/6.21.0/doc/html/Business-Rules/Appendix_C_Code_Tables.htm` → `https://stg-docs.tibco.com/pub/fsp_edisim/6.21.0/doc/html/Business-Rules/Appendix_C_Code_Tables.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-foresight-edisim/online-help/6-21-0/business-rules/appendix-b-validator-error-messages.html#appendix-c-code-tables)
  - `https://docs.tibco.com/pub/bwpluginhl7/8.4.0/doc/html/GUID-3CA03925-745C-46B0-A34D-BC5D34600117.html` → `https://stg-docs.tibco.com/pub/bwpluginhl7/8.4.0/doc/html/GUID-3CA03925-745C-46B0-A34D-BC5D34600117.html?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-hl7-with-fhir/online-help/8-4-0/search-for-resource-activity.html#parse-resource-activity)
  - `https://docs.tibco.com/pub/om-lr/5.0.1/doc/html/GUID-D7C72AF2-068D-4721-943E-AEC70A5E1555.html` → `https://stg-docs.tibco.com/pub/om-lr/5.0.1/doc/html/GUID-D7C72AF2-068D-4721-943E-AEC70A5E1555.html?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-order-management/online-help/5-0-1/tibco-order-management-long-running/pooled-database-source-configuration.html#postgresql-database-configuration)
- **/emp/ and /dyno/ addresses: wrong page** (version fallback), 3:
  - `https://docs.tibco.com/emp/rendezvous/8.8.0/doc/html/admin-guide/Logging.htm` → `https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-0/tibco-rendezvous.html` (expected https://stg-docs.tibco.com/us/en/tibco-rendezvous/online-help/8-8-0/administration-guide/routing-daemon-rvrd/general-information.html#logging)
  - `https://docs.tibco.com/emp/wf-rs/9.3.6/doc/html/ja-jp/adapter-admin/app_f_dym_pvt_exit586.htm` → `https://stg-docs.ibi.com/jp/ja/ibi-webfocus-reporting-server/online-help/9-3-6.html` (expected https://stg-docs.ibi.com/jp/ja/ibi-webfocus-reporting-server/online-help/9-3-6/adapter-admin/app_f_dym_pvt_exit586.html)
  - `https://docs.tibco.com/dyno/wf-rs/9.3.6/doc/html/ja-jp/adapter-admin/app_f_dym_pvt_exit586.htm` → `https://stg-docs.ibi.com/jp/ja/ibi-webfocus-reporting-server/online-help/9-3-6.html` (expected https://stg-docs.ibi.com/jp/ja/ibi-webfocus-reporting-server/online-help/9-3-6/adapter-admin/app_f_dym_pvt_exit586.html)
- **Old product names with _: not found** (site-wide rule (no match)), 3:
  - `https://docs.tibco.com/pub/fsp_transactioninsight/5.4.0/doc/html/doc-index/Documentation_Index.htm` → `https://stg-docs.tibco.com/pub/fsp_transactioninsight/5.4.0/doc/html/doc-index/Documentation_Index.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-foresight-transaction-insight/online-help/5-4-0/documentation-index.html#documentation-index-1)
  - `https://docs.tibco.com/pub/fsp_transactioninsight/5.4.0/doc/html/filters-for-fpp/TIBCO_Foresight_Archive_and_Retrieval_System_Filters.htm` → `https://stg-docs.tibco.com/pub/fsp_transactioninsight/5.4.0/doc/html/filters-for-fpp/TIBCO_Foresight_Archive_and_Retrieval_System_Filters.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-foresight-transaction-insight/online-help/5-4-0/filters-for-foresight-portal-applications/transaction-insight-filters/setting-up-transaction-filter-transaction-insight/checking-web-config.html#tibco-foresight-archive-and-retrieval-system-filters)
  - `https://docs.tibco.com/pub/fsp_archive/6.0.0/doc/html/admin-guide-ars/Root_Folders.htm` → `https://stg-docs.tibco.com/pub/fsp_archive/6.0.0/doc/html/admin-guide-ars/Root_Folders.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-foresight-archive-and-retrieval-system/online-help/6-0-0/administration-guide/introduction.html#root-folders)
- **Old pages with no redirect row: not found** (site-wide rule (no match)), 3:
  - `https://docs.tibco.com/pub/bwpluginsaphanadatabase/6.1.0/doc/html/_globalpages/contents.htm` → `https://stg-docs.tibco.com/pub/bwpluginsaphanadatabase/6.1.0/doc/html/_globalpages/contents.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-sap-hana-database/online-help/6-1-0.html)
  - `https://docs.tibco.com/pub/bwpluginpatterns/2.1.0/doc/bwpluginpatterns/html/_templates/Whats-New.htm` → `https://stg-docs.tibco.com/pub/bwpluginpatterns/2.1.0/doc/bwpluginpatterns/html/_templates/Whats-New.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-tibco-patterns/online-help/2-1-0.html)
  - `https://docs.tibco.com/pub/fsp_archive/5.5.0/doc/html/Resources/Global-project-release-notes.htm` → `https://stg-docs.tibco.com/pub/fsp_archive/5.5.0/doc/html/Resources/Global-project-release-notes.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-foresight-archive-and-retrieval-system/online-help/5-5-0.html)
- **Topics, doc/<sub>/html/: not found** (site-wide rule (no match)), 3:
  - `https://docs.tibco.com/pub/adadb/7.3.2/doc/adadb/html/config/Configuration_Recommendations.htm` → `https://stg-docs.tibco.com/pub/adadb/7.3.2/doc/adadb/html/config/Configuration_Recommendations.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-database/online-help/7-3-2/configuration-and-deployment/monitoring-tab.html#configuration-recommendations)
  - `https://docs.tibco.com/pub/adldap/6.1.2/doc/adldap/html/TIB_adldap_installation/legal_and_third_party_notices.htm` → `https://stg-docs.tibco.com/pub/adldap/6.1.2/doc/adldap/html/TIB_adldap_installation/legal_and_third_party_notices.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-ldap/online-help/6-1-2/TIB_adldap_installation/legal_and_third_party_notices.html)
  - `https://docs.tibco.com/pub/adswift/5.24.0/doc/adswift/html/users-guide/Input_Tab_4.htm` → `https://stg-docs.tibco.com/pub/adswift/5.24.0/doc/adswift/html/users-guide/Input_Tab_4.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-swift/online-help/5-24-0/user-guide/input-tab.html#input-tab-1)
- **UAT sheet samples: wrong page** (version fallback), 2:
  - `https://docs.tibco.com/pub/str/11.1.2/doc/html/welcome/using-the-help-system.html#using-the-help-system_searchscopes` → `https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/welcome/using-the-help-system.html)
  - `https://docs.tibco.com/pub/str/11.1.2/doc/html/rtcmd/epadmin-breakpoint.html` → `https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-2/rtcmd/epadmin-breakpoint.html)
- **Topic pages: wrong page** (site-wide rule), 2:
  - `https://docs.tibco.com/pub/wf-wf/9.3.5/doc/html/de-de/910-crlang/cr27_PageLayout215.htm` → `https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-5/opene-0.html` (expected https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-5/910-crlang/cr27_PageLayout215.html)
  - `https://docs.tibco.com/pub/ems/10.5.1/doc/html/c-and-cobol-reference/tibemsmsgtype.htm` → `https://stg-docs.tibco.com/us/en/tibco-enterprise-message-service/online-help/10-5-1/c-and-cobol-reference/messages/tibemsmsgenum.html#tibemsmsgtype` (expected https://stg-docs.tibco.com/us/en/tibco-enterprise-message-service/online-help/10-5-1/c-and-cobol-reference/messages/tibemsmsgtype.html#tibemsmsgtype)
- **Topic links with # (browser): not found** (site-wide rule (no match)), 2:
  - `https://docs.tibco.com/pub/adadb/7.3.1/doc/html/Default.htm#config/Using_Database_Deployment_and_Cleanup_Scripts.htm?TocPath=_____1` → `https://stg-docs.tibco.com/pub/adadb/7.3.1/doc/html/Default.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND#config/Using_Database_Deployment_and_Cleanup_Scripts.htm?TocPath=_____1` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-database/online-help/7-3-1/configuration-and-deployment/publishing-by-reference-object.html#using-database-deployment-and-cleanup-scripts)
  - `https://docs.tibco.com/pub/bwpluginpatterns/6.2.0/doc/html/Default.htm#installation/Creating_Docker_Image_for_EAR_File.htm?TocPath=_____1` → `https://stg-docs.tibco.com/pub/bwpluginpatterns/6.2.0/doc/html/Default.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND#installation/Creating_Docker_Image_for_EAR_File.htm?TocPath=_____1` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-tibco-patterns/online-help/6-2-0/installation/support-for-tibco-businessworks-container-edition/software-requirements.html#creating-docker-image-for-ear-file)
- **PDF and text files: not found** (site-wide rule (no match)), 2:
  - `https://docs.tibco.com/pub/fsp_opmon/5.4.0/TIB_fsp_opmon_5.4.0_readme.txt` → `https://stg-docs.tibco.com/pub/fsp_opmon/5.4.0/TIB_fsp_opmon_5.4.0_readme.txt?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/content/dam/tibco/us/en/tibco-foresight-operational-monitor/release-information/5-4-0/TIB_fsp_opmon_5.4.0_readme.txt)
  - `https://docs.tibco.com/pub/bcce-ebxml/1.3.0/TIB_bcce-ebxml_1.3.0_readme.txt` → `https://stg-docs.tibco.com/pub/bcce-ebxml/1.3.0/TIB_bcce-ebxml_1.3.0_readme.txt?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/content/dam/tibco/us/en/tibco-businessconnect-ce-ebxml-protocol/release-information/1-3-0/TIB_bcce-ebxml_1.3.0_readme.txt)
- **PDF and text files: wrong page** (product fallback), 2:
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/pdf/TIB_BW_5.16.1_error-codes.pdf` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks.html` (expected https://stg-docs.tibco.com/content/dam/tibco/us/en/tibco-activematrix-businessworks/user-guides/5-16-1/TIB_BW_5.16.1_error-codes.pdf)
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/pdf/TIB_BW_5.16.1_error-codes.pdf?id=4` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks.html` (expected https://stg-docs.tibco.com/content/dam/tibco/us/en/tibco-activematrix-businessworks/user-guides/5-16-1/TIB_BW_5.16.1_error-codes.pdf)
- **/emp/ and /dyno/ addresses: not redirected** (none), 2:
  - `https://docs.tibco.com/emp/wf-wf/9.3.3/doc/html/describing-data-lang/dif48.htm` → `https://stg-docs.ibi.com/emp/wf-wf/9.3.3/doc/html/describing-data-lang/dif48.htm` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-3/describing-data-with-ibi-webfocus-language/describing-an-individual-field/specifying-acceptable-values-for-a-dimension.html#specifying-acceptable-values-for-a-dimension)
  - `https://docs.tibco.com/dyno/wf-wf/9.3.3/doc/html/describing-data-lang/dif48.htm` → `https://stg-docs.ibi.com/dyno/wf-wf/9.3.3/doc/html/describing-data-lang/dif48.htm` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-3/describing-data-with-ibi-webfocus-language/describing-an-individual-field/specifying-acceptable-values-for-a-dimension.html#specifying-acceptable-values-for-a-dimension)
- **/emp/ and /dyno/ addresses: not found** (site-wide rule (no match)), 2:
  - `https://docs.tibco.com/emp/wf-wf/9.3.7/doc/html/es-es/Release-Notes-93x/Deprecated-Features.htm` → `https://stg-docs.ibi.com/emp/wf-wf/9.3.7/doc/html/es-es/Release-Notes-93x/Deprecated-Features.htm?resolutionError=YAML_301&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-7/Release-Notes-93x/Deprecated-Features.html)
  - `https://docs.tibco.com/dyno/wf-wf/9.3.7/doc/html/es-es/Release-Notes-93x/Deprecated-Features.htm` → `https://stg-docs.ibi.com/dyno/wf-wf/9.3.7/doc/html/es-es/Release-Notes-93x/Deprecated-Features.htm?resolutionError=YAML_301&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-7/Release-Notes-93x/Deprecated-Features.html)
- **ibi and translated help: not found** (site-wide rule (no match)), 2:
  - `https://docs.tibco.com/pub/wf-wf/9.3.8/doc/html/es-es/describing-data-lang/fds78.htm` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.8/doc/html/es-es/describing-data-lang/fds78.htm?resolutionError=YAML_301&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.ibi.com/es/es/ibi-webfocus-client/online-help/9-3-8/describing-data-lang/fds78.html)
  - `https://docs.tibco.com/pub/wf-wf/9.3.5/doc/html/fr-fr/embedded-bi-user/03_openapp14.htm` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.5/doc/html/fr-fr/embedded-bi-user/03_openapp14.htm?resolutionError=YAML_301&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.ibi.com/fr/fr/ibi-webfocus-client/online-help/9-3-5/embedded-bi-user/03_openapp14.html)
- **ibi and translated help: wrong page** (site-wide rule), 2:
  - `https://docs.tibco.com/pub/wf-wf/9.3.6/doc/html/de-de/using-functions/fexerr.htm` → `https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-6/onlinehelp.html` (expected https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-6/using-functions/fexerr.html)
  - `https://docs.tibco.com/pub/wf-wf/9.3.6/doc/html/de-de/dev-reporting-apps/h3_Nested_App_Dirs.htm` → `https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-6/onlinehelp.html` (expected https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-6/dev-reporting-apps/h3_Nested_App_Dirs.html)
- **Address variations: not redirected** (none), 2:
  - `https://docs.tibco.com/pub/wf-wf/9.3.0/DOC/HTML/en-us/install-goldenKeys/ins_intro21.htm` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.0/DOC/HTML/en-us/install-goldenKeys/ins_intro21.htm` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-0/installation-and-configuration-for-windows/introducing-ibi-webfocus-installation/about-ibi-webfocus.html#about-ibi-webfocus)
  - `https://docs.tibco.com/pub/wf-wf/9.3.0/doc/html/en-us/install-goldenKeys/ins_intro21.htm/` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.0/doc/html/en-us/install-goldenKeys/ins_intro21.htm/` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-client/online-help/9-3-0/installation-and-configuration-for-windows/introducing-ibi-webfocus-installation/about-ibi-webfocus.html#about-ibi-webfocus)
- **UAT sheet samples: not found** (site-wide rule (no match)), 1:
  - `https://docs.tibco.com/pub/wf-as/9.2.8/doc/pdf/IBI_wf-as_9.2.8_maintain_language.pdf?id=2` → `https://stg-docs.ibi.com/pub/wf-as/9.2.8/doc/pdf/IBI_wf-as_9.2.8_maintain_language.pdf?id=2&resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-app-studio.html)
- **Topic pages: not redirected** (none), 1:
  - `https://docs.tibco.com/pub/wf-rs/9.3.8/doc/html/en-us/dm-functions/sql_misc67.htm` → `https://stg-docs.ibi.com/pub/wf-rs/9.3.8/doc/html/en-us/dm-functions/sql_misc67.htm` (expected https://stg-docs.ibi.com/us/en/ibi-webfocus-reporting-server/online-help/9-3-8/ibi-webfocus/unfiled/if-testing-a-condition.html#if-testing-a-condition)
- **Topic pages: not found** (site-wide rule (no match)), 1:
  - `https://docs.tibco.com/pub/bwpluginauditsafe/6.4.2/doc/html/installation/installation-modes.htm` → `https://stg-docs.tibco.com/pub/bwpluginauditsafe/6.4.2/doc/html/installation/installation-modes.htm?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-tibco-auditsafe/online-help/6-4-2/installation/installation-requirements.html#installation-modes-and-procedures)
- **Topic pages: wrong page** (version fallback), 1:
  - `https://docs.tibco.com/pub/str/11.1.0/doc/html/hocon/hocon-ldm-ldmapiclientlistener.html` → `https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-0.html` (expected https://stg-docs.tibco.com/us/en/tibco-streaming/online-help/11-1-0/hocon/hocon-ldm-ldmapiclientlistener.html)
- **Topic links with # (browser): wrong page** (site-wide rule), 1:
  - `https://docs.tibco.com/pub/wf-rs/9.3.8/doc/html/Default.htm#ja-jp/dm-functions/sql_analytic_stds.htm?TocPath=_____1` → `https://stg-docs.ibi.com/us/en/ibi-webfocus-reporting-server/online-help/9-3-8/ibi-webfocus-release-notes.html` (expected https://stg-docs.ibi.com/jp/ja/ibi-webfocus-reporting-server/online-help/9-3-8/dm-functions/sql_analytic_stds.html)
- **Each help format: wrong page** (product fallback), 1:
  - `https://docs.tibco.com/pub/runtime_agent/5.12.4/doc/html/trahelp/tib_TRA_cluster/cluster.3.02.htm` → `https://stg-docs.tibco.com/us/en/tibco-runtime-agent.html` (expected https://stg-docs.tibco.com/us/en/tibco-runtime-agent/online-help/5-12-4/tib_TRA_cluster/cluster.3.02.html)
- **Old product names with _: wrong page** (version fallback), 1:
  - `https://docs.tibco.com/pub/activematrix_businessworks/5.15.0/doc/html/tib_bw_palette_reference/palref.4.070.htm` → `https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-0/index.html` (expected https://stg-docs.tibco.com/us/en/tibco-activematrix-businessworks/online-help/5-15-0/tib_bw_palette_reference/palref.4.070.html)
- **API reference: not found** (site-wide rule (no match)), 1:
  - `https://docs.tibco.com/pub/bcce-ebxml/1.3.0/doc/api/index.html` → `https://stg-docs.tibco.com/pub/bcce-ebxml/1.3.0/doc/api/index.html?resolutionError=YAML_301&resolutionReason=FILE_NOT_FOUND` (expected any_page)
- **ibi and translated help: not redirected** (none), 1:
  - `https://docs.tibco.com/pub/wf-wf/9.3.5/doc/html/de-de/dev-reporting-apps/HCLASS.htm` → `https://stg-docs.ibi.com/pub/wf-wf/9.3.5/doc/html/de-de/dev-reporting-apps/HCLASS.htm` (expected https://stg-docs.ibi.com/de/de/ibi-webfocus-client/online-help/9-3-5/dev-reporting-apps/HCLASS.html)
- **Versions not on the new site: not found** (site-wide rule (no match)), 1:
  - `https://docs.tibco.com/pub/bwplugindynamicscrm/6.7.0/doc/html/Default.htm` → `https://stg-docs.tibco.com/pub/bwplugindynamicscrm/6.7.0/doc/html/Default.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected https://stg-docs.tibco.com/us/en/tibco-bw-plugin-microsoft-dynamics-crm.html)
- **Product that never existed: wrong page** (site-wide rule (no match)), 1:
  - `https://docs.tibco.com/pub/no-such-product-x/1.0.0/doc/html/Default.htm` → `https://stg-docs.tibco.com/pub/no-such-product-x/1.0.0/doc/html/Default.htm?resolutionError=PRODUCT_VERSION&resolutionReason=MAPPING_NOT_FOUND` (expected not_found)
- **Page under the wrong version: wrong page** (site-wide rule), 1:
  - `https://docs.tibco.com/pub/wf-as/9.3.0/doc/html/_templates/Home.htm` → `https://stg-docs.ibi.com/us/en/ibi-webfocus-app-studio/online-help/9-3-0/ibi-webfocus-app-studio.html` (expected https://stg-docs.ibi.com/jp/ja/ibi-webfocus-app-studio/online-help/9-3-0.html)
- **Address on the wrong site: wrong page** (site-wide rule), 1:
  - `https://docs.tibco.com/pub/wf-rs/9.3.0/doc/html/Default.htm` → `https://stg-docs.ibi.com/us/en/ibi-webfocus-reporting-server/online-help/9-3-0/ibi-webfocus-reporting-server.html` (expected right_site)
- **Topics, doc/<sub>/html/: wrong page** (version fallback), 1:
  - `https://docs.tibco.com/pub/bctcm/6.2.0/doc/bctcm/html/web-client/Providing_Self_Registration_Information.htm` → `https://stg-docs.tibco.com/us/en/tibco-businessconnect-trading-community-management/online-help/6-2-0/tibco-businessconnect-trading-community-management.html` (expected https://stg-docs.tibco.com/us/en/tibco-businessconnect-trading-community-management/online-help/6-2-0/client/web-client-user-guide/introduction.html#providing-self-registration-information)
