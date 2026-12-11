#!/usr/bin/env bash
# Resolve every paper cited in docs/sources.md section 6 and docs/method.md, and check its title.
# arXiv ids go through the arXiv API, DOIs through Crossref. Needs network, curl, python3.
# Prints PASS or FAIL per paper and exits non-zero if any fails.
set -u
fail=0

# arXiv throttles one call per id, so all ids go in one request.
ARXIV_IDS="2406.12045 2411.00640 2305.14627 2402.01030 2412.10064 2305.09645"
ARXIV_XML=$(curl -sS --max-time 45 --retry 1 --retry-all-errors \
  "https://export.arxiv.org/api/query?max_results=20&id_list=$(echo $ARXIV_IDS | tr ' ' ',')")

arxiv() {  # id, expected title prefix
  got=$(printf '%s' "$ARXIV_XML" | python3 -I -c '
import sys, re, xml.etree.ElementTree as ET
A="{http://www.w3.org/2005/Atom}"
want = sys.argv[1]
try:
    root = ET.fromstring(sys.stdin.read())
except ET.ParseError:
    root = None
for e in (root.findall(A+"entry") if root is not None else []):
    if re.sub(r"v\d+$", "", e.findtext(A+"id").rsplit("/", 1)[-1]) == want:
        print(" ".join(e.findtext(A+"title").split()))
' "$1")
  src="arXiv API"
  if [[ -z "$got" ]]; then
    # Fallback when the arXiv API is down or throttling: DataCite holds the arXiv DOI 10.48550/arXiv.ID.
    got=$(curl -sS --max-time 40 --retry 2 --retry-all-errors "https://api.datacite.org/dois/10.48550/arxiv.$1" | python3 -I -c '
import sys, json
try:
    a = json.load(sys.stdin)["data"]["attributes"]
    print(" ".join(a["titles"][0]["title"].split()) if a.get("publisher") == "arXiv" else "")
except Exception:
    print("")')
    src="DataCite"
  fi
  if [[ -n "$got" && "$got" == "$2"* ]]; then echo "PASS arXiv:$1 ($src) | $got"; else echo "FAIL arXiv:$1 | got: $got"; fail=1; fi
}

doi() {  # doi, expected title prefix
  got=$(curl -sS --max-time 40 --retry 3 --retry-all-errors "https://api.crossref.org/works/$1" | python3 -I -c '
import sys, json
m = json.load(sys.stdin)["message"]
print(m["title"][0], "|", m.get("container-title", [""])[0], m.get("volume"), m.get("issue"), m.get("page"))')
  if [[ "$got" == "$2"* ]]; then echo "PASS doi:$1 | $got"; else echo "FAIL doi:$1 | got: $got"; fail=1; fi
}

arxiv 2406.12045 '$τ$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains'
arxiv 2411.00640 'Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations'
arxiv 2305.14627 'Enabling Large Language Models to Generate Text with Citations'
arxiv 2402.01030 'Executable Code Actions Elicit Better LLM Agents'
arxiv 2412.10064 'Text2Cypher: Bridging Natural Language and Graph Databases'
arxiv 2305.09645 'StructGPT: A General Framework for Large Language Model to Reason over Structured Data'
doi 10.1007/BF02295996 'Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages'
doi 10.1177/10600280211069540 'Countries Manufacturing Pharmaceuticals for the US Market: A 10-Year Analysis of Public Data'
doi 10.1377/hlthaff.2022.01120 'Competition And Vulnerabilities In The Global Supply Chain For US Generic Active Pharmaceutical Ingredients'
doi 10.2307/2531961 'Sample Size for Testing Differences in Proportions for the Paired-Sample Design'
doi 10.1080/01621459.1927.10502953 'Probable Inference, the Law of Succession, and Statistical Inference'

if [[ $fail -eq 0 ]]; then echo "RESULT: all papers resolve"; else echo "RESULT: some papers FAILED"; fi
exit $fail
