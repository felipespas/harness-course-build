import os
import runpy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from harness.tools import registry


def completion(content=None, tool_calls=None, finish_reason="stop", refusal=None):
    return SimpleNamespace(
        choices=[SimpleNamespace(
            message=SimpleNamespace(
                content=content, tool_calls=tool_calls, refusal=refusal,
            ),
            finish_reason=finish_reason,
        )],
        usage=SimpleNamespace(prompt_tokens=42, completion_tokens=1),
    )


class AgentLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (
            patch.dict(os.environ, {"OPENAI_API_KEY": "test"}, clear=True),
            patch("dotenv.load_dotenv"),
            patch("openai.OpenAI"),
        ):
            cls.agent = runpy.run_module("harness.agent", run_name="test_agent_loop")

    def setUp(self):
        self.client = Mock()
        self.create = self.client.chat.completions.create
        self.compactor = Mock()
        self.messages = [{"role": "user", "content": "Remember the plan."}]
        self.loop = self.agent["_run_react_loop"]

    def test_empty_reply_after_remember_retries_without_repeating_tool(self):
        call = SimpleNamespace(
            id="remember-1",
            function=SimpleNamespace(
                name="remember",
                arguments='{"category":"active_tasks","entry":"Plan awaiting review."}',
            ),
        )
        tool_response = completion(tool_calls=[call], finish_reason="tool_calls")
        final = completion("Plan is ready for review.")
        for empty in (None, "", " \n\t"):
            with self.subTest(empty=empty):
                self.messages = [{"role": "user", "content": "Remember the plan."}]
                self.create.reset_mock()
                self.compactor.reset_mock()
                self.create.side_effect = [tool_response, completion(empty), final]
                with (
                    patch.object(registry, "dispatch", return_value="Saved.") as dispatch,
                    patch("builtins.print") as output,
                ):
                    result = self.loop(self.client, self.messages, self.compactor)
                self.assertIs(result, final.choices[0].message)
                dispatch.assert_called_once_with("remember", {
                    "category": "active_tasks", "entry": "Plan awaiting review.",
                })
                self.assertEqual(self.create.call_count, 3)
                self.assertEqual(self.compactor.record_token_usage.call_count, 3)
                self.assertEqual(self.messages, [
                    {"role": "user", "content": "Remember the plan."},
                    tool_response.choices[0].message,
                    {"role": "tool", "tool_call_id": "remember-1", "content": "Saved."},
                ])
                retry_messages = self.create.call_args.kwargs["messages"]
                self.assertEqual(retry_messages[:-1], self.messages)
                self.assertEqual(retry_messages[-1]["role"], "system")
                self.assertIn("non-empty", retry_messages[-1]["content"])
                output.assert_called()

    def test_retries_use_one_reminder_without_modifying_history(self):
        requests = []
        responses = iter([completion(), completion(), completion("Done.")])

        def respond(**kwargs):
            requests.append(list(kwargs["messages"]))
            return next(responses)

        self.create.side_effect = respond
        with patch("builtins.print"):
            self.loop(self.client, self.messages, self.compactor)
        self.assertEqual(requests[0], self.messages)
        self.assertEqual(requests[1][:-1], self.messages)
        self.assertEqual(requests[1][-1]["role"], "system")
        self.assertIn("non-empty", requests[1][-1]["content"])
        self.assertEqual(requests[2], requests[1])
        self.assertEqual(self.messages, [
            {"role": "user", "content": "Remember the plan."},
        ])

    def test_repeated_empty_replies_fail_with_response_diagnostics(self):
        self.create.return_value = completion()
        with patch("builtins.print"):
            with self.assertRaisesRegex(
                RuntimeError, r"empty.*3 attempts.*finish_reason='stop'.*completion_tokens=1"
            ):
                self.loop(self.client, self.messages, self.compactor)
        self.assertEqual(self.create.call_count, 3)
        self.assertEqual(len(self.messages), 1)

    def test_text_reply_stops_without_retry(self):
        response = completion("Done.")
        self.create.return_value = response
        self.assertIs(
            self.loop(self.client, self.messages, self.compactor),
            response.choices[0].message,
        )
        self.create.assert_called_once()

    def test_empty_budget_summary_retries_with_tools_disabled(self):
        call = SimpleNamespace(
            id="unused", function=SimpleNamespace(name="remember", arguments="{}")
        )
        final = completion("Budget exhausted.")
        self.create.side_effect = [
            completion(tool_calls=[call], finish_reason="tool_calls"),
            completion(),
            final,
        ]
        with (
            patch.dict(self.loop.__globals__, {"STEP_BUDGET": 0}),
            patch.object(registry, "dispatch") as dispatch,
            patch("builtins.print"),
        ):
            result = self.loop(self.client, self.messages, self.compactor)
        self.assertIs(result, final.choices[0].message)
        dispatch.assert_not_called()
        self.assertEqual(self.create.call_count, 3)
        for request in self.create.call_args_list[1:]:
            self.assertEqual(request.kwargs["tool_choice"], "none")
        retry_messages = self.create.call_args.kwargs["messages"]
        self.assertEqual(retry_messages[:-1], self.messages)
        self.assertIn("summary", retry_messages[-1]["content"])
        self.assertEqual(self.compactor.record_token_usage.call_count, 3)

    def test_refused_or_filtered_response_is_not_retried(self):
        for response, diagnostic in (
            (completion(refusal="Cannot comply."), "Cannot comply"),
            (completion(finish_reason="content_filter"), "content_filter"),
            (completion(finish_reason="length"), "length"),
        ):
            with self.subTest(diagnostic=diagnostic):
                self.create.reset_mock()
                self.create.return_value = response
                with self.assertRaisesRegex(RuntimeError, diagnostic):
                    self.loop(self.client, self.messages, self.compactor)
                self.create.assert_called_once()

    def test_ralph_executes_plan_with_same_goal_on_first_turn_and_restart(self):
        planning_request = "Plan three evaluations first. Do not execute yet."
        instruction = "Execute the approved plan and verify all three evaluations."
        for command in ("/ralph", f"/ralph {instruction}"):
            with self.subTest(command=command):
                requests = []
                replies = iter(["Plan ready.", "One evaluation done.", "All done."])

                def react(client, messages, compactor):
                    requests.append(list(messages))
                    return SimpleNamespace(content=next(replies))

                evaluate = Mock(side_effect=[
                    (False, "Two evaluations remain."),
                    (True, "All evaluations complete."),
                ])
                sandbox = Mock()
                compactor = Mock()
                compactor.should_compact.return_value = False
                compactor.get_last_token_count.return_value = 0
                with (
                    patch("builtins.input", side_effect=[planning_request, command, "quit"]),
                    patch("builtins.print"),
                    patch.dict(self.agent["run"].__globals__, {
                        "Sandbox": Mock(return_value=sandbox),
                        "set_sandbox": Mock(),
                        "Compactor": Mock(return_value=compactor),
                        "_build_initial_messages": lambda: [{
                            "role": "system",
                            "content": "Current plan: three technical evaluations.",
                        }],
                        "load_plan_for_injection": Mock(return_value="Plan"),
                        "has_open_items": Mock(return_value=False),
                        "_run_react_loop": react,
                        "is_goal_met": evaluate,
                        "_consolidate_memory": Mock(),
                    }),
                ):
                    self.agent["run"]()

                self.assertEqual(len(requests), 3)
                self.assertEqual(requests[0][-1]["content"], planning_request)
                first_instruction = requests[1][-1]
                self.assertEqual(first_instruction["role"], "user")
                if command == "/ralph":
                    self.assertIn("Execute", first_instruction["content"])
                else:
                    self.assertEqual(first_instruction["content"], instruction)
                self.assertEqual(requests[2][-1], first_instruction)
                self.assertNotIn(
                    {"role": "user", "content": planning_request}, requests[2],
                )
                for evaluation in evaluate.call_args_list:
                    self.assertEqual(evaluation.args[1], first_instruction["content"])
                sandbox.stop.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
