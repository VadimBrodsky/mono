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

## Short Term Memory - Working Memory

- LLMs are stateless
- The context window is everything the model "knows" on that call
- Agents keep a running state (goal, conversation, tool results, notes)
- Context is limited in size so the agent has to choose what goes in

## Long Term Memory

- Semantic memory - docs, knowledge bases, product catalogues
  - This is what RAG usually searches
  - Facts and knowledge
- Episodic memory - past conversations, logs
  - Lessons learned
  - Experiences or what happened
  - Full transcripts in a regular database
  - Keep summaries, save the learnings at the end of an interaction
  - Vector databases as applied to experiences
  - Logs of past agent runs to avoid repeating them
  - Plain notes file to review them again
  - Can be loaded or retrieved on demand
- Procedural memory - the model trained weights, plus the system prompt
  - The things that tell the agent how to act
  - Skills

Retrieval is as important as writing it down

The CoALA (Cognitive Architectures for Language Agents) is a vocabulary framework for describing any agent in terms of:

1. Memory
2. Actions
3. How it decided which actions to take
4. It is neither a software nor a type of agent - a standardized way of conceptualizing agent architecture

LLMs are completely stateless and forget everything after generating a response.Applications send the entire conversation back to the model with every new request, rebuilding the context each time.

## How the Agent Thinks

## Planning

- Without planning agents lose track of goals on multi-step tasks
- Planning decompose a goal into a sequence of steps
- Two patterns
  - Plan then execute
  - ReAct - reasoning and acting
- Reasoning models plan better
- Plans are hypotheses and can change with feedback
- Complex goals can be split into many subtasks

## Reflection

- More prompting with an experimentation factor
- Agent evaluates its output and revises before finishing
- Self-refine: agent critiques its own output and tries again
  - 3 roles: generate, critique and refine
- Reflexion: after a failed attempt, agent generates a written lessons learned to try again with
  - instill reflective behaviour in an agent
  - evaluator that scores the lessons, does not have to be an LLM
- Reflection is how an agent decides a plan needs updating
- More reflection means better accuracy but more latency and cost
- Need to have more guardrails in the prompt to avoid reflecting in an infinite loop

Self-refine is a method where the agent critiques its own output and tries again. The model generates an answer, receives that answer back along with a request for feedback about what's wrong, then uses the original answer plus the feedback to try again. This continues until a stop condition is met (either a fixed number of iterations or the model determining the answer is good enough). The same model performed 3 jobs: generating, critiquing and refining.

The entities if Reflextion:

1. The actor - takes the task, converts it into actions, interacts with the environment, and observes what comes back.
2. The evaluator - examines the entire trajectory (all steps and observations) and scores them; this does not have to be an LLM and can be a deterministic test.
3. The self-reflection LLM - takes the trajectory and score and writes a plain-text paragraph analyzing what happened, what went wrong, and what should be tried next time.

External feedback is critical because models cannot reliably self-correct reasoning using only their own judgement. Effective reflection requires something tangible and deterministic to check against, such as unit tests, compiler errors, API errors, empty retrievals, or human verification.

RLVR stands for Reinforcement Learning with Verifiable Rewards. Unlike in-context reflection (which happens with context window during runtime). RLVR is a self-improvement approach where improvements are actually put into the model through fine-tuning and reinforcement learning. It works best for tasks with deterministic, verifiable answers and can be generates at enormous scale during model training.

Reflextion is a prompting framework where agents verbally reflect on previous tasks using internal and external feedback.

- Actor - takes the task, converts it into actions, interacts with the environment and observes the results.
- Evaluator - scores the entire trajectory of steps the actor took (doesn't have to be an LLM; can be deterministic like unit tests)
- Self-reflection LLM - takes the trajectory and score and writes a paragraph analyzing what went wrong and what should be done next time

The actor runs, the evaluator scores, the self-reflection LLM analyzes, and all this information goes back to the actor for another attempt until success or a stop condition is met.

## Workflows with LLMs

- Workflow: I write the arrows, the model does not get to choose the next step its one of the steps
  - predefined set of instructions in code
  - it may include an LLM call as one step but the model does not choose the next step
  - The code path is entirely predefined in advance by the developer
- Single Agent: the model picks arrows form a set I defined
  - The model picks arrows from a predefined set provided by the developer
- Multi-Agent: the model picks the arrows and who makes the decision next
  - The model picks the arrows and also decided who picks the next arrow

## Prompt Chaining

- Output of one call becomes input of the next
- Used when tasks decompose cleanly
- Better than one large prompt because smaller prompts are easier
- A "gate" can sit between steps to validate outputs
- Paying for latency to buy accuracy

Prompt chaining is a workflow pattern where a task is slip into a fixed sequence of steps, with each LLM call processing the output of the previous one. Plain code gates can be placed between steps to validate outputs and stop the chain early if needed. In this pattern, the LLMs have no control over what happens after they complete - they take text input, produce text output, and the code determines where everything goes.

Gates are plain code checks placed between LLM calls in a prompt chaining workflow. They validate that the previous step produced valid output before proceeding to the next step, allowing the chain to stop early if validation fails. This helps bound errors, prevents them from compounding, and protects against necessary API calls and costs.For example, a gate can check if user input exists before making an LLM call, or verify that JSON output is properly formatted.

Requesting JSON output makes it easier to implement deterministic validation in gates. Instead of parsing free form text, code can check the structure and content of JSON responses programmatically.

## Routing

- Classify the input and send it down a path
- Can route to LLMs, different prompts, or deterministic code
- Classification step is usually cheap
- Specialize each path and optimize for cost / latency
- Routing criteria can be:
  - Topic / intent
  - Cost / complexity
  - Confidence (ex: escalate to a human for low confidence)
- Routing is a fork not a sequence
- Jev is an example of a classification model

Routing is where input is classified and sent down a certain path. It can route to different LLMs, different prompts, or even to deterministic code. The classification step is usually cheap, and each path can be specialized and optimized for cost and latency.

Routing is a fork, not a sequence. When routing somewhere, only one control flow path is chosen and executed. It does not route to one path first then to another path next, it picks one path and goes down that same path.

## Parallelization

- Run multiple LLM calls simultaneously instead of one after another
- At the end, results are aggregated
- Sectioning: split a task into independent subtasks that run in parallel, do not depend on each other
- Voting: run the same task multiple times and aggregate outputs to check for consensus or multiple answers
- Faster than prompt chaining and can improve accuracy through redundancy

The voting approach improves accuracy through redundancy. By running the same task multiple times with different models or prompts, you can check whether the same asnswer appears more than once. This consensus building approach increases confidence in the final result.

## Evaluator-Optimizer

- One call generates a response, a second call evaluates it and gives feedback on a loop
- This is reflection but as a workflow
- Bast fit: evaluation criteria are clear and easy to capture
- Trade-offs better quality but more calls

The evaluator LLM reviews the generated output and provides feedback. It decided whether the output is good enough to stop (pass) or needs improvement (fail). If it fails, the generator uses that feedback to improve and tries again. The loop repeats until the evaluator approves the output or a stop condition is reached.

Reflection and evaluation works better when there is something tangible and deterministic to reflect against, rather than a model critiquing its own behaviour. Clear concrete evaluation criteria provide a real standard to measure against, making feedback more actionable and the improvement process more reliable.

## Orchestrator-Workers

- A central LLM call breaks the task into subtasks and delegates to each worker LLM
- Orchestrator synthesizes all the results
- Different from prompt chaining: orchestrator decides the subtasks
- Sits at the edge of the workflow / agent
- Fits where you can't predict subtasks in advance (code)

In a workflow, the structure of the process is decided in code before it runs. LLMs make judgements within each step (what to write, which arguments to pass), but cannot decide to skip steps, choose different tools in that step, or invent new steps.

In an agent, the model draws the boxes for itself. It has a goal and tools, looks at each result, and decided what to do next at runtime. The flow chart doesn't exist until the model creates it during execution.

## Workflows Scorecard

- Context: bounded, each step sees what we give it
- Reliability: I can test any step in isolation
- Cost - I control the amount of calls

Multi-step workflows allow you to control exactly what information is given to the LLM at each step. This keeps context small and clean, ensuring the LLM only receives information it absolutely needs when it needs it.
