"""Phase 96: move sections whose heading sits inside a list item out of the list (AEM drops
such a heading and the rest of the page; confirmed on Activation Service 1.1.0, 27 Nov).

    python scratch/heading_out_of_list.py [--write]

For each target heading line: the heading and every following line indented at least as deep
(blank lines included) are dedented by the heading's indent, up to the first non-blank line
indented less. Targets are explicit (from reports/heading-in-list-2026-11-26.csv, minus the
census's false hits: '#' lines inside code blocks or <pre>). Without --write, prints a check.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
T, I = "C:/github/tibco-docs-aem/", "C:/github/ibi-docs-aem/"
TARGETS = {
    T + "en-us-tib-businessconnect-userdocs/en-us/tibco-businessconnect-services-plug-in/online-help/6-4-0/user-guide/tutorial/tutorial-steps/importing-the-tutorial.md": [252, 459],
    T + "en-us-tib-businessconnect-userdocs/en-us/tibco-businessconnect-soap-protocol/online-help/7-2-0/user-guide/configuring-business-agreements.md": [289],
    T + "en-us-tib-businessconnect-userdocs/en-us/tibco-businessconnect-trading-community-management/online-help/6-2-0/user-guide/setting-up-the-tcm-web-server.md": [77],
    T + "en-us-tib-businessevents-userdocs/en-us/tibco-businessevents-enterprise-edition/online-help/6-3-2/developers-guide/tibco-businessevents-studio-tools-utility/studio-tools-commands-reference.md": [196],
    T + "en-us-tib-businessevents-userdocs/en-us/tibco-businessevents-enterprise-edition/online-help/6-4-0/developers-guide/tibco-businessevents-studio-tools-utility/studio-tools-commands-reference.md": [198],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-change-data-capture/online-help/6-1-0/installation/configuring-databases.md": [272],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-hl7-with-fhir/online-help/8-6-0/user-guide/fhir-palette-overview/fhir-palette-example-processes/setting-up-and-running-the-fhir-examples.md": [400],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-hl7-with-fhir/online-help/8-6-0/user-guide/fhir-palette-overview/fhir-palette/fhir-rest-services/before-you-begin.md": [66],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-peoplesoft/online-help/7-4-0/user-guide/migration/migrating-adapter-projects-created-activematrix/migrating-projects-from-adapter-to-plug-in.md": [134],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-sap-solutions/online-help/8-7-0/user-guide/post-migration.md": [329],
    T + "en-us-tib-bw-plugin-userdocs/en-us/tibco-bw-plugin-sap-solutions/online-help/8-8-0/user-guide/post-migration.md": [329],
    T + "en-us-tib-foresight-userdocs/en-us/tibco-foresight-instream/online-help/9-3-0/tibco-foresight-instream/preface.md": [196, 318],
    T + "en-us-tib-foresight-userdocs/en-us/tibco-foresight-instream/online-help/9-4-0/tibco-foresight-instream/installation/preface.md": [214, 355],
    T + "en-us-tib-foresight-userdocs/en-us/tibco-foresight-rest-api/online-help/1-1-0/user-guide/processing-and-output-resources.md": [685],
    T + "en-us-tib-foresight-userdocs/en-us/tibco-foresight-rest-api/online-help/1-2-0/user-guide/processing-and-output-resources.md": [728],
    T + "en-us-tib-foresight-userdocs/en-us/tibco-foresight-transaction-insight/online-help/5-5-0/tibco-foresight-transaction-insight/container-deployment/deploying-docker-images-in-a-kubernetes-cluster.md": [39, 566],
    T + "en-us-tib-general-userdocs/en-us/tibco-patterns/online-help/6-1-2/utilities/patterns-data-transfer-tool-overview.md": [55],
    I + "en-us-ibi-container-editions-userdocs/en-us/ibi-webfocus-container-edition/online-help/9-3-8/deployment-on-oracle-kubernetes-engine-oke/build-load-images-push-oci-container-registry.md": [42, 73, 106, 166],
    I + "en-us-ibi-di-ism-userdocs/en-us/ibi-iway-service-manager/online-help/9-2-0/iway-integration-tools-user-guide/understanding-key-concepts/channel-builder.md": [124],
    I + "en-us-ibi-di-ism-userdocs/en-us/ibi-iway-service-manager/online-help/9-3-0/iway-integration-tools-user-guide/understanding-key-concepts/channel-builder.md": [124],
}
HEAD = re.compile(r"^( {2,})#{1,6} \S")


def indent(s: str) -> int:
    return len(s) - len(s.lstrip(" "))


def fix(lines: list[str], targets: list[int]) -> tuple[list[str], list[str]]:
    out, notes, done_to = list(lines), [], -1
    for t in targets:
        n = t - 1
        if n <= done_to:
            notes.append(f"L{t}: already moved with an earlier section")
            continue
        m = HEAD.match(lines[n])
        if not m:
            raise SystemExit(f"L{t} is not an indented heading: {lines[n]!r}")
        ind = len(m.group(1))
        e = n + 1
        while e < len(lines) and (not lines[e].strip() or indent(lines[e]) >= ind):
            e += 1
        while e - 1 > n and not lines[e - 1].strip():
            e -= 1  # trailing blank lines stay where they are
        for k in range(n, e):
            if lines[k].strip():
                out[k] = lines[k][ind:]
        done_to = e - 1
        nxt = lines[e].strip()[:50] if e < len(lines) else "end of page"
        notes.append(f"L{t}-L{e}: {lines[n].strip()[:60]} (dedent {ind}); then: {nxt}")
    return out, notes


def main() -> None:
    write = "--write" in sys.argv
    for path, targets in TARGETS.items():
        p = Path(path)
        raw = p.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.split(nl)
        new, notes = fix(lines, targets)
        print(f"== {p.relative_to(p.parents[len(p.parts) - 4])}" if False else f"== {path.split('/en-us/', 1)[1]}")
        for s in notes:
            print("   " + s)
        left = [i + 1 for i, s in enumerate(new) if HEAD.match(s)]
        if left:
            print(f"   indented '#' lines left (code/pre expected): {left}")
        if write:
            p.write_bytes(nl.join(new).encode("utf-8"))


if __name__ == "__main__":
    main()
