Hi team, here's *list v2 of documentation repos ready to move to production* (Mon 23 Nov, 11:00). Each repo below has all our fixes on wip, has been rebuilt on staging, and has been checked on staging after that rebuild, with every finding understood.

*Ready now: guides (12)*
ibi
• `en-us-ibi-legacy-userdocs` (unchanged since v1)
• `en-us-ibi-container-editions-userdocs` _new_
TIBCO, all _new_
• `en-us-tib-activespaces-userdocs`
• `en-us-tib-adapters-userdocs`
• `en-us-tib-businessconnect-userdocs`
• `en-us-tib-cloud-userdocs`
• `en-us-tib-ftl-userdocs`
• `en-us-tib-hawk-userdocs`
• `en-us-tib-mainframe-userdocs`
• `en-us-tib-messaging-userdocs`
• `en-us-tib-platform-userdocs`
• `en-us-tib-scribe-userdocs`

*Ready now: resources (15)*
`en-us-tib-adapters-userdocs-resources`, `en-us-tib-bpm-userdocs-resources`, `en-us-tib-businessevents-userdocs-resources`, `en-us-tib-businessworks-userdocs-resources`, `en-us-tib-data-management-userdocs-resources`, `en-us-tib-ems-userdocs-resources`, `en-us-tib-foresight-userdocs-resources`, `en-us-tib-ftl-userdocs-resources`, `en-us-tib-fulfillment-userdocs-resources`, `en-us-tib-general-userdocs-resources`, `en-us-tib-hawk-userdocs-resources`, `en-us-tib-iprocess-userdocs-resources`, `en-us-tib-messaging-userdocs-resources`, `en-us-tib-mft-userdocs-resources`, `en-us-tib-tra-userdocs-resources`

*Expected next (re-check running today)*
`en-us-ibi-di-ism-userdocs`, `en-us-ibi-focus-userdocs`, `en-us-tib-businessevents-userdocs`, `en-us-tib-foresight-userdocs`, `en-us-tib-mft-userdocs`, then Reporting Server, General, TRA, BPM, BusinessWorks, Data Management, Flogo, Fulfillment and iProcess as their checks finish.

*Still in progress*
• Streaming: last 2 merge steps today
• WebFOCUS: 8 merge steps after that, then checks (will run past today)
• BW plug-ins: merged, checks to run (190 versions)

*Requests, please*
1. *EMS* (`en-us-tib-ems-userdocs`, PR #4, merged 22 Nov 01:28): staging still shows the 21 Nov pages. Could you re-trigger this build?
2. *Resources not built on staging:* `en-us-tib-activespaces-userdocs-resources` (21 Nov 20:57), `en-us-tib-businessconnect-userdocs-resources` and `en-us-tib-bw-plugin-userdocs-resources` (both 22 Nov). Do resources repos need a separate trigger?
3. *Streaming API references* for 11.1.4 are about 51 MB. Do API-reference folders count against the 15 MB limit per change? If so, we'll send them in smaller parts.

Thanks!
