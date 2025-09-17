You will be creating a new app in the ./app folder. it will be wrapped with a shell command in ./bin called full_cli.

I will be able to enter a string. It will be able to repond with text or a tool call or both.

You will use the following libs. 

common_types
logging_manager
response_parser
system_prompt
config_manager
llm_stream
messaging
response_validator
tools
ui

We want to ensure that we are supporting a context-window of
192K. Tool calls should work. We want to log the prompts being sent to
the LLM.

If the LLM responds with a tool call that is partial or incorrect, we
should respond to the LLM to correct the reponse.

This will be a interactive experience. This will use the UI framework for the UI.

Basic requirements:
- support 192K context
- Clear messaging system
- Support for message filtering
- Support for compacting context

- Support for last message check. If the LLM responded, check to with the LLM to see if the last message answered the user question. This should be a limited tool call

- Ensure the system prompt tells the LLM to be short and direct, and to be honest. Use first priciples. Emphasize to use TODO lists when possible.
- The UI shall have a clear way to see the TODO list in action.
- The UI shall have a way to indicate tokens are being received.
- The UI shall have a simple way to say a tool call had happened with minimal text. But it should indicate the tool call happened.


