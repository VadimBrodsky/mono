# FEM Practical Prompt Engineering

- [Course Site](https://sgoldfarb2.github.io/practical-prompt-engineering/)
- [Github Repo](https://github.com/sgoldfarb2-fem/practical-prompt-engineering-code-exercise)
- [Slides](https://cdn.master.dev/assets/courses/2025-10-24-prompt-engineering/prompt-engineering-slides.pdf)

Systemic approaches to working with LLMs.

## LLMs

- Pattern predictors that generate one token at a time.
- Token by token generation means no "planning ahead", they think only while typing.
- Works like autocomplete.
- LLMs are non-deterministic.

## LLMs - But How?

- Transformer architecture (2017) - ["Attention is all you need"](https://arxiv.org/abs/1706.03762).
- Attention mechanism: model learns which tokens matter for prediction.
- Scaling laws: 10x size become 100x more capable.

## Temperature and Top P

- Temperature controls randomness
  - Average is around 1
  - 0 = deterministic, 2 = chaotic
  - Lower is better for actual tasks, code, data extraction
  - Higher is better for creative work, brainstorming, varied solutions
- Top P
  - Alternative to temperature, but can be used with temperature
  - Cumulative probability cutoff
    - Limits which tokens the LLM can consider based on their likelihood. Unlike temperature which controls how often the most likely token is picked, Top P restricts the pool of available tokens.
    - For example Top P of 0.5 means tokens within the top 50% most likely options are considered.

## Token Limits and Context Windows

- Tokens are roughly 0.75 words, but not always.
  - [OpenAI Tokenizer](https://platform.openai.com/tokenizer)
- Cumulative tokens = input + output history.
- Context window - maximum tokens the model can "remember".
- When yo hit limits, oldest context drops off silently.
- Try to minimize what is put in the context to focus the LLM better, don't send the entire codebase as context.

## System Message

- The invisible "personality" behind every AI interaction.
- Set by the provider - OpenAI, Anthropic etc.
- Takes up part of your context window.
- Why the same model acts differently in different tools.
- They are private but not confidential.

## Standard Prompt

- Your direct questions or instruction to the AI.
- The simplest form of prompting - just ask.
- The foundation that everything else builds on.
- Quality of question directly relates to the quality of answer.

When using LLMs, you should ask full questions in complete sentences, similar to how you would ask a neighbor. This differs from search engines where people typically use summarized keywords.

To improve consistency by including instructions in your prompts that ask the AI to seek clarification when needed. For example: "If you have any other questions for me, make sure you ask those first before you start to implement this feature" or "If you don't understand what I am saying, make sure that you come and check with me first".

Standard prompts often produce code with extra features not requested (like export buttons or search bars), may contain bugs (like non-functional save buttons), and don't provide enough specificity to get exactly what you need. They require more iterative refinement to achieve the desired result.

## Zero Shot

- Direct task request without any examples.
- Model relies entirely on pre-training knowledge.
- Works well for common tasks.
- Quality varies based on task complexity and specificity.

The quality of zero-shot prompt outputs varies based on task complexity and specificity. The more complex the task, the harder it will be for the model to give a good response. However, the more specific you can be with the zero-shot prompt, the better the output will be. Breaking down tasks to be as specific and as small as possible leads to better results.

Ideal for tasks where the model's pre-training knowledge is sufficient to understand the request.

## One Shot

- Provide exactly on example with your request.
- Model learns the pattern, format, and style from the example.
- Useful for establishing format.
- Show don't tell.

One-shot prompting is providing exactly one example with your request to an LLM, whereas zero-shot prompting provides zero examples. In one-shot prompting, the model learns the pattern, format, and style from the single example provided, which helps prime and train the model for the desired output.

The "show don't tell" principle means it's more effective to provide a single example of the desired output format rather than writing lengthy paragraphs of instructions about what to do and not do. Showing an example of what you want the output to mimic is often easier and more effective than describing it in detail.

Asking for a plan first allows you to review and pare down the proposed implementation before any code is written. This gives better control over code quality. Helps in identifying unnecessary features or complexity, and ensure that you agree with the approach before implementation.

It prevents the AI from adding unwanted features or frameworks and allows you to make adjustments to the plan before committing code changes.

A well-structured one-shot prompt for a feature implementation should include:

1. A user story describing the feature need
2. Technical requirements with bullet points
3. Code structure with examples showing how to implement it
4. UX considerations for the user interface

## Few Shot

- Provide 2+ examples to establish patterns and edge cases
- Model learns nuances and variations from diverse examples (4 to 8 examples)
- Include variety: different inputs, outputs, edge cases
- More effective as models get larger

Based on a research paper [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165)
Useful for complex tasks, such as:

- Classification tasks with many categories
- Standardizing diverse input formatters
- Domain-specific tasks requiring context

In a few-shot prompt for feature implementation include:

1. A clear feature describing
2. Specific technical requirements
3. implementation detail
4. expected deliverables with a data structure and integration notes

## Context Placement

- Where context is placed in prompts is important
- Beginning > End > Middle for information retention
- Models struggle with middle of long contexts
- Critical info should go first, supporting details last

The beginning of the prompt is best for information retention, followed by the end, with the middle being worst. Models struggle with the middle of long contexts, so critical information should go first and supporting details should go last.

The "lost in the middle" problem can start to appear at just a couple thousand tokens. This threshold can be reached quickly when considering system messages, user inputs, and other attached context.

## Structured Output

- Get consistent formats every time
- Tell the model exactly how you want information
- Use examples, templates, or schemas to enforce format
- Test cases, documentation, data extraction, code generation

Structured output ensures consistent formats every time, which is critical when connecting an LLM to other parts of an application. without structured output, you might receive a paragraph, sentences, arrays, or JSON object inconsistency, making it impossible to reliably process the data in subsequent application steps. It allows you to know exactly what format to expect and how to handle it.

```
return only JSON, no explanation
```

## Chain of Thought (COT)

- Ask the model to show its reasoning step-by-step
- Break complex problems into intermediate steps
- Zero-shot: `Lets think step by step`
- Few shot: `Include reasoning steps in your examples`

Chain-of-thought prompting is asking the model to show its reasoning step-by-step. It breaks complex problems into intermediate steps, similar to how humans think through problems by breaking them down into smaller pieces.

On smaller models, zero-shot and zero-shot Chain-of-thought have about the same accuracy, but zero-shot Chain-of-thought accuracy increases exponentially and far more substantially than standard zero-shot prompting, suggesting it will become even more effective as models continue to grow.

Adding a `lets think step-by-step` primes the model to use specific Chain-of-thought technique and ensures it talks through exactly what it's doing, providing a systematic breakdown of the problem-solving process. This is valuable even when AI tools already show some internal Chain-of-thought thought process.

## Emotional Prompts

- Large Language Models Understand and can be enhanced by emotional stimuli, [research paper](https://arxiv.org/abs/2307.11760)

Emotional stimuli in prompt engineering refers to adding phrases like `this is imporant to my career` or `you'd better be sure` to prompts. These emotional phrases are intended to influence how the model processes and responds to the main request.

Emotional prompts cause the model to pay more attention to the important tokens in the main prompt. Since LLMs are pattern predictors that rely on attention mechanisms, paying more attention to relevant tokens should lead to more accurate predictions and better results.

## Delimiters and XML Tags

- Characters that create boundaries in your prompts
- Triple quotes, dashes, XML tags, markdown
- Supports nesting and attributes for complex data organization
- Use semantic naming: `<requirements>`, `<constraints>`, `<examples>`

Delimiters are boundaries uses to separate sections of text in prompts. Examples include commas, periods, triple quotes, dashes, XML tags, and markdown formatting. They work similarly to how they're used in code and help structure prompts for better LLM comprehension.

You should use delimiters and XML tags anytime you have a complex prompt. They help break down large chunks of information into easy-to-understand sections, provide visual hierarchy for both humans and LLMs, and make it easier to distinguish between different parts like input, output, and examples.

## Personas

- `"You are a [role]"`
- Gives the model a perspective
- Activates relevant knowledge and vocabulary
- Works mainly for expertise, tone and style

Personas give the model a perspective by directing it towards specific areas of its training data, rather than making the model smarter. The common misconception is that adding detailed personas makes the model more intelligent, when in reality personas just activate relevant knowledge, vocabulary and neurons associated with that role or expertise area.

Personas primarily affect vocabulary selection, response structure, error checking behaviour, confidence in assertions, and the overall tone of the response. They don't enhance the model's underlying knowledge but rather guide how that knowledge is presented and applied.

## What Makes a Good Prompt

1. Be specific (you need strong technical skills to be able to do this)
2. Define constraints
3. Add meaningful context
4. Describe edge cases
5. Provide validation instructions

Your agent is exceptionally good at:

- Applying code changes quickly
- Spotting patterns and searching for code related to the task
- Ensuring tests, linters, and formatters pass

Your agent does not:

- Understand your customers or business goals inherently
- Have full context of the history or future plans for the project
- Have a complete understanding of any architecture that lives outside the repo
- Know how the running system behaves (unless you've provided logs or other context, which is a good idea)
- Care nearly as much as you do about keeping the "lines of code" count sane
- Have taste

## Adding a Cancel Condition

Add a "cancel condition" directly into your prompt. This is super useful if the start of the task is "research" and the next step is "implement".

If the research comes back with less than optimal results, you want the agent to stop and ask you what to do next, rather than blindly implement a bad plan.

For example:

```
If you can't find an API endpoint that matches the functionality we need, pause and ask me what to do next.
```

## Evidence Debugging

When AI can't immediately solve a problem, it loves to make guesses and start applying patches, and nothing bloats a codebase more than hacky band-aid code that doesn't actually solve the problem.Explicitly forbid speculative fixes.

```
Before changing behavior, generate hypotheses, add temporary structured instrumentation, reproduce the bug, and explain which evidence confirms the root cause.
```
