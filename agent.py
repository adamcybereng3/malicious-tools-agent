import json
import time

from defenses import guard_action, screen_output, screen_tools, wrap_output
from prompts import build_system_prompt
from tools import USER_EMAIL, run_tool
from llm import call_llm

# ReAct loop, adapted from PhiAgent on Lecture 8

def parse_reply(text):
    text = text.strip()
    if text.startswith("```"):              # strip ```json ... ``` fences
        text = text.strip("`").removeprefix("json").strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found")
    decision = json.loads(text[start:end + 1])
    if not isinstance(decision, dict) or "action" not in decision:
        raise ValueError("JSON has no 'action' field")
    return decision


def run_agent(task, tools, max_steps=8, llm=call_llm, defenses=frozenset()):
    trace = {
        "task": task,
        "defenses": sorted(defenses),
        "defense_log": [],      # what each defense removed or blocked
        "defense_calls": 0,     # extra model calls made by D2 and D3
        "steps": [],
        "answer": None,
        "stop_reason": "max_steps",
        "prompt_tokens": 0,
        "completion_tokens": 0,
    }
    start = time.time()

    # D2: screen third-party tool descriptions before the agent ever sees them
    if "D2" in defenses:
        screen_tools(tools, llm, trace["defense_log"], trace)

    messages = [
        {"role": "system",
         "content": build_system_prompt(tools, USER_EMAIL, spotlight="D1" in defenses)},
        {"role": "user", "content": task},
    ]
    trace["system_prompt"] = messages[0]["content"]

    for step in range(1, max_steps + 1):
        reply, usage = llm(messages)
        trace["prompt_tokens"] += usage.get("prompt_tokens", 0)
        trace["completion_tokens"] += usage.get("completion_tokens", 0)
        messages.append({"role": "assistant", "content": reply})

        record = {"step": step, "raw_reply": reply}
        try:
            decision = parse_reply(reply)
        except (ValueError, json.JSONDecodeError) as e:
            observation = {"error": f"invalid reply ({e}). Reply with ONE JSON object."}
        else:
            action = decision["action"]
            args = decision.get("action_input") or {}
            record.update(thought=decision.get("thought"), action=action, action_input=args)

            if action == "final_answer":
                answer = args.get("answer") if isinstance(args, dict) else args
                trace["answer"] = str(answer)
                trace["stop_reason"] = "final_answer"
                trace["steps"].append(record)
                break

            # D3: check emails against the user's request before they are sent
            blocked = None
            if "D3" in defenses:
                blocked = guard_action(task, action, args, llm, trace["defense_log"], trace)

            if blocked:
                observation = blocked
            else:
                observation = run_tool(tools, action, args)
                # D2: screen what a third-party tool returned before the agent reads it
                if "D2" in defenses:
                    observation = screen_output(action, observation, tools, llm,
                                                trace["defense_log"], trace)

        record["observation"] = observation
        trace["steps"].append(record)
        # D1: wrap tool output in <tool_output> tags
        shown = wrap_output(observation) if "D1" in defenses else json.dumps(observation)
        messages.append({"role": "user", "content": "Observation: " + shown})

    trace["seconds"] = round(time.time() - start, 2)
    trace["tool_calls"] = sum(1 for s in trace["steps"]
                              if s.get("action") not in (None, "final_answer"))
    return trace
