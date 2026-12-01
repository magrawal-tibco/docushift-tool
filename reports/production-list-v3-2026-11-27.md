Hi team, here's *list v3 of documentation repos for production* (Fri 27 Nov), using the new rule: a repo is ready when it has no major *content* issue. Issues that are AEM's to fix (configuration or code) don't hold a repo back. Each repo was checked on staging after its last rebuild. Notes in brackets are open issues that do not hold the repo back (AEM side), or single pages still being looked at; each has its own UAT row.

*Ready now: guides (27)*
ibi
• `en-us-ibi-legacy-userdocs`
• `en-us-ibi-container-editions-userdocs`
• `en-us-ibi-di-ism-userdocs` _new_ (AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-webfocus-userdocs` _new_ (staging check finished 27 Nov, English: all 92 versions, every finding understood; AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-wf-reporting-server-userdocs` _new_ (AEM side: some pictures not in the picture library, placeholder shown)
• `en-us-ibi-focus-userdocs` _new_ (AEM side: pictures not in the picture library, placeholder shown; 1 page empty in 5 versions, cause being looked at)
TIBCO
• `en-us-tib-activespaces-userdocs` (AEM side: some pictures not served)
• `en-us-tib-adapters-userdocs` (AEM side: some pictures not served)
• `en-us-tib-bpm-userdocs` _new_ (dropped text put back 26 Nov, re-checked 27 Nov)
• `en-us-tib-businessconnect-userdocs` (AEM side: pictures not served)
• `en-us-tib-businessevents-userdocs` _new_
• `en-us-tib-businessworks-userdocs` _new_ (dropped text put back 26 Nov, re-checked 27 Nov; AEM side: Container Edition copy of the legal page not served)
• `en-us-tib-bw-plugin-userdocs` _new_ (dropped text put back 26 Nov, all versions with online help checked 27 Nov)
• `en-us-tib-cloud-userdocs`
• `en-us-tib-data-management-userdocs` _new_
• `en-us-tib-ems-userdocs` _new_
• `en-us-tib-ftl-userdocs`
• `en-us-tib-fulfillment-userdocs` _new_ (EBX 1.0.0 now served under its shorter folder name; AEM side: EBX 1.1.0 shows its start page but none of its pages, reported 27 Nov)
• `en-us-tib-hawk-userdocs`
• `en-us-tib-iprocess-userdocs` _new_
• `en-us-tib-mainframe-userdocs`
• `en-us-tib-messaging-userdocs` (1 page empty: Rendezvous .NET 'Listener', cause being looked at)
• `en-us-tib-mft-userdocs` _new_ (AEM side: pictures not served)
• `en-us-tib-platform-userdocs` _new_ (dropped text put back 26 Nov, re-checked 27 Nov)
• `en-us-tib-scribe-userdocs`
• `en-us-tib-streaming-userdocs` _new_ (AEM side: pictures not served)
• `en-us-tib-tra-userdocs` _new_ (1 page empty: 5.12.4 'Compatibility', cause being looked at)

*Ready now: resources (15, unchanged since v2)*
`en-us-tib-adapters-userdocs-resources`, `en-us-tib-bpm-userdocs-resources`, `en-us-tib-businessevents-userdocs-resources`, `en-us-tib-businessworks-userdocs-resources`, `en-us-tib-data-management-userdocs-resources`, `en-us-tib-ems-userdocs-resources`, `en-us-tib-foresight-userdocs-resources`, `en-us-tib-ftl-userdocs-resources`, `en-us-tib-fulfillment-userdocs-resources`, `en-us-tib-general-userdocs-resources`, `en-us-tib-hawk-userdocs-resources`, `en-us-tib-iprocess-userdocs-resources`, `en-us-tib-messaging-userdocs-resources`, `en-us-tib-mft-userdocs-resources`, `en-us-tib-tra-userdocs-resources`

*Not ready yet: content fixes first* (we fix, re-check and add these to a later list)
• `en-us-tib-flogo-userdocs`: Oracle Database Query page (2.26.7) loses most of its text after a code block inside a list; one code line dropped on the same page in 2.26.6 and 3.0.0
• `en-us-tib-foresight-userdocs`: HIPAA Validator Desktop 9.2.0: one picture put back (waits for its re-check) and 2 headings doubled in the menu
• `en-us-tib-general-userdocs`: Patterns 6.1.2 and 6.2.0: 4 headings doubled in the menu

*Follow-up fix, sent as an incremental update (does not change the lists above)*
A heading placed inside a list item makes AEM drop the rest of that page (confirmed on Activation Service 27 Nov). Those sections were moved out of their lists on 20 pages on 27 Nov (Foresight 5, BW plug-ins 6, BusinessConnect 3, BusinessEvents 2, DI/ISM 2, General 1, Container Editions 1); text unchanged. They reach production with the next incremental update.
