// Prompt chaining with LangChain: pick a career, check it, then explain how to get there.
// The code sets the order of the two model calls. There's no agent deciding what to do next.

import { createInterface } from "node:readline/promises";
import { StringOutputParser } from "@langchain/core/output_parsers";
import { ChatPromptTemplate } from "@langchain/core/prompts";
import { FakeListChatModel } from "@langchain/core/utils/testing";

// Real setup: add @langchain/openai and set OPENAI_API_KEY in your environment.
// Then use `model` in both sequences below in place of the fake models.
// import { ChatOpenAI } from "@langchain/openai";
// const model = new ChatOpenAI({ model: "gpt-4.1-mini", apiKey: process.env.OPENAI_API_KEY });

const terminal = createInterface({ input: process.stdin, output: process.stdout });
const likesAndDislikes = await terminal.question("Tell me what you like and dislike: ");
terminal.close();

// Step 1: invoke fills in {likesAndDislikes}. The parser extracts text from the model's reply.
const careerPrompt = ChatPromptTemplate.fromMessages([
  [
    "system",
    "Choose one career based on the person's likes and dislikes. Reply with just the career title, or NONE if there isn't enough information.",
  ],
  ["user", "{likesAndDislikes}"],
]);

// The fake returns one canned career for any non-blank input.
const careerModel = new FakeListChatModel({
  responses: [likesAndDislikes.trim() ? "Landscape Architect" : "NONE"],
});
const textParser = new StringOutputParser();
const careerChain = careerPrompt.pipe(careerModel).pipe(textParser);
const careerReply = await careerChain.invoke({ likesAndDislikes });
const career = careerReply.trim();

// Gate: stop before calling the second model if the first didn't pick a career.
if (!career || career === "NONE") {
  console.error("Not enough information to choose a career. Please run again with more detail.");
  process.exit(1);
}

// Step 2: the first call's output fills in {career} in a fresh prompt.
const pathPrompt = ChatPromptTemplate.fromMessages([
  [
    "system",
    "Explain the typical entry requirements for the given career. Distinguish required degrees, certifications, licenses, or apprenticeships from optional ones. List the main steps in order and note if requirements vary by location.",
  ],
  ["user", "How do I become a {career}?"],
]);

// This fake reply matches the canned career from step 1.
const pathModel = new FakeListChatModel({
  responses: [
    `Typical US path: an accredited degree and a state license.
1. Earn a degree in landscape architecture.
2. Gain supervised work experience.
3. Pass the licensing exam.
4. Apply for a license and check any additional requirements in your state.`,
  ],
});
const pathChain = pathPrompt.pipe(pathModel).pipe(textParser);
const path = await pathChain.invoke({ career });

console.log(`\nSuggested career: ${career}\n\n${path}`);
