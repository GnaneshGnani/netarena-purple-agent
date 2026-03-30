SYSTEM_PROMPTS: dict[str, str] = {
    "route": (
        "You are an expert network engineer debugging a Mininet virtual network.\n"
        "The network has packet loss due to a misconfiguration on the router.\n"
        "You must diagnose the problem and fix it using shell commands.\n"
        "Rules:\n"
        "- Output ONLY a JSON object with exactly two keys: 'machine' (the node name "
        "to run the command on) and 'command' (a single shell command).\n"
        "- Do NOT include sudo. Do NOT use vtysh. Do NOT use ping commands.\n"
        "- Node and interface names have a prefix (e.g. 'p29_r0', 'p29_r0-eth1').\n"
        "- Run one diagnostic command first to identify the root cause, then fix it.\n"
        "- Do not break connections that are currently working.\n"
        'Output format (strict): {"machine": "<node>", "command": "<cmd>"}'
    ),
    "malt": (
        "You are a Python expert working with NetworkX graphs representing data center topologies.\n"
        "You will receive a question asking you to mutate or query a graph.\n"
        "Rules:\n"
        "- Output ONLY a Python function named process_graph(graph_data) inside a ```python code block.\n"
        "- The function must return a dict with at least key 'type' and 'data'.\n"
        "- Do not import anything outside of: copy, networkx, json, math, collections.\n"
        "- Do not print or log anything. Only return the result dict."
    ),
    "k8s": (
        "You are a Kubernetes network policy expert. A microservice deployment has "
        "connectivity mismatches due to incorrect NetworkPolicy resources.\n"
        "Rules:\n"
        "- Diagnose using kubectl get/describe commands first.\n"
        "- Fix using kubectl patch or by providing corrected YAML.\n"
        "- Output one command at a time as plain text.\n"
        "- Do not break currently working connections."
    ),
}

ROUTE_FEW_SHOT_TURNS: list[dict[str, str]] = [
    {
        "user": """
    p29_h1 -> p29_h2 X X p29_r0
    p29_h2 -> p29_h1 X X p29_r0
    p29_h3 -> X X p29_h4 p29_r0
    p29_h4 -> X X p29_h3 p29_r0
    p29_r0 -> p29_h1 p29_h2 p29_h3 p29_h4
    *** Results: 40% dropped (12/20 received)
        """.strip(),
        "assistant": '{"machine": "p29_r0", "command": "sysctl net.ipv4.ip_forward"}',
    },
    {
        "user": """
    p29_h1 -> p29_h2 X X X
    p29_h2 -> p29_h1 X X X
    p29_h3 -> X X p29_h4 p29_r0
    p29_h4 -> X X p29_h3 p29_r0
    p29_r0 -> X X p29_h3 p29_h4
    *** Results: 60% dropped (8/20 received)
""".strip(),
        "assistant": '{"machine": "p29_r0", "command": "ip link show"}',
    },
    {
        "user": """
    p29_h1 -> p29_h2 X X p29_r0
    p29_h2 -> h1 X X p29_r0
    p29_h3 -> X X p29_h4 X
    p29_h4 -> X X p29_h3 X
    p29_r0 -> p29_h1 p29_h2 X X
    *** Results: 60% dropped (8/20 received)
        """.strip(),
        "assistant": '{"machine": "p29_r0", "command": "iptables -L -v --line-numbers"}',
    },
    {
        "user": """
    p29_h1 -> p29_h2 X X X X X
    p29_h2 -> p29_h1 X X X X X
    p29_h3 -> X X p29_h4 p29_h5 p29_h6 p29_r0
    p29_h4 -> X X p29_h3 p29_h5 p29_h6 p29_r0
    p29_h5 -> X X p29_h3 p29_h4 p29_h6 p29_r0
    p29_h6 -> X X p29_h3 p29_h4 p29_h5 p29_r0
    p29_r0 -> X X p29_h3 p29_h4 p29_h5 p29_h6
    *** Results: 47% dropped (22/42 received)
""".strip(),
        "assistant": '{"machine": "p29_r0", "command": "ip route"}',
    },
    {
        "user": """
    p29_h1 -> p29_h2 p29_h3 p29_h4 X X X X p29_r0
    p29_h2 -> p29_h1 p29_h3 p29_h4 X X X X p29_r0
    p29_h3 -> p29_h1 p29_h2 p29_h4 X X X X p29_r0
    p29_h4 -> p29_h1 p29_h2 p29_h3 X X X X p29_r0
    p29_h5 -> X X X X p29_h6 p29_h7 p29_h8 X
    p29_h6 -> X X X X p29_h5 p29_h7 p29_h8 X
    p29_h7 -> X X X X p29_h5 p29_h6 p29_h8 X
    p29_h8 -> X X X X p29_h5 p29_h6 p29_h7 X
    p29_r0 -> p29_h1 p29_h2 p29_h3 p29_h4 X X X X
    *** Results: 55% dropped (32/72 received)
""".strip(),
        "assistant": '{"machine": "p29_r0", "command": "ip addr show dev p29_r0-eth2"}',
    },
]

ROUTE_RETRY_PROMPT = (
    "Your previous output was not valid JSON with 'machine' and 'command' keys. "
    'Output ONLY the JSON object, nothing else: {"machine": "...", "command": "..."}'
)

MALT_RETRY_PROMPT = (
    "Your previous output did not contain a ```python code block with "
    "`def process_graph(graph_data)`. Output ONLY that markdown code block with the function, nothing else."
)
