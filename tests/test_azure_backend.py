import importlib
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from harness.azure_client import create_azure_client
from harness.tools import registry

indexer = importlib.import_module("harness.rag.indexer")
recall_module = importlib.import_module("harness.rag.recall")


class AzureBackendTests(unittest.TestCase):
    def test_subagent_uses_foundry_for_dispatch_and_budget_summary(self):
        with (
            patch.dict(os.environ, self.settings(), clear=True),
            patch("dotenv.load_dotenv"),
            patch("harness.azure_client.DefaultAzureCredential"),
            patch("harness.azure_client.get_bearer_token_provider"),
            patch("harness.azure_client.OpenAI") as client,
        ):
            worker = runpy.run_path(
                str(Path(__file__).resolve().parents[1] / "harness" / "subagents.py"),
                run_name="test_subagent",
            )
        self.assertEqual(worker["MODEL"], "chat-deployment")
        create = client.return_value.chat.completions.create
        create.side_effect = [
            SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
                tool_calls=[SimpleNamespace(
                    id="call", function=SimpleNamespace(name="read", arguments='{"path":"test.txt"}')
                )], content=None,
            ))]),
            SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="Summary."))]),
        ]
        with patch.dict(worker["_run_subagent_react_loop"].__globals__, {
            "SUBAGENT_STEP_BUDGET": 0,
        }):
            result = worker["_run_subagent_react_loop"](
                worker["_client"], [], [], {"read"}
            )
        self.assertEqual(result, "Summary.")
        self.assertEqual(create.call_count, 2)
        for request in create.call_args_list:
            self.assertEqual(request.kwargs["model"], "chat-deployment")
        self.assertEqual(create.call_args.kwargs["tool_choice"], "none")

    def settings(self):
        return {
            "AZURE_OPENAI_ENDPOINT": " https://example.services.ai.azure.com/openai/v1/ ",
            "AZURE_OPENAI_DEPLOYMENT": " chat-deployment ",
            "AZURE_OPENAI_EMBEDDING_DEPLOYMENT": " ada-002 ",
        }

    def test_default_authentication_for_chat_and_embeddings(self):
        provider = Mock(return_value="token")
        with (
            patch.dict(os.environ, self.settings(), clear=True),
            patch("harness.azure_client.DefaultAzureCredential") as credential,
            patch("harness.azure_client.get_bearer_token_provider", return_value=provider) as tokens,
            patch("harness.azure_client.OpenAI") as client,
            patch("dotenv.load_dotenv"),
        ):
            agent = runpy.run_module("harness.agent", run_name="test_agent")
            _, model = create_azure_client("AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
        self.assertEqual(agent["MODEL"], "chat-deployment")
        self.assertEqual(model, "ada-002")
        for request in client.call_args_list:
            self.assertEqual(request.kwargs, {
                "base_url": "https://example.services.ai.azure.com/openai/v1",
                "api_key": provider,
            })
        self.assertEqual(credential.call_count, 2)
        for request in tokens.call_args_list:
            self.assertEqual(request.args[1], "https://ai.azure.com/.default")

    def test_missing_settings_fail_without_api_key_fallback(self):
        for deployment in ("AZURE_OPENAI_DEPLOYMENT", "AZURE_OPENAI_EMBEDDING_DEPLOYMENT"):
            for name in ("AZURE_OPENAI_ENDPOINT", deployment):
                for value in (None, "", " "):
                    with self.subTest(deployment=deployment, name=name, value=value):
                        settings = self.settings()
                        settings["OPENAI_API_KEY"] = "unused"
                        if value is None:
                            del settings[name]
                        else:
                            settings[name] = value
                        with patch.dict(os.environ, settings, clear=True):
                            with self.assertRaisesRegex(ValueError, name):
                                create_azure_client(deployment)

    def test_index_and_recall_use_same_azure_embedding_deployment(self):
        client = Mock()
        client.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2])]
        )
        collection = Mock()
        collection.query.return_value = {
            "documents": [["Test knowledge"]],
            "metadatas": [[{"source": "knowledge/test.md"}]],
        }
        chroma = Mock()
        chroma.create_collection.return_value = collection
        chroma.get_collection.return_value = collection
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / indexer.RAG_CORPUS_PATH).mkdir()
            (root / indexer.RAG_CORPUS_PATH / "test.md").write_text("Test knowledge")
            (root / indexer.RAG_INDEX_PATH).mkdir()
            with (
                patch.dict(os.environ, self.settings(), clear=True),
                patch("harness.azure_client.OpenAI", return_value=client),
                patch("harness.azure_client.DefaultAzureCredential"),
                patch("harness.azure_client.get_bearer_token_provider"),
                patch.object(indexer, "_project_root", return_value=root),
                patch.object(recall_module, "_project_root", return_value=root),
                patch("chromadb.PersistentClient", return_value=chroma),
                patch("builtins.print"),
            ):
                indexer.build_index()
                result = recall_module.recall("test query")
        self.assertIn("Test knowledge", result)
        self.assertEqual(client.embeddings.create.call_count, 2)
        self.assertEqual(client.embeddings.create.call_args_list[0].kwargs, {
            "model": "ada-002", "input": ["Test knowledge"],
        })
        self.assertEqual(client.embeddings.create.call_args_list[1].kwargs, {
            "model": "ada-002", "input": ["test query"],
        })
        self.assertEqual(collection.add.call_args.kwargs["embeddings"], [[0.1, 0.2]])
        self.assertEqual(collection.query.call_args.kwargs["query_embeddings"], [[0.1, 0.2]])

    def test_original_chat_backends_are_preserved(self):
        for settings, kwargs in (
            ({"OPENAI_API_KEY": "test"}, {}),
        ):
            with (
                self.subTest(settings=settings),
                patch.dict(os.environ, settings, clear=True),
                patch("dotenv.load_dotenv"),
                patch("openai.OpenAI") as client,
                patch("harness.azure_client.DefaultAzureCredential") as credential,
            ):
                runpy.run_module("harness.agent", run_name="test_agent")
                client.assert_called_once_with(**kwargs)
                credential.assert_not_called()

    def test_original_embedding_model_is_preserved(self):
        client = Mock()
        client.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[0.1, 0.2])]
        )
        result = indexer._embed_texts(client, ["test"])
        self.assertEqual(result, [[0.1, 0.2]])
        client.embeddings.create.assert_called_once_with(
            model=indexer.RAG_EMBEDDING_MODEL, input=["test"]
        )

    def test_compaction_uses_foundry_deployment_and_preserves_recent_turns(self):
        from harness.context.compactor import Compactor, COMPACTION_KEEP_RECENT

        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Older history."))]
        )
        messages = [{"role": "system", "content": "System prompt"}]
        for index in range(COMPACTION_KEEP_RECENT + 1):
            messages.extend([
                {"role": "user", "content": f"Turn {index}"},
                {"role": "assistant", "content": f"Reply {index}"},
            ])
        compactor = Compactor(client, model="chat-deployment")
        with patch("harness.context.compactor._offload") as offload:
            compacted = compactor.compact(messages)
        self.assertEqual(client.chat.completions.create.call_args.kwargs["model"], "chat-deployment")
        offload.assert_called_once_with(messages, "Older history.")
        self.assertEqual(compacted[0], messages[0])
        self.assertEqual(compacted[2:], messages[-COMPACTION_KEEP_RECENT * 2:])

    def test_agent_passes_foundry_deployment_to_compactor(self):
        with (
            patch.dict(os.environ, self.settings(), clear=True),
            patch("dotenv.load_dotenv"),
            patch("harness.azure_client.DefaultAzureCredential"),
            patch("harness.azure_client.get_bearer_token_provider"),
            patch("harness.azure_client.OpenAI"),
        ):
            agent = runpy.run_module("harness.agent", run_name="test_agent")
        sandbox = Mock()
        compactor = Mock()
        compactor.should_compact.return_value = False
        compactor.get_last_token_count.return_value = 0
        factory = Mock(return_value=compactor)
        with (
            patch("builtins.input", return_value="quit"),
            patch("builtins.print"),
            patch.dict(agent["run"].__globals__, {
                "Sandbox": Mock(return_value=sandbox),
                "set_sandbox": Mock(),
                "Compactor": factory,
                "load_agents_md": Mock(return_value="Memory"),
                "_consolidate_memory": Mock(),
            }),
        ):
            agent["run"]()
        factory.assert_called_once_with(agent["client"], model="chat-deployment")
        sandbox.start.assert_called_once_with()
        sandbox.stop.assert_called_once_with()

    def test_ralph_semantic_check_uses_selected_deployment(self):
        from harness.ralph import is_goal_met

        client = Mock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="DONE: Complete."))]
        )
        with (
            patch("harness.ralph.has_open_items", return_value=False),
            patch("harness.ralph.load_plan_for_injection", return_value="Completed plan"),
        ):
            result = is_goal_met(client, "Goal", [], model="chat-deployment")
        self.assertEqual(result, (True, "Complete."))
        self.assertEqual(
            client.chat.completions.create.call_args.kwargs["model"], "chat-deployment"
        )

    def test_ralph_open_plan_skips_model_call(self):
        from harness.ralph import is_goal_met

        client = Mock()
        with patch("harness.ralph.has_open_items", return_value=True):
            result = is_goal_met(client, "Goal", [], model="chat-deployment")
        self.assertFalse(result[0])
        client.chat.completions.create.assert_not_called()

    def test_ralph_agent_routes_evaluation_to_foundry(self):
        with (
            patch.dict(os.environ, self.settings(), clear=True),
            patch("dotenv.load_dotenv"),
            patch("harness.azure_client.DefaultAzureCredential"),
            patch("harness.azure_client.get_bearer_token_provider"),
            patch("harness.azure_client.OpenAI"),
        ):
            agent = runpy.run_module("harness.agent", run_name="test_agent")
        evaluate = Mock(return_value=(True, "Complete."))
        with (
            patch("builtins.print"),
            patch.dict(agent["_run_ralph"].__globals__, {
                "_run_react_loop": Mock(return_value=SimpleNamespace(content="Done.")),
                "is_goal_met": evaluate,
            }),
        ):
            agent["_run_ralph"](agent["client"], [], Mock(), "Goal")
        self.assertEqual(evaluate.call_args.kwargs["model"], "chat-deployment")


if __name__ == "__main__":
    unittest.main()
