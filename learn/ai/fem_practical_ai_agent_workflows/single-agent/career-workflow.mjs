// PROMPT USED:
// I want to build an LLM powered workflow (not an agent and not agents). I want it to be a prompt chain workflow. I want to take a user input about a person's likes and dislikes and then an LLM will choose a career path for that user. Then we pass to the next step which is an LLM call that tells them the information on how to get to that career path (does it take a school, certification, or something else). Importantly again, this should be a workflow with LLMs not an agent or multiple agents. Please use JS, comment heavily, and fake the LLM calls and setup with comments on where we'd replace these keys and calls. Do this in one file and with as few lines as possible with keeping the code as clear as possible, l'd rather read more code than have chains of functions. Please feel free to ask any questions and look up prompt chaining workflows for correctness.

// PROMPT CHAIN WORKFLOW: likes/dislikes -> [LLM 1: pick career] -> gate -> [LLM 2: explain path] -> output
//
// Why this is a workflow and not an agent: our code fixes the steps and their order.
// Each LLM call only turns text into text. No LLM picks the next step, uses tools, or loops.
//
// Run from this folder:       node career-workflow.mjs
// Run from anywhere in repo:  bazel run //learn/ai/fem_practical_ai_agent_workflows/single-agent:career_workflow

import { createInterface } from "node:readline/promises";

// REAL SETUP: install the "openai" package, set OPENAI_API_KEY in your shell, then uncomment.
// Never paste the key itself into this file.
// import OpenAI from "openai";
// const client = new OpenAI({ apiKey: process.env.OPENAI_API_KEY });

// ---------- INPUT: ask the user one question in the terminal ----------
const terminal = createInterface({ input: process.stdin, output: process.stdout });
const likesAndDislikes = await terminal.question("Tell me what you like and dislike: ");
terminal.close();

// ---------- STEP 1: the first LLM call chooses a career ----------
// The prompt has one small job. "NONE" gives the model a way to say it can't answer.
const careerPrompt = `Choose the single best career for this person based on their likes and dislikes.
Reply with only the career title, or NONE if there is not enough information.

Likes and dislikes: ${likesAndDislikes}`;

// REAL CALL: replace the fake response below with this line.
// const careerResponse = await client.responses.create({ model: "gpt-6.3-astra", input: careerPrompt });

// FAKE CALL: same shape as the real response (text in `output_text`).
// It always picks the same career, unless the input is blank.
const careerResponse = { output_text: likesAndDislikes.trim() ? "Landscape Architect" : "NONE" };
const career = careerResponse.output_text.trim();

// ---------- GATE: plain code checks step 1 before we pay for step 2 ----------
// Without this, a bad first answer would flow into the next prompt and make that answer bad too.
if (!career || career === "NONE") {
  console.error("Not enough information to choose a career. Please run again with more detail.");
  process.exit(1);
}

// ---------- STEP 2: the second LLM call explains how to get there ----------
// THIS IS THE CHAIN: `career`, the output of step 1, becomes part of the input to step 2.
const pathPrompt = `Explain how to become a ${career}.
Say whether it takes a degree, a certification, a license, an apprenticeship, or something else.
Then list the main steps in order.`;

// REAL CALL: replace the fake response below with this line.
// const pathResponse = await client.responses.create({ model: "gpt-6.3-astra", input: pathPrompt });

// FAKE CALL: canned text that matches the career faked in step 1.
const pathResponse = {
  output_text: `Requires: a degree and a license (typical US path)
1. Earn an accredited bachelor's or master's degree in landscape architecture.
2. Gain supervised work experience.
3. Pass the Landscape Architect Registration Examination (LARE).
4. Apply for a license in your state.`,
};

// ---------- OUTPUT: show the result of both steps ----------
console.log(`\nSuggested career: ${career}\n\n${pathResponse.output_text}`);
