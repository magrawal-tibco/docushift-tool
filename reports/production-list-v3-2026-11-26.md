Hi team, here's *list v3 of documentation repos for production* (Thu 26 Nov), using the new rule: a repo is ready when it has no major *content* issue. Issues that are AEM's to fix (configuration or code) don't hold a repo back. Each repo was checked on staging after its last rebuild. Notes in brackets are open issues that do not hold the repo back (AEM side), or single pages still being looked at; each has its own UAT row.

*Ready now: guides (19)*
ibi
• `en-us-ibi-legacy-userdocs`
• `en-us-ibi-container-editions-userdocs`
• `en-us-ibi-focus-userdocs` _new_ (AEM side: pictures not in the picture library, placeholder shown; 1 page empty in 5 versions, cause being looked at)
TIBCO
• `en-us-tib-activespaces-userdocs` (AEM side: some pictures not served)
• `en-us-tib-adapters-userdocs` (AEM side: some pictures not served)
• `en-us-tib-businessconnect-userdocs` (AEM side: pictures not served)
• `en-us-tib-businessevents-userdocs` _new_
• `en-us-tib-cloud-userdocs`
• `en-us-tib-data-management-userdocs` _new_
• `en-us-tib-ems-userdocs` _new_
• `en-us-tib-ftl-userdocs`
• `en-us-tib-hawk-userdocs`
• `en-us-tib-iprocess-userdocs` _new_
• `en-us-tib-mainframe-userdocs`
• `en-us-tib-messaging-userdocs` (1 page empty: Rendezvous .NET 'Listener', cause being looked at)
• `en-us-tib-mft-userdocs` _new_ (AEM side: pictures not served)
• `en-us-tib-scribe-userdocs`
• `en-us-tib-streaming-userdocs` _new_ (AEM side: pictures not served)
• `en-us-tib-tra-userdocs` _new_ (1 page empty: 5.12.4 'Compatibility', cause being looked at)

*Ready now: resources (15, unchanged since v2)*
`en-us-tib-adapters-userdocs-resources`, `en-us-tib-bpm-userdocs-resources`, `en-us-tib-businessevents-userdocs-resources`, `en-us-tib-businessworks-userdocs-resources`, `en-us-tib-data-management-userdocs-resources`, `en-us-tib-ems-userdocs-resources`, `en-us-tib-foresight-userdocs-resources`, `en-us-tib-ftl-userdocs-resources`, `en-us-tib-fulfillment-userdocs-resources`, `en-us-tib-general-userdocs-resources`, `en-us-tib-hawk-userdocs-resources`, `en-us-tib-iprocess-userdocs-resources`, `en-us-tib-messaging-userdocs-resources`, `en-us-tib-mft-userdocs-resources`, `en-us-tib-tra-userdocs-resources`

*Not ready yet: content fixes first* (text our converter dropped, mostly inside lists; we fix it, re-check and add these to a later list)
• `en-us-tib-platform-userdocs`: 3 places where text inside a list was dropped in conversion
• `en-us-tib-fulfillment-userdocs`: 2 places
• `en-us-tib-general-userdocs`: 5 places (dropped list text; Activation Service doubled headings)
• `en-us-tib-flogo-userdocs`: 6 places of dropped list text
• `en-us-tib-businessworks-userdocs`: 9 places of dropped list text
• `en-us-tib-bpm-userdocs`: 16 places (dropped list text; table descriptions)
• `en-us-tib-foresight-userdocs`: 21 places (dropped list text; doubled headings)
• `en-us-tib-bw-plugin-userdocs`: 4 places; 66 versions not checked on staging yet

*Not ready yet: other*
• `en-us-ibi-di-ism-userdocs`, `en-us-ibi-wf-reporting-server-userdocs`: their only open findings were pictures, which now load (samples 26 Nov). Re-check, then ready. Reporting Server also has 1 page to look at.
• `en-us-ibi-webfocus-userdocs`: staging check in progress (English only): 1 of 51 versions done (Client 9.3.6, nothing unexplained), Client 9.3.5 running; about 4-6 h per version. Pictures not served (AEM side).
