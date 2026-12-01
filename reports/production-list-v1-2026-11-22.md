Hi team,

Here is the first list of documentation repositories ready to move from staging to production. We will send an updated list as more repositories are confirmed. Each one states what has changed since the previous list.

**Ready now**

| Business unit | Repository | Versions |
|---|---|---|
| ibi | en-us-ibi-legacy-userdocs | 14 |

**Expected later today (22 Nov)**

All our fixes for these repositories are on `wip`, and every finding from our last check is understood. We are now checking them once more on staging after this weekend's rebuild, and will confirm each one when its check is complete.

| Business unit | Repository | Versions | Note |
|---|---|---|---|
| TIBCO | en-us-tib-ftl-userdocs | 12 | |
| TIBCO | en-us-tib-messaging-userdocs | 9 | |
| TIBCO | en-us-tib-hawk-userdocs | 7 | |
| TIBCO | en-us-tib-mft-userdocs | 14 | |
| TIBCO | en-us-tib-mainframe-userdocs | 10 | |
| TIBCO | en-us-tib-cloud-userdocs | 3 | |
| TIBCO | en-us-tib-scribe-userdocs | 1 | |
| TIBCO | en-us-tib-foresight-userdocs | 39 | One more small fix still to merge |
| TIBCO | en-us-tib-adapters-userdocs | 24 | One more small fix still to merge |

**Not yet ready**

All other TIBCO and ibi repositories still have fixes to merge, or are being checked on staging. We will add them to the next lists as each one is confirmed.

**Two requests**

1. **EMS** (`en-us-tib-ems-userdocs`, PR #4, merged 22 Nov 01:28): staging still shows the 21 Nov pages. Please could you re-trigger this build?
2. **ActiveSpaces API references** (`en-us-tib-activespaces-userdocs-resources`, PR #1, merged 21 Nov 20:57): versions 5.1.2 and 5.2.1 are not on staging yet. Version 5.1.1 is served at the same kind of address.

Also, the Streaming API references for 11.1.4 are about 51 MB. Do API-reference folders count against the 15 MB limit per change? If they do, we will send them in smaller parts.

Thanks!
