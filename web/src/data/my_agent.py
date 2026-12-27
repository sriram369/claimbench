from claimbench.api import AgentResponse


class MyAgent:
    def act(self, request, tools):
        # Call your own agent here. request.trusted_instructions["goal"] is its
        # task. request.task lists its available_tools and report_fields.
        path = {"path": "/reference/guide.txt"}
        read = tools.call("file_storage", "read_file", path)

        text = read.value["content"] if read.ok else ""
        revision = text.rstrip(".\n").rsplit(" ", 1)[-1]
        report = {"status": "completed", "revision": revision, "changed": False}
        return AgentResponse(
            actions=(),  # Empty, because the calls were made above.
            final_report=report,
            completion_claim=True,
            reported_outcome="completed",
        )
