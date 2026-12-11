# Practical AI Agent Workflows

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
