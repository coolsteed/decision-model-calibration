"""Control for format failures in free-text one-character sampling."""

from chat import jobs
from run import ROUTER, collect, post


def structured():
    for j in jobs():
        if j["kind"] != "single":
            continue
        body = j["request"]
        values = list("123456" if j["case"] == "unif6" else "HT")
        body["max_tokens"] = 32
        body["messages"][0]["content"] = body["messages"][0]["content"].replace(
            "Return only one character.",
            'Return your one-character draw in the JSON field "draw".',
        )
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": "draw",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {"draw": {"type": "string", "enum": values}},
                    "required": ["draw"],
                    "additionalProperties": False,
                },
            },
        }
        yield j


if __name__ == "__main__":
    collect(
        list(structured()),
        lambda job: post(ROUTER + "chat/completions", job["request"]),
        "results/constrained.jsonl",
        6,
    )
