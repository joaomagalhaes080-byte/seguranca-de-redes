"""Transporte stdio → relay local; não contém lógica de análise ou chave de API."""

import json
import sys
from urllib.request import Request, urlopen


def main():
    endpoint, token = sys.argv[1:3]
    for line in sys.stdin:
        message = json.loads(line)
        request = Request(endpoint, data=json.dumps(message).encode(), method="POST",
                          headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
        with urlopen(request, timeout=240) as response:
            body = json.load(response)
        for reply in body["messages"]:
            print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
