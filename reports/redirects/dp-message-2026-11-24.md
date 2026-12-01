Hi team, we retested old-site addresses on staging today: 295 addresses, the same set as 20 Nov plus a few new ones. Four things that worked on 20 Nov no longer work. The UAT rows are in the attached sheet (24 rows).

1. BusinessWorks 5.16.1 and Runtime Agent 5.12.4: every old address, including PDFs, now goes to the product page instead of the page. On 20 Nov these went to the right pages.
   Example: https://docs.tibco.com/pub/activematrix_businessworks/5.16.1/doc/html/Default.htm now goes to /us/en/tibco-activematrix-businessworks.html
2. BusinessConnect CE ebXML 1.3.0 readme: staging now reports the redirect file missing (resolutionError=YAML_301, FILE_NOT_FOUND).
3. Foresight Transaction Insight 5.4.0, Archive and Retrieval 6.0.0 and 5.5.0, and Operational Monitor 5.4.0: staging reports no mapping for the version (PRODUCT_VERSION, MAPPING_NOT_FOUND). This may be the Foresight rebuild still pending on your side.
4. BW plug-ins for SFTP 6.2.0 and AI 6.0.1, help buttons: Default.htm#cshid=<id> now goes to the version home, not the section, and the Go URL form (/go/bwsp/6.2.0/doc/html#cshid=<id>) is not found (GO_URLS, MAPPING_NOT_FOUND).

Two questions:
- From today, an address with no match stays on the old address with ?resolutionError=…&resolutionReason=… instead of the /bin/tibco-legacy-url page. Is this the final behaviour? Should the visitor see a "page not found" message, or be sent to the product or version home?
- WebFOCUS help buttons on stg-docs.ibi.com work but are very slow. The old form (/pub/wf-wf/9.3.1/doc/html/Default.htm#cshid=…) took more than 60 seconds to reach the page. Is this a known staging issue?

Better since 20 Nov, thank you: unknown help-button IDs now open the version home, made-up versions now open the product page, and more Go URLs work.
