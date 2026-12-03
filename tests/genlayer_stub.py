"""Stdlib-only stub of the `genlayer` package for local testing.

Injects a fake `genlayer` module into sys.modules so
contracts/ranking_contract.py can be imported and exercised in plain
local Python, without the GenLayer SDK, runtime, or any LLM call.

- gl.Contract: instances get a plain-dict `rounds` store.
- gl.nondet.exec_prompt: scripted queue; records every prompt so tests
  can assert leader and validators ran the SAME per-pair prompts.
- gl.vm.run_nondet_unsafe: runs leader, wraps result in Return, runs
  validator; True returns leader result, False raises UserError
  (modelling "no consensus, no state modified").

Test tooling only — NOT part of the deployed contract.
"""

import sys
import types

RESPONSES = []
PROMPTS = []


def queue_responses(responses):
    RESPONSES.extend(responses)


def reset():
    RESPONSES.clear()
    PROMPTS.clear()


class UserError(Exception):
    pass


class Return:
    def __init__(self, calldata):
        self.calldata = calldata


class TreeMap(dict):
    def __class_getitem__(cls, item):
        return cls


class Contract:
    def __new__(cls, *args, **kwargs):
        inst = super().__new__(cls)
        inst.rounds = {}
        return inst


def _identity_decorator(fn):
    return fn


def _exec_prompt(prompt, response_format=None):
    PROMPTS.append(prompt)
    if not RESPONSES:
        raise RuntimeError("genlayer_stub: no scripted response left")
    return RESPONSES.pop(0)


def _run_nondet_unsafe(leader_fn, validator_fn):
    leader_result = leader_fn()
    verdict = validator_fn(Return(leader_result))
    if verdict is True:
        return leader_result
    raise UserError("validator rejected leader result (no consensus)")


public = types.SimpleNamespace(write=_identity_decorator, view=_identity_decorator)
vm = types.SimpleNamespace(
    UserError=UserError, Return=Return, run_nondet_unsafe=_run_nondet_unsafe
)
nondet = types.SimpleNamespace(exec_prompt=_exec_prompt)
gl = types.SimpleNamespace(Contract=Contract, public=public, vm=vm, nondet=nondet)

__all__ = ["gl", "TreeMap"]
_RANKING_STUB = True


def install():
    existing = sys.modules.get("genlayer")
    if existing is not None and getattr(existing, "_RANKING_STUB", False):
        return existing
    sys.modules["genlayer"] = sys.modules[__name__]
    return sys.modules[__name__]
