Hi team, here's *list v4 of documentation repos for production* (Fri 4 Dec). *All 30 guide repos are now ready*, under the same rule as v3: a repo is ready when it has no major *content* issue. Issues that are AEM's to fix (configuration or code) don't hold a repo back. All 725 versions were checked on staging after their last rebuild (checked 30 Nov and 1 Dec). Open AEM-side issues each have their own UAT row.

*Ready now: guides (30)*
ibi (6)
• `en-us-ibi-legacy-userdocs`
• `en-us-ibi-container-editions-userdocs`
• `en-us-ibi-di-ism-userdocs` (AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-webfocus-userdocs` (AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-wf-reporting-server-userdocs` (AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-focus-userdocs` (AEM side: pictures not in the picture library, placeholder shown)
TIBCO (24)
• `en-us-tib-activespaces-userdocs`, `en-us-tib-adapters-userdocs`, `en-us-tib-bpm-userdocs`, `en-us-tib-businessconnect-userdocs`, `en-us-tib-businessevents-userdocs`, `en-us-tib-businessworks-userdocs`, `en-us-tib-bw-plugin-userdocs`, `en-us-tib-cloud-userdocs`, `en-us-tib-data-management-userdocs`, `en-us-tib-ems-userdocs`
• `en-us-tib-flogo-userdocs` _new since v3_ (last findings checked on staging, no page change needed)
• `en-us-tib-foresight-userdocs` _new since v3_ (same)
• `en-us-tib-ftl-userdocs`, `en-us-tib-fulfillment-userdocs`
• `en-us-tib-general-userdocs` _new since v3_ (same)
• `en-us-tib-hawk-userdocs`, `en-us-tib-iprocess-userdocs`, `en-us-tib-mainframe-userdocs`, `en-us-tib-messaging-userdocs`, `en-us-tib-mft-userdocs`, `en-us-tib-platform-userdocs`, `en-us-tib-scribe-userdocs`, `en-us-tib-streaming-userdocs`, `en-us-tib-tra-userdocs`
(AEM side, as in v3: some pictures not served in ActiveSpaces, Adapters, BusinessConnect, MFT and Streaming; Container Edition copy of the legal page not served in BusinessWorks; EBX 1.1.0 shows its start page but none of its pages in Fulfillment.)

*Ready now: resources (15, unchanged since v2)*
`en-us-tib-adapters-userdocs-resources`, `en-us-tib-bpm-userdocs-resources`, `en-us-tib-businessevents-userdocs-resources`, `en-us-tib-businessworks-userdocs-resources`, `en-us-tib-data-management-userdocs-resources`, `en-us-tib-ems-userdocs-resources`, `en-us-tib-foresight-userdocs-resources`, `en-us-tib-ftl-userdocs-resources`, `en-us-tib-fulfillment-userdocs-resources`, `en-us-tib-general-userdocs-resources`, `en-us-tib-hawk-userdocs-resources`, `en-us-tib-iprocess-userdocs-resources`, `en-us-tib-messaging-userdocs-resources`, `en-us-tib-mft-userdocs-resources`, `en-us-tib-tra-userdocs-resources`

*Not ready yet*
None.

*Translated help (French, German, Spanish, Japanese)*
Goes live 14 Dec as it is. In `loc-ibi-webfocus-userdocs` and `loc-ibi-wf-reporting-server-userdocs`, the translated pages of WebFOCUS Client (9.3.5 to 9.3.8, all four languages; 9.3.0 Japanese), App Studio Japanese (9.3.5 to 9.3.8) and Reporting Server Japanese (9.3.0 to 9.3.8) are now in the same layout as English. All those PRs are merged to `wip`. The old translated page addresses to take down are listed per language and version, sent separately.

*Follow-up fix, sent as an incremental update (does not change the lists above)*
Same as v3: 20 pages had a heading moved out of a list item (27 Nov); they reach production with the next incremental update.
