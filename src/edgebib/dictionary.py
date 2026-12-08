"""Controlled dictionary used to tag titles and abstracts.

Semantic Scholar has no author keywords, so (as in Assignment 3) every record
is tagged with a controlled set of 71 terms in five facets. The tags fill the
'Index Keywords' field of the Scopus-layout export and drive the co-word,
thematic and factorial analyses. Patterns are case-insensitive regular
expressions; a tag is assigned when any of its patterns matches the title or
abstract.
"""

from __future__ import annotations

import re

FACETS: dict[str, dict[str, str]] = {
    "method": {
        "deep learning": r"\bdeep[- ](learning|neural)|\bDNNs?\b",
        "federated learning": r"\bfederated\b",
        "cnn": r"\bCNNs?\b|convolutional",
        "rnn/lstm/gru": r"\bRNNs?\b|recurrent neural|\bLSTMs?\b|\bBi-?LSTM|\bGRUs?\b",
        "autoencoder": r"auto-?encoder",
        "gan": r"\bGANs?\b|generative adversarial",
        "graph neural network": r"graph neural|\bGNNs?\b|graph convolutional|\bGCNs?\b",
        "transformer/attention": r"transformer|attention mechanism|self-attention|\bBERT\b|large language model|\bLLMs?\b",
        "reinforcement learning": r"reinforcement learning|\bDQN\b|q-learning",
        "transfer learning": r"transfer learning",
        "ensemble learning": r"\bensemble",
        "decision tree/boosting": r"decision tree|xgboost|lightgbm|catboost|adaboost|gradient boost|\bboosting\b",
        "random forest": r"random forest",
        "svm": r"\bSVMs?\b|support vector",
        "k-nn": r"\bk-?NN\b|nearest neighbou?r",
        "naive bayes": r"na[iï]ve bayes",
        "extreme learning machine": r"extreme learning machine|\bELMs?\b",
        "clustering": r"\bclustering\b|k-means",
        "feature selection": r"feature (selection|reduction)|dimensionality reduction|\bPCA\b|principal component",
        "metaheuristics": r"metaheuristic|genetic algorithm|particle swarm|grey wolf|whale optimi|swarm (intelligence|optimi)|bio-inspired|ant colony|firefly",
        "fuzzy logic": r"\bfuzzy",
        "game theory": r"game[- ]theor|stackelberg",
        "explainable ai": r"explainab|\bXAI\b|interpretab|\bSHAP\b",
        "rule/signature/statistical": r"rule-based|signature-based|\bsnort\b|\bsuricata\b|threshold-based|statistical (method|approach|analysis|model|detection)|entropy-based|specification-based",
        "model compression": r"model compression|pruning|quantiz|knowledge distillation",
        "tinyml": r"tinyml|tiny machine learning|microcontroller",
        "isolation forest": r"isolation forest",
        "blockchain": r"blockchain|distributed ledger|smart contract",
        "lightweight": r"light-?weight|resource[- ]constrained|low[- ]power|limited (computing |computational )?resources|energy[- ]efficient|low[- ]complexity",
        "overhead/latency measured": r"overhead|latency|inference time|detection time|execution time|memory (usage|consumption|footprint)|cpu (usage|utili[sz]ation)|energy consumption|computational cost",
        "privacy preservation": r"privacy",
        "trust": r"\btrust",
        "collaborative/hierarchical ids": r"collaborative|cooperative|hierarchical|distributed (intrusion|ids|attack detection|anomaly detection)",
    },
    "attack": {
        "ddos/dos": r"\bD?DoS\b|denial[- ]of[- ]service|flooding attack|syn flood",
        "malware/ransomware": r"malware|ransomware|trojan|\bworms?\b|\bvirus",
        "botnet": r"botnet|\bmirai\b",
        "mitm/spoofing": r"man[- ]in[- ]the[- ]middle|\bMITM\b|spoof|ARP poison",
        "poisoning/adversarial ml": r"poisoning|adversarial (attack|example|machine|sample|perturb|learning|robust)|backdoor|evasion attack",
        "zero-day": r"zero[- ]day|unknown attack|novel attack",
        "false data injection": r"false data injection|\bFDIA?\b",
        "insider/selective forwarding": r"insider|selective forwarding|sinkhole|black ?hole|wormhole|sybil",
        "honeypot/deception": r"honeypot|honeynet|deception",
    },
    "domain": {
        "iot": r"\bIoT\b|internet of things|\bIIoT\b|\bAIoT\b|\bIoMT\b",
        "industrial iot": r"industrial|\bIIoT\b|industry 4\.0",
        "ics/scada": r"\bSCADA\b|industrial control system|\bICS\b|\bPLCs?\b|cyber-physical",
        "healthcare": r"health|medical|\bIoMT\b|patient|hospital",
        "smart city/home": r"smart (cit|home|building|house)|urban",
        "smart grid": r"smart grid|power grid|power system|energy internet|advanced metering",
        "vehicular networks": r"vehic|\bVANETs?\b|\bIoV\b|automotive|autonomous driving|connected car",
        "uav/drones": r"\bUAVs?\b|drone|unmanned aerial",
        "agriculture": r"agricultur|\bfarm",
        "5g/6g/mec": r"\b5G\b|\b6G\b|\bB5G\b|multi-access edge|mobile edge|\bMEC\b|network slic",
        "wsn": r"wireless sensor network|\bWSNs?\b",
        "digital twin": r"digital twin",
    },
    "platform": {
        "sdn/nfv": r"software[- ]defined network|\bSDN\b|network function virtuali|\bNFV\b|openflow",
        "programmable data plane": r"programmable (data plane|switch)|\bP4\b|in-network",
        "virtualization": r"virtuali[sz]|virtual machine|hypervisor",
        "containers/kubernetes": r"container|docker|kubernetes|\bk3s\b|\bk8s\b|microservice|cloud-native",
        "host-based telemetry": r"host-based|system call|syscall|\bHIDS\b|\beBPF\b|log (analysis|data|files?)|telemetry|hardware performance counter",
        "raspberry pi/jetson": r"raspberry|jetson|single-board",
        "testbed/prototype": r"test-?bed|test bed|prototype|real-world deployment|hardware implementation|real hardware",
        "mitigation/response": r"mitigat|countermeasure|incident response|intrusion response|intrusion prevention|\bIPS\b|\bIDPS\b|prevention system|quarantin|self-healing|moving target",
        "moving target defense": r"moving target",
    },
    "dataset": {
        "nsl-kdd": r"NSL-?KDD",
        "kdd cup 99": r"KDD[- ]?(cup)?[- ]?'?(19)?99",
        "unsw-nb15": r"UNSW[- ]?NB[- ]?15",
        "cicids2017/cse-cic-ids2018": r"CIC-?IDS-?20(17|18)|CSE-CIC|CICIDS",
        "bot-iot": r"\bBoT-IoT\b",
        "ton_iot": r"TON[_-]?IoT",
        "edge-iiotset": r"Edge-?IIoT",
        "iot-23": r"\bIoT-?23\b",
    },
}

TERMS = {term: facet for facet, terms in FACETS.items() for term in terms}
_COMPILED = {term: re.compile(pat, re.IGNORECASE)
             for terms in FACETS.values() for term, pat in terms.items()}

ML_TERMS = [t for t in FACETS["method"] if t not in (
    "rule/signature/statistical", "blockchain", "lightweight", "overhead/latency measured",
    "privacy preservation", "trust", "collaborative/hierarchical ids", "game theory",
    "fuzzy logic", "metaheuristics", "model compression", "tinyml")]


def tag(text: str) -> list[str]:
    """Return the dictionary terms found in a piece of text, in dictionary order."""
    text = text or ""
    return [term for term, rx in _COMPILED.items() if rx.search(text)]


assert len(TERMS) == 71, len(TERMS)
