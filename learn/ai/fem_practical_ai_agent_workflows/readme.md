# Practical AI Agent Workflows

- [Github repo](https://github.com/sgoldfarb2-fem/practical-ai-agents-code-exercise)
- [Artificial Intelligence: A Modern Approach](https://aima.cs.berkeley.edu)

## Scorecard

- Context: how much information do we need to keep in context?
- Reliability: if we run it 100 times, how frequently it gets the right answer?
- Cost: how much does it cost (money, latency, engineering effort)?

Similar to CAP theorem in system design, there are trade-offs between these 3 factors, and optimizing for certain dimensions may require compromising on others.

Understanding when not to use an agent is important because sometimes a simpler LLM-powered Workflow is sufficient. Choosing the right tool for the problem helps achieve goals that are cheaper, more deterministic, and more efficient, rather than over-engineering solutions with agents when they are not necessary.

Types of AI systems:

1. Basic LLM integration into code
2. Single-agent workflows - one agent handling tasks.
3. Multi-agent workflows - multiple agents working together.

Each type offers different trade-offs in terms of context, reliability and cost.

## What is an Agent

"An agent is anything that can be viewed as perceiving its environment through sensors and acting upon that environment though actuators." -- Artificial Intelligence: A Modern Approach, 4th US ed. by Stuart Russell and Peter Norvig

An agent can reach out to its environment, get feedback, and make adjustments on that feedback.

Key components that define agents when working with LLMs, these components allow LLM-based agents to interact with their environment and perform task autonomously.

1. Tools
2. Memory
3. Planning
4. Reflection

## Reasoning LLMs vs Agents

A reasoning LLM is an LLM that was trained to reason before responding. This capability originated from chain-of-though prompting, where researches discovered that prompting LLMs to "think step by step" made them less likely to hallucinate and more likely to arrive at correct answers. Labs then trained models to do this automatically.

An LLM is only part of an agent, and not strictly required.

## What the Agent can do

Agents are just loops.

## Tools

- Allow LLMs to interact with their environment
- Can call information / external APIs, execute code, call other models
- Can be read only or read / write (with guardrails)
- Even LLMs not trained to use tools can use them with proper prompting

The 3 main components that make up what an agent can do:

1. Tools
2. MCP (Model Context Protocol)
3. Skills

Essential parts that make up a tool an AI Agent can use

1. Metadata (names, description and schemas) - what the LLM sees and uses to decide when to call the tool.
2. Functions - what the automated system actually executes.

The LLM only sees the metadata about the tool and must understand exactly what format and information to provide. Unclear parameters force the LLM to guess, leading to failures. Most bugs in tools stem from unclear working in the tool definitions.

Tool calling is performed by the harness. The LLM outputs a string containing the tool name and parameters. The harness executes the actual function. The output then passed back to the LLM as an observation in the conversation. The LLM never directly executes the tool - it only generates the instruction to call it.

## MCP

- Model Context Protocol
- A standardization for connecting tools and APIs to LLMs
- MCP server provides us with the tools via the MCP standard
- MCP client then communicates with the MCP server to execute the tool
- Information comes back to the MCP client and fed back to our LLM
- MCP standardizes the transport / format, not the tool itself - work with any client

The MCP is a standardization for connection tools and APIs to LLMs. It solves the problem of needing a consistent way to connect various tools and APIs to language models, similar to how HTTPS standardized internet communication. It provides a standard protocol for communication between MCP servers which provide tools and MCP clients which communicate with servers to execute tools.

When companies ship MCP servers, maintaining the connection becomes their responsibility. If an API changes, the company updates their MCP server rather than requiring millions of individual developers to fix their integrations.

## Skills

- Give instructions to your agent
- Skills are loaded in a way that protects context
- You can bundle additional information in scripts
- Anatomy:
  - Folder with required SKILL.md and optional subfolders
- Open standard and used industry wide now
- Complements MCP, doesn't replace it
- Can contain executable code, so only load skills from trusted sources

Skills protect context though selective loading. The skill metadata is always loaded into context (100 tokens per skill). The instruction layer (under 5000 tokens) is only loaded when the skill is called. Bundled information can be nested layers deep but remains free until actually needed. Even when a skill is active, only relevant bundled information is loaded.

When skills bundle executable scripts for deterministic tasks like form validation or format conversion, the agent runs the script and only the output enters the context. This ensures deterministic, correct results every time without requiring the model to attempt these tasks, while minimizing context usage by storing the result rather than the entire execution process.

## RAG

- Retrieval Augmented Generation
- Steps:
  - Ingest - get text
  - Chunk  - phrase or a few sentences
  - Embed - vector representation using embedding model
  - Store - store in a database
  - Retrieve - read from the database
  - Augment - added into context on demand, protects the context
- Searches for relevance - similarity metric
- Gives LLM / agent "memory" by finding relevant info to add to context without giving everything
- Reduced hallucinations
- RAG adds context at query time, fine-tuning is used for re-training, bu these are often used together

Embedding models - trained to place similar words and context close to each other in vector space. Convert text into numerical vectors where semantically similar text is placed close in vector space. This makes it easier to find relevant information without having to manually specify all possible similar keywords.

Embedding models often use LLM-like architectures and may share the same transformer architecture but they are purpose built and trained differently. Embedding models solve the problem of vector representation instead of text generation. They are trained to place semantically similar text close to each other in vector space. Not every embedding model is an LLM.

RAG can be used to store tool definitions in a vector database instead of loading all tools into context. When a user query is made, the system can query the database to find only the tools that are relevant to that specific query. This allows an agent to have access to many tools without consuming large amount of context memory, since only relevant tools are retrieved and loaded at query time.

## Context

- Context if finite and expensive
- RAG: helps retrieve only what is relevant right now
- Re-rankers: a second pass at what needed in context - useful for de-duplicating context information.
- Context can have short and long term memory within it
- Compression and compaction to manage when context grows
  - Lossy compression uses LLM to summarize context, significantly reducing token count bu potentially losing some details.
  - Lossless compression involves moving conversation history to external database or caches to preserve all information perfectly.
- Lost in the middle problem is even more important in multi-agent systems

Re-ranker evaluates whether retrieved documents are not only relevant to the query but also helpful in answering the user's question. While RAG retrieves semantically similar documents, a re-ranker filter out documents that may be topically related but don't actually help answer the specific query, helping to protect context from being filled with unhelpful information.

Maximal Marginal Relevance (MMR) is a re-ranking algorithm used in information retrieval and Retrieval-Augmented Generation (RAG) to balance relevance to a user's query with diversity among the returned results.

Context window space is consumed by: system prompts, information about other agents in the system, tool and skill definitions, user conversations, agent-to-agent conversations, and retrieved documents from RAG systems. Multi-agent systems are particularly challenging because agents tend to be verbose and generate extensive conversation histories.

## Short Term Memory

- LLMs are stateless
- The context window is everything the model "knows" on that call
- Agents keep a running state (goal, conversation, tool results, notes)
- Context is limited in size so the agent has to choose what goes in
